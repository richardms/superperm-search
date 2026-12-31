"""Three-letter joins on the full pool, including short ends. Offline by default."""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from splices.run_arms import inputs, EVIDENCE as ORIGINAL
from resistant.run_arms import pin
from resistant.recount import native_solver, solve, validate
from graphs import graph_key
from replay import ROWS, canonical, mirror, order_key, stopped
from run_arms import digest, save
from split_check import initial
import verify as v

EVIDENCE = ROOT / "evidence" / "pool.json.gz"
SIZE = 768
GROUPS = ("control", "broad", "short")


def sections(pool):
    # Every prefix with its last join removed is a reversed tail.
    kinds = {}
    for i, s in enumerate(pool):
        for text in (s, mirror(s)):
            rows = list(ROWS.finditer(text))
            for k, m in enumerate(rows):
                group = 2 if len(rows) - k < 8 else int(i >= 19)
                kinds.setdefault(text[m.start() :], group)
    tails = sorted(kinds)
    groups = [kinds[t] for t in tails]
    values = [sum(int(d) - (10 if len(j) == 4 else 5) for d, j in ROWS.findall(t)) for t in tails]
    return tails, groups, values


def counts(values, groups):
    # Count all score-compatible pairs without enumerating the joins.
    bins = defaultdict(list)
    for i, score in enumerate(values):
        bins[score, groups[i]].append(i)
    for lo in range(0, len(values), SIZE):
        hi = min(lo + SIZE, len(values))
        expected = [0, 0, 0]
        for i in range(lo, hi):
            for g in range(3):
                choices = bins[20 - values[i], g]
                family = 2 if 2 in (g, groups[i]) else min(g, groups[i])
                expected[family] += 6 * (len(choices) - bisect_left(choices, i))
        yield lo, hi, expected


def run(binary, payload, lo, hi):
    out = subprocess.check_output([binary, str(lo), str(hi)], cwd=ROOT, text=True, input=payload)
    hits = [[], [], []]
    totals = []
    for line in out.splitlines():
        tag, g, *p = line.split()
        if tag == "W":
            i, j, join, route = p
            hits[int(g)].append([int(i), int(j), join, route])
        else:
            assert tag == "S" and int(g) == len(totals)
            totals.append(list(map(int, p)))
    return dict(lo=lo, hi=hi, counts=totals, hits=hits)


def check(row, tails, groups, lo, hi, expected):
    assert (row["lo"], row["hi"]) == (lo, hi)
    sets = [set(), set(), set()]
    for g, (nums, hits, n) in enumerate(zip(row["counts"], row["hits"], expected, strict=True)):
        tried, legal, covered, passed, kept = nums
        assert n == tried >= legal >= covered >= passed >= kept == len(hits)
        for i, j, join, s in hits:
            assert lo <= i < hi and i <= j < len(tails)
            assert sorted(join) == list("123")
            pair = {groups[i], groups[j]}
            assert g == (2 if 2 in pair else min(pair))
            assert s == mirror(tails[i]) + ("[" + join + "]" if join != "321" else "") + tails[j]
            sets[g].add(canonical(s))
        assert len(sets[g]) == kept
    return sets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path)
    parser.add_argument("--pause-file", action="append", type=Path, default=[])
    args = parser.parse_args()
    dest = args.directory

    def stop():
        return (
            stopped()
            or any(f.exists() for f in args.pause_file)
            or (
                dest
                and any(
                    f.exists()
                    for f in (
                        dest / "PAUSE",
                        dest.parent / "PAUSE",
                        dest / "record.json",
                        dest / "unresolved.json",
                    )
                )
            )
        )

    if stop():
        return
    if dest:
        dest.mkdir(parents=True, exist_ok=True)
        binary = ROOT / ("join_pool" + v.SUFFIX)
        files = [
            "escape.cpp",
            "join_pool.cpp",
            "pool/run_arms.py",
            "splices/run_arms.py",
            "perm.dat",
            "graph.txt",
            "donor.in",
            "replay.py",
            "graphs.py",
            "component_check.py",
            "split_check.py",
            "resistant/mixed.py",
            "resistant/plan.py",
            "resistant/recount.py",
            "verify.py",
            binary.name,
            "treefinish" + v.SUFFIX,
        ]
        pin(dest / "manifest.json", {s: digest(ROOT / s) for s in files})
    else:
        saved = json.loads(gzip.decompress(EVIDENCE.read_bytes()))
    base = inputs(stop)
    if not base:
        return
    pool, reference = base
    assert digest(ORIGINAL) == "6c6b655e49971f00ca7a1fccd78521ab113a942e2224c9088eff0c58f61a1953"
    previous = json.loads(gzip.decompress(ORIGINAL.read_bytes()))
    control = {canonical(h[-1]) for r in previous["parts"] if r["width"] == 3 for h in r["hits"]}
    reference.update(graph_key(s) for s in control)
    assert len(control) == 398 and len(reference) == 1148
    tails, groups, values = sections(pool)
    payload = "".join(f"{g} {s}\n" for g, s in zip(groups, tails, strict=True))
    parts = []
    routes = [set(), set(), set()]
    schedule = list(counts(values, groups))
    if dest:
        pin(dest / "tails.json", [tails, groups, values])
        print("Groups", dict(Counter(groups)), "parts", len(schedule), flush=True)
    else:
        assert len(saved["parts"]) == len(schedule)
    for index, (lo, hi, expected) in enumerate(schedule):
        if stop():
            return
        if dest:
            path = dest / f"part-{index:03d}.json"
            if path.exists():
                row = json.loads(path.read_bytes())
            else:
                row = run(binary, payload, lo, hi)
                check(row, tails, groups, lo, hi, expected)
                save(path, row)
        else:
            row = saved["parts"][index]
        for seen, extra in zip(routes, check(row, tails, groups, lo, hi, expected), strict=True):
            seen.update(extra)
        parts.append(row)
        if dest:
            print(
                "Part",
                index + 1,
                "of",
                len(schedule),
                sum(expected),
                list(map(len, routes)),
                flush=True,
            )
    assert routes[0] == control
    reps = {}
    observed = set.union(*routes)
    for s in sorted(observed):
        if stop():
            return
        m, b, _ = v.check(0, 144, 0, s, 20, 20, positive=False)
        assert initial(m, b) is not None
        reps.setdefault(graph_key(s), s)
    fresh = sorted(s for g, s in reps.items() if g not in reference)
    if dest:
        cache = dest / "checks"
        cache.mkdir(exist_ok=True)
        proofs = []
        print("Fresh", len(fresh), flush=True)
        with native_solver() as finish:
            for s in fresh:
                if stop():
                    return
                rec = solve(s, cache, stop, True, finish)
                if rec is None:
                    return
                if (
                    rec["independent"]["status"] == "connected"
                    or rec["native"]["status"] == rec["independent"]["status"] == "capped"
                ):
                    save(dest / "unresolved.json", rec)
                    return
                proofs.append(rec)
    else:
        proofs = saved["checks"]
    assert [p["route"] for p in proofs] == fresh
    for rec in proofs:
        validate(rec, True)
    archive = dict(parts=parts, checks=proofs)
    if dest and not EVIDENCE.exists():
        tmp = EVIDENCE.with_suffix(".part")
        tmp.write_bytes(gzip.compress(json.dumps(archive, separators=(",", ":")).encode(), mtime=0))
        assert json.loads(gzip.decompress(tmp.read_bytes())) == archive
        tmp.replace(EVIDENCE)
    assert json.loads(gzip.decompress(EVIDENCE.read_bytes())) == archive

    def describe(words):
        problems = {graph_key(s) for s in words}
        return dict(
            spellings=len(words),
            orders=len({order_key(s) for s in words}),
            keys=len(problems),
            fresh=len(problems - reference),
        )

    totals = {}
    for g, name in enumerate(GROUPS):
        nums = [sum(x) for x in zip(*(r["counts"][g] for r in parts))]
        totals[name] = dict(counts=nums, **describe(routes[g]))
    print(
        json.dumps(
            dict(
                all=describe(observed),
                families=totals,
                tails=dict(Counter(groups)),
                parts=len(parts),
                probe=dict(Counter(p["probe"] for p in proofs)),
                native=dict(Counter(p["native"]["status"] for p in proofs)),
                independent=dict(Counter(p["independent"]["status"] for p in proofs)),
            ),
            sort_keys=True,
        ),
        flush=True,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
