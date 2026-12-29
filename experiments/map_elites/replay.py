"""Recount archived runs, reconstruct all survivors and optionally replay the native searches."""

import collections
import functools
import gzip
import itertools
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from check import evaluate, cert
from proofs import explain
import verify

EVIDENCE = ROOT / "evidence"
ROWS = re.compile(r"([1-6])(?:\[([1-4]+)\])?")


def results(path):
    with gzip.open(path, "rt", encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def stopped():
    request = os.environ.get("PCSHARE_REQUEST")
    return bool((request and Path(request).exists()) or (ROOT / "PAUSE").exists())


def mirror(route):
    """Reverse row order and invert each join in the reversed alphabet."""
    rows = ROWS.findall(route)

    def reverse_join(order):
        if not order:
            return ""
        n = len(order)
        return "[" + "".join(str(n - order.index(str(i))) for i in range(n, 0, -1)) + "]"

    return "".join(
        rows[i][0] + (reverse_join(rows[i - 1][1]) if i else "") for i in reversed(range(len(rows)))
    )


@functools.lru_cache(maxsize=4096)
def canonical(route):
    return min(route, mirror(route))


def wider(route):
    rows = ROWS.findall(route)
    return len(rows) > 70 or any(d not in "643" or j not in ("", "321", "4321") for d, j in rows)


@functools.lru_cache(maxsize=None)
def order_key(route):
    """Score and ordered rotation classes, starting at 1234567 in either direction."""

    def order(text):
        # check returns exits in traversal order, one per visited 1-cycle.
        _, _, exits = verify.check(0, 144, 0, text, 20, 20, positive=False)
        return tuple(verify.lookup[x] for x in exits)

    return 20, min(order(route), order(mirror(route)))


def diversity(routes):
    spellings = set(map(canonical, routes))
    scope = collections.defaultdict(set)
    for s in spellings:
        scope[order_key(s)].add(wider(s))
    # Classify scope from all observed spellings. A mixed order has a
    # standard representative and is counted separately from outside-only.
    return dict(
        spellings=len(spellings),
        outside_spellings=sum(map(wider, spellings)),
        orders=len(scope),
        outside_orders=sum(kinds == {True} for kinds in scope.values()),
        mixed_orders=sum(len(kinds) == 2 for kinds in scope.values()),
    )


def check_exact(route, item, native):
    m, banned, hist = evaluate(item["origin"], route, 20)
    assert hist[0] == 0 and explain(m, banned)["status"] != "disconnected"
    assert item["status"] in ("dead", "capped", "word") and 0 <= item["nodes"] <= 1_000_000
    if native:
        got = verify.finish(0, 144, item["origin"], route, 20, cap=1_000_000)
        assert got == {k: v for k, v in item.items() if k != "origin"}
    if item["status"] == "word":
        w = item["word"]
        assert len(w) <= 5904 and set(w) == set("1234567")
        windows = {w[i : i + 7] for i in range(len(w) - 6)}
        assert all("".join(p) in windows for p in itertools.permutations("1234567"))


def local(native=False):
    cases = [json.loads(s) for s in (EVIDENCE / "comparison.jsonl").read_text().splitlines()]
    plan = [
        [(a + t) % 3, b, 471101 + 37 * t + 7 * b, 1000, 40000]
        for t in range(5)
        for b in range(2)
        for a in range(3)
    ]
    assert [x["job"] for x in cases] == plan
    if native:
        data = "".join(" ".join(map(str, job)) + "\n" for job in plan)
        lines = iter(
            subprocess.check_output(
                [ROOT / ("escape" + verify.SUFFIX)], cwd=ROOT, text=True, input=data
            ).splitlines()
        )
    tally = collections.defaultdict(collections.Counter)
    survivors = set()
    for case in cases:
        if native:
            hits = []
            for line in lines:
                kind, *values = line.split()
                if kind == "S":
                    assert values[:-1] == case["summary"][:-1]  # wall seconds vary
                    break
                assert kind == "H"
                hits.append(values)
            else:
                raise ValueError("incomplete native result")
            assert hits == case["hits"]
        arm, source, *_ = case["job"]
        attempts, valid, _, _, score, zero, changed, passed, _ = map(int, case["summary"][:-1])
        assert attempts == 40000 and passed <= changed <= zero <= score <= valid
        assert passed == sum(int(h[4]) == 0 for h in case["hits"])
        tally[f"{source}-{arm}"].update(
            attempts=attempts,
            score20=score,
            gapfree=zero,
            survived=passed,
            changed=changed if source == 0 else 0,
        )
        for o, route, _, old, bad, _, singles, doubles in case["hits"]:
            mark, ban, hist = evaluate(int(o), route, 20)
            assert hist == [0, int(singles), int(doubles)]
            if source == 0:
                assert int(old) == cert(mark, ban)
            assert (explain(mark, ban)["status"] == "disconnected") == bool(int(bad))
            if int(bad) == 0:
                survivors.add(canonical(route))
                check_exact(route, dict(origin=int(o), status="dead", nodes=32), native)
    if native:
        assert next(lines, None) is None
    assert len(survivors) == 1
    return {k: dict(v) for k, v in sorted(tally.items())}


def pilot(native=False):
    data = json.loads((EVIDENCE / "pilot.json").read_bytes())
    assert len(data["lanes"]) == 16 and data["config"]["index"] == 0
    paired = collections.defaultdict(dict)
    referenced = set()
    for l, lane in enumerate(data["lanes"]):
        for t, (job, summary, hits) in enumerate(lane["cases"]):
            a, b, seed, ms, fixed = job
            assert job == [
                (l + t) % 4,
                int((t + l // 4) % 5 != 0),
                61000000 + l // 4 * 100000 + t,
                3200,
                0,
            ]
            n, valid, _, _, score, zero, changed, passed, _, seconds = summary
            assert len(hits) == passed <= zero <= score <= valid and seconds > 0 and n > 0
            assert (changed is None and b) or (not b and passed <= changed <= zero)
            assert a not in paired[seed]
            paired[seed][a] = (b, summary, hits)
            referenced.update(hits)
    assert set(data["exact"]) == referenced
    for route, item in data["exact"].items():
        assert mirror(mirror(route)) == route
        check_exact(route, item, native)
    assert diversity(referenced) == dict(
        spellings=56, outside_spellings=44, orders=45, outside_orders=33, mixed_orders=0
    )
    assert all(x["status"] == "dead" for x in data["exact"].values())
    counts = collections.defaultdict(collections.Counter)
    per_arm = collections.defaultdict(set)
    for group in paired.values():
        if len(group) != 4:
            continue
        for a, (b, summary, hits) in group.items():
            tag = f"{b}-{a}"
            counts[tag].update(
                runs=1,
                score20=summary[4],
                gapfree=summary[5],
                survived=len(hits),
                runs_with_survivors=int(bool(hits)),
            )
            per_arm[tag].update(map(canonical, hits))
    return {tag: dict(counts[tag], **diversity(per_arm[tag])) for tag in sorted(counts)}


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    assert sys.argv[1:] in ([], ["--native"])
    native = "--native" in sys.argv
    print(json.dumps(dict(local=local(native), pilot=pilot(native)), indent=2))
