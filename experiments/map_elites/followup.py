"""Aggregate only complete matched groups. No API calls or submissions.

Input is a gzipped JSON lines file containing one public result per input.
The native check is separate to keep the recount runnable without a build.
"""

import collections
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from replay import canonical, diversity, mirror, order_key, results, stopped
from split_check import initial
import verify as v


def groups(path, pilot=False):
    """Check every schedule entry and link every survivor to its verdict."""
    count = 1 if pilot else 40
    if pilot:
        records = [json.loads(path.read_bytes())]
    else:
        records = results(path)
    seen = set()
    full = collections.defaultdict(collections.Counter)
    matched = collections.defaultdict(collections.Counter)
    paired = collections.defaultdict(collections.Counter)
    by_arm = collections.defaultdict(set)
    raw = {}
    possible = {}
    totals = collections.Counter()
    occurrences = collections.Counter()
    per_input = {}
    for result in records:
        cfg = result["config"]
        i = cfg["index"]
        assert cfg == dict(
            index=i,
            lanes=16,
            base=61000000 if pilot else 100000000,
            seconds=50 if pilot else 3620,
            ms=3200 if pilot else 16000,
        )
        assert 0 <= i < count and i not in seen and len(result["lanes"]) == 16
        seen.add(i)
        grouped = collections.defaultdict(dict)
        hits = set()
        for lane_no, lane in enumerate(result["lanes"]):
            assert 0 < len(lane["cases"]) < 100000
            for t, (job, summary, spellings) in enumerate(lane["cases"]):
                a, b, seed, ms, fixed = job
                assert a == (lane_no + t + i) % 4 and b == int((t + lane_no // 4 + i) % 5 != 0)
                assert seed == cfg["base"] + i * 1000000 + lane_no // 4 * 100000 + t
                assert ms == cfg["ms"] and not fixed and a not in grouped[seed]
                n, valid, visited, cells, score, zero, changed, passed, best, seconds = summary
                assert 0 < n and 0 < seconds and cells > 0 and visited >= cells
                assert (changed is None and b) or (not b and passed <= changed <= zero)
                assert (best == 0) == bool(passed)
                assert len(spellings) == passed <= zero <= score <= valid <= n + 12
                assert len({canonical(s) for s in spellings}) == passed
                metrics = dict(
                    trials=1,
                    successful=int(bool(passed)),
                    attempts=n,
                    score20=score,
                    gapfree=zero,
                    survived=passed,
                    seconds=seconds,
                )
                if not b:
                    metrics["changed"] = changed
                key = f"{b}-{a}"
                grouped[seed][a] = key, metrics, spellings
                full[key].update(metrics)
                hits.update(spellings)
                occurrences.update(map(canonical, spellings))
                totals.update(trials=1, attempts=n, passed=passed)
        for group in grouped.values():
            if len(group) != 4:
                continue
            source = group[3][0].split("-")[0]
            assert all(tag.startswith(source + "-") for tag, _, _ in group.values())
            crossover = bool(group[3][2])
            other = any(group[a][2] for a in range(3))
            paired[source][
                ("neither", "other_only", "crossover_only", "both")[2 * crossover + other]
            ] += 1
            for key, metrics, spellings in group.values():
                matched[key].update(metrics)
                by_arm[key].update(map(canonical, spellings))
        assert set(result["exact"]) == hits
        per_input[i] = set(map(canonical, hits))
        for s, r in result["exact"].items():
            assert r["status"] in ("dead", "word", "capped") and 0 <= r["nodes"] <= 1000000
            assert mirror(mirror(s)) == s
            k = (s, r["origin"])
            assert k not in raw or raw[k] == r
            raw[k] = r
            possible.setdefault(canonical(s), set()).add(r["status"])
    assert seen == set(range(count))
    assert sum(occurrences.values()) == totals["passed"] and occurrences.keys() == possible.keys()
    frequencies = collections.Counter()
    for route, n in occurrences.items():
        frequencies[order_key(route)] += n
    totals.update(
        top_ten_occurrences=sum(n for _, n in frequencies.most_common(10)),
        singleton_orders=sum(n == 1 for n in frequencies.values()),
    )
    # Input order is by scheduled index, independent of completion time.
    prefix_orders = {}
    cumulative = set()
    for i in sorted(per_input):
        cumulative.update(map(order_key, per_input[i]))
        if i + 1 in {1, 5, 10, 20, 30, count}:
            prefix_orders[i + 1] = len(cumulative)
    assert cumulative == frequencies.keys()
    for key, record in matched.items():
        assert record["trials"] == sum(paired[key.split("-")[0]].values())
        record.update(diversity(by_arm[key]))
    totals.update(
        inputs=count,
        labelled=len(raw),
        **diversity(possible),
        capped_replays=sum(r["status"] == "capped" for r in raw.values()),
    )
    for labels in possible.values():
        assert not {"dead", "word"}.issubset(labels)
        outcome = "word" if "word" in labels else "dead" if "dead" in labels else "unresolved"
        totals[outcome + "_spellings"] += 1
    return (
        dict(
            totals=dict(totals),
            prefix_orders=prefix_orders,
            matched=dict(matched),
            paired=dict(paired),
            all_trials=dict(full),
        ),
        raw,
    )


def verify_native(raw, cache=None):
    # Use one persistent solver to avoid launching thousands of short processes.
    # Data checks are independent of the C++ archive. Replay every labelled
    # witness because relabelling can change the exact solver's traversal order.
    with subprocess.Popen(
        [ROOT / ("treefinish" + v.SUFFIX)],
        cwd=ROOT,
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as solver:
        ordered = sorted(raw.items(), key=lambda kv: (kv[1]["status"] != "word", kv[0]))
        for j, ((s, o), item) in enumerate(ordered):
            if stopped():
                solver.stdin.close()
                solver.wait()
                return False
            token = hashlib.sha256(json.dumps([s, item], sort_keys=True).encode()).hexdigest()
            dest = cache / (token + ".json") if cache else None
            if dest and dest.exists():
                assert json.loads(dest.read_bytes()) == [s, item]
                continue
            marked, ban, _ = v.check(0, 144, o, s, 20, 20, positive=False)
            # An isolated component has no possible exit, including after
            # further contractions. This tests both gaps and forced chains.
            assert initial(marked, ban) is not None
            args = [
                1000000,
                "-",
                len(marked),
                len(ban),
                len(v.donors[0]),
                *sorted(marked),
                *sorted(ban),
                *v.donors[0],
            ]
            solver.stdin.write(" ".join(map(str, args)) + "\n")
            solver.stdin.flush()
            status, steps, *tail = solver.stdout.readline().split()
            assert int(steps) == item["nodes"]
            assert {"0": "dead", "1": "word", "-1": "capped"}[status] == item["status"]
            if status == "0":
                assert not tail
            elif status == "-1":
                assert int(steps) == 1000000 and tail == [item["cursor"]]
            else:
                assert list(map(int, tail)) == item["loops"]
                result = v.finish(0, 144, o, s, 20, cap=1000000)
                assert dict(origin=o, **result) == item
                print(
                    "Verified completion",
                    len(result["word"]),
                    hashlib.sha256(result["word"].encode()).hexdigest(),
                    flush=True,
                )
            if dest:
                tmp = dest.with_suffix(".part")
                tmp.write_text(json.dumps([s, item]))
                assert json.loads(tmp.read_bytes()) == [s, item]
                os.replace(tmp, dest)
            if (j + 1) % 250 == 0:
                print("Verified", j + 1, "of", len(raw), flush=True)
        solver.stdin.close()
        assert solver.wait(timeout=10) == 0
    return True


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    pilot = "--pilot" in sys.argv
    args = list(sys.argv[1:])
    if pilot:
        args.remove("--pilot")
    path = ROOT / "evidence" / ("pilot.json" if pilot else "followup.jsonl.gz")
    if "--input" in args:
        at = args.index("--input")
        path = Path(args[at + 1])
        del args[at : at + 2]
    summary, raw = groups(path, pilot)
    print(json.dumps(summary, sort_keys=True), flush=True)
    if args and args[0] == "--native":
        cache = Path(args[1]) if len(args) == 2 else None
        if cache:
            cache.mkdir(exist_ok=True)
        if verify_native(raw, cache):
            print("Native replay complete", len(raw), flush=True)
        else:
            print("Replay interrupted. Preserve the cache.", flush=True)
    else:
        assert not args


if __name__ == "__main__":
    main()
