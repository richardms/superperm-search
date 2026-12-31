"""Verify the queue, all discovery edges and exact checks of new descendants."""

import gzip
from collections import Counter
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paired.plan import prepare, arguments
from paired.recount import witness
from paired.bend_check import verify_row
from paired.frontier import consume, inputs, flip, encode, batch, put, run
from paired.worker import sha, HASH, PHASES
from graphs import graph_key
from replay import canonical, mirror
from split_check import initial
from run_arms import digest, save
from resistant.recount import native_solver, solve, validate
from resistant.labels import replay_labels
import verify as v

ARCHIVE = ROOT / "evidence"
WALK = ARCHIVE / "walk.json.gz"
PROOFS = ARCHIVE / "walk_checks.json"


def rebuild(start, parents, parts, stop):
    queue = list(start)
    seen = set(queue) | set(parents)
    first = 0
    end = len(queue)
    counts = [0] * 5
    summaries = []
    for rec in parts:
        if stop():
            return
        if first == end:
            summaries.append([first, len(queue)])
            end = len(queue)
        n = len(rec["counts"])
        assert 1 <= n <= 48 and rec["start"] == first and first + n <= end
        assert len(bytes.fromhex(rec["digest"])) == 32
        for nums in rec["counts"]:
            assert len(nums) == 5 and min(nums) >= 0 and max(nums[:2]) <= 200000
            counts = [a + b for a, b in zip(counts, nums, strict=True)]
        before = len(seen)
        for idx, arm, hit in rec["witnesses"]:
            assert first <= idx < first + n and hit[-1] not in seen
            s = queue[idx]
            if arm <= 1:
                assert len(hit) == (4 if arm == 0 else 7)
                witness(s, PHASES["deep"])(hit)
            else:
                verify_row(s, arm == 3, None, [hit])
            assert flip(hit[-1]) == mirror(hit[-1])
        consume(rec, queue, seen, first)
        assert len(seen) - before == sum(
            1 + int(flip(h[-1]) != h[-1]) for _, _, h in rec["witnesses"]
        )
        first += n
    summaries.append([first, len(queue)])
    return queue, counts, summaries


def additional(parents, start, stop):
    """Expand only the additional starters and children that passed compulsory joins."""
    from paired.reserve import starting_routes

    first = json.loads(gzip.decompress(WALK.read_bytes()))
    work = rebuild(start, parents, first["parts"], stop)
    if not work:
        return
    done = set(parents) | set(work[0])
    assert first["complete"] and len(done) == 4295
    extra = starting_routes(parents, stop)
    if not extra:
        return
    fresh = set()
    isolated = set()
    for s in extra.values():
        if stop():
            return
        m, b, _ = v.check(0, 144, 0, s, 20, 20, positive=False)
        if initial(m, b) is not None:
            fresh.add(s)
        else:
            isolated.add(s)
    assert len(fresh) == 6
    with gzip.open(ARCHIVE / "reserve_pairs.gz", "rt") as f:
        fresh.update(l.split()[-1] for l in f if l.startswith("W "))
    return sorted(done), sorted((fresh | set(map(flip, fresh))) - done), sorted(isolated)


def main():
    args, dest, stop = arguments()
    if stop():
        return
    export = args.mode == "export"
    assert args.mode in ("export", "replay", "labels", "control")
    if export or args.mode in ("labels", "control"):
        parents_file = dest / "parents.txt"
        assert digest(parents_file) == HASH
        parents = [s.split()[0] for s in parents_file.read_text().splitlines()]
        keyfile = dest / "keys.json"
        assert digest(keyfile) == "c66ddae0009873557dd1f99f36ba0dbac706bd7b9a404590d3ec2796d88673a7"
        ref = {(20, b[:720], b[720:]) for b in map(bytes.fromhex, json.loads(keyfile.read_bytes()))}
    else:
        base = prepare(stop)
        if not base:
            return
        parents, ref = base
    for name in ["pair", "turn"]:
        rows = json.loads((ARCHIVE / (name + "_checks.json")).read_bytes())
        ref.update(graph_key(r["route"]) for r in rows)
    assert len(ref) == 1185
    start = inputs(parents)
    assert len(start) == 3678
    walk, checks = WALK, PROOFS
    source = dest / "linux-trials.gz"
    cuts_only = args.phase == "isolated"
    if cuts_only or args.phase == "reserve":
        plan = additional(parents, start, stop)
        if not plan:
            return
        parents, start, isolated = plan
        for name in ("walk", "reserve"):
            rows = json.loads((ARCHIVE / (name + "_checks.json")).read_bytes())
            ref.update(graph_key(r["route"]) for r in rows)
        assert len(ref) == 1191
        if cuts_only:
            prior = json.loads(gzip.decompress((ARCHIVE / "reserve_walk.json.gz").read_bytes()))
            assert prior["complete"] and prior["tested"] == prior["known"] == len(start) == 16
            parents = sorted(parents + start)
            start = isolated
            assert len(start) == 548 and len(parents) == 4311
        dest = dest / (args.phase + "-walk")
        if (
            (dest / "record.json").exists()
            or (dest / "unresolved.json").exists()
            or (dest / "PAUSE").exists()
        ):
            return
        source = dest / "trials.gz"
        walk = ARCHIVE / (args.phase + "_walk.json.gz")
        checks = ARCHIVE / (args.phase + "_walk_checks.json")
        if export:
            dest.mkdir(exist_ok=True)
            planned = dict(done=parents, queue=start)
            if cuts_only:
                planned["cuts_only"] = True
            put(dest / "frontier.gz", encode(planned))
            print("Extra starting readings", len(start), flush=True)
            run(dest, lambda: stop() or (dest / "PAUSE").exists(), False, 1, 480, 30000)
            if stop() or not source.exists():
                return
    raw = (source if export else walk).read_bytes()
    result = json.loads(gzip.decompress(raw))
    work = rebuild(start, parents, result["parts"], stop)
    if not work:
        return
    queue, counts, layers = work
    if cuts_only:
        rows = [row for part in result["parts"] for row in part["counts"]]
        for s, row in zip(start, rows[: len(start)], strict=True):
            assert row[:2] == [0, 0]
            verify_row(s, False, row[2:3], [])
            verify_row(s, True, row[3:4], [])
    assert layers[-1] == [result["tested"], result["known"]]
    assert result["complete"] == (result["tested"] == len(queue))
    if args.mode == "control":
        # Independent Windows regeneration on a handful of complete batches.
        seen = set(parents) | set(start)
        parts = result["parts"]
        for i, rec in enumerate(parts):
            if stop():
                return
            a = rec["start"]
            if i in {0, len(parts) // 2, len(parts) - 1}:
                n = len(rec["counts"])
                assert batch(queue[a : a + n], a, seen, cuts_only and a < len(start)) == rec
                print("Matched", a, n, flush=True)
            for _, _, h in rec["witnesses"]:
                seen.update([h[-1], flip(h[-1])])
        return
    new = queue[len(start) :]
    if args.mode == "labels":
        if new:
            replay_labels(walk, sorted((s, 0) for s in new), dest, dest / "walk-labels", stop)
        else:
            print("No additional readings")
        return
    reps = {}
    for s in sorted(set(map(canonical, new))):
        if stop():
            return
        m, b, _ = v.check(0, 144, 0, s, 20, 20, positive=False)
        assert initial(m, b) is not None
        reps.setdefault(graph_key(s), s)
    if export:
        cache = dest / "checks"
        cache.mkdir(exist_ok=True)
        proofs = []
        with native_solver() as finish:
            for g, s in sorted(reps.items(), key=lambda a: a[1]):
                if stop():
                    return
                r = solve(s, cache, stop, g not in ref, finish)
                if r is None:
                    return
                other = r.get("independent", {}).get("status")
                if other == "connected" or r["native"]["status"] == other == "capped":
                    save(dest / "unresolved.json", r)
                    return
                proofs.append(r)
        if not checks.exists():
            save(checks, proofs)
        assert json.loads(checks.read_bytes()) == proofs
        if not walk.exists():
            with walk.open("xb") as f:
                f.write(raw)
        assert walk.read_bytes() == raw
    else:
        proofs = json.loads(checks.read_bytes())
    assert [r["route"] for r in proofs] == sorted(reps.values())
    fresh = []
    for r in proofs:
        unseen = graph_key(r["route"]) not in ref
        validate(r, unseen)
        if unseen:
            fresh.append(r)
    print(
        json.dumps(
            dict(
                layers=layers,
                complete=result["complete"],
                counts=counts,
                new=len(new),
                keys=len(reps),
                spellings=len(set(map(canonical, new))),
                fresh=len(fresh),
                native=dict(Counter(r["native"]["status"] for r in proofs)),
                independent=dict(
                    Counter(r["independent"]["status"] for r in proofs if "independent" in r)
                ),
                probe=dict(Counter(r["probe"] for r in fresh)),
            ),
            sort_keys=True,
        ),
        flush=True,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
