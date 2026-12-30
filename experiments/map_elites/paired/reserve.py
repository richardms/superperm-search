"""Check the frozen rankings on separate starting problems from the earlier pools."""

import gzip
import json
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paired.plan import arguments, prepare
from paired.trace_plan import build
from paired.worker import sha, PHASES
from paired.recount import ARCHIVE, tokens, witness, spelling, read_records
from graphs import graph_key
from replay import canonical
from split_check import classify
from resistant.run_arms import pin
from paired.trace_worker import RESERVE, EARLY
from paired.trace_check import measure
from resistant.recount import native_solver, solve, validate
from resistant.labels import replay_labels


def starting_routes(prior, stop):
    seeds = [line.split()[1] for line in (ROOT / "seeds.txt").read_text().splitlines()]
    long = json.loads(gzip.decompress((ARCHIVE / "starts.json.gz").read_bytes()))["long"]
    chosen = {graph_key(s) for s in prior}
    other = {}
    for s in long + seeds:
        if stop():
            return
        z = canonical(s)
        g = graph_key(z)
        if g not in chosen:
            other[g] = min(z, other.get(g, z))
    assert len(other) == 554
    return other


def plan(stop):
    base = prepare(stop)
    if not base:
        return
    prior, ref = base
    other = starting_routes(prior, stop)
    if not other:
        return
    assert other.keys() | {graph_key(s) for s in prior} == ref
    for name in ("pair", "turn", "walk"):
        decisions = json.loads((ARCHIVE / (name + "_checks.json")).read_bytes())
        ref.update(graph_key(r["route"]) for r in decisions)
    assert len(ref) == 1188
    parents = sorted(other.values())
    data = build(parents, stop, early=True)
    if not data:
        return
    traces, fields = data
    payload = "".join(s + " 0 0" * len(tokens(s)) + "\n" for s in parents).encode()
    return parents, ref, traces, fields, payload


def main():
    args, dest, stop = arguments()
    if stop():
        return
    if args.mode == "prepare":
        data = plan(stop)
        if not data:
            return
        parents, ref, traces, fields, payload = data
        dest.mkdir(exist_ok=True, parents=True)
        for name, content in (("parents.txt", payload), ("trace.txt", fields)):
            path = dest / name
            if not path.exists():
                with path.open("xb") as f:
                    f.write(content)
            assert path.read_bytes() == content
        pin(dest / "keys.json", sorted((a + b).hex() for score, a, b in ref))
        pin(dest / "traces.json", traces)
        print(len(parents), len(ref), sha(fields), sha(payload), flush=True)
        print(Counter(classify(s)[0] for s in parents), flush=True)
        return
    export = args.mode == "export"
    assert args.mode in ("export", "labels", "replay")
    trial = ARCHIVE / "reserve_pairs.gz"
    proofs = ARCHIVE / "reserve_checks.json"
    compressed = ((dest / "rank" / "linux-trials.gz") if export else trial).read_bytes()
    raw = gzip.decompress(compressed)
    assert sha(raw) == "0032ecb868c35bec2b256a0bdb85e6b26e3c61824834bb816e1d13da5b46a9e0"
    if args.mode == "labels":
        labels = {(l.split()[-1], 0) for l in raw.decode().splitlines() if l.startswith("W ")}
        if labels:
            replay_labels(trial, sorted(labels), dest, dest / "reserve-labels", stop)
        else:
            print("No surviving routes")
        return
    if export:
        fields = (dest / "trace.txt").read_bytes()
        payload = (dest / "parents.txt").read_bytes()
        parents = [s.split()[0] for s in payload.decode().splitlines()]
        keys = (dest / "keys.json").read_bytes()
        saved = (dest / "traces.json").read_bytes()
        assert sha(keys) == "b5db98425d87eb1544581fcfa44d44778492f27cf995bd4dfa56cb160f3a7e91"
        assert sha(saved) == "f85b7c311763828176c618be5aedf6f3cff9452f9709d2ba81e631597369ecfa"
        traces = json.loads(saved)
        ref = {(20, b[:720], b[720:]) for b in map(bytes.fromhex, json.loads(keys))}
    else:
        data = plan(stop)
        if not data:
            return
        parents, ref, traces, fields, payload = data
    assert sha(fields) == EARLY and sha(payload) == RESERVE
    assert len(parents) == 554 and len(ref) == 1188
    old = bytearray()
    scores = bytearray()
    for line in raw.splitlines(keepends=True):
        if line.startswith(b"T "):
            scores.extend(line[2:])
        else:
            old.extend(line)
    records = list(read_records(gzip.compress(old, compresslevel=1, mtime=0), 200000, 554))
    reps = {}
    labels = set()
    counts = Counter()
    found = [set(), set()]
    for s, (meta, arms) in zip(parents, records, strict=True):
        if stop():
            return
        assert max(meta[1:3]) <= 200000
        restore = witness(s, PHASES["deep"])
        counts.update(
            dict(
                singles=meta[1],
                pairs=meta[2],
                unique=arms[3][0][3],
                single_hits=len(arms[0][1]),
                pair_hits=len(arms[3][1]),
            )
        )
        for n, j in enumerate((0, 3)):
            hits = arms[j][1]
            assert len({h[-1] for h in hits}) == len(hits)
            for h in hits:
                restore(h)
                labels.add(h[-1])
                z, g = spelling(h[-1])
                found[n].add(g)
                reps[g] = min(reps.get(g, z), z)
        assert {h[-1] for j in (1, 2) for h in arms[j][1]} <= {h[-1] for h in arms[3][1]}
    if export:
        cache = dest / "checks"
        cache.mkdir(exist_ok=True)
        decisions = []
        with native_solver() as finish:
            for g, s in sorted(reps.items(), key=lambda a: a[1]):
                if stop():
                    return
                rec = solve(s, cache, stop, g not in ref, finish)
                if rec is None:
                    return
                if (
                    rec["native"]["status"] != "dead"
                    or rec.get("independent", {}).get("status", "dead") != "dead"
                ):
                    pin(dest / "unresolved.json", rec)
                    return
                decisions.append(rec)
        pin(proofs, decisions)
        if not trial.exists():
            with trial.open("xb") as f:
                f.write(compressed)
        assert gzip.decompress(trial.read_bytes()) == raw
    decisions = json.loads(proofs.read_bytes())
    assert [r["route"] for r in decisions] == sorted(reps.values())
    fresh = {}
    for rec in decisions:
        g = graph_key(rec["route"])
        validate(rec, g not in ref)
        if g not in ref:
            fresh[g] = rec
    resistant = {g for g, r in fresh.items() if r["probe"] == "undecided"}
    counts.update(
        dict(
            labels=len(labels),
            keys=len(reps),
            fresh=len(fresh),
            single_fresh=len(found[0] - ref),
            pair_fresh=len(found[1] - ref),
        )
    )
    result = dict(
        counts=counts,
        probe=Counter(r["probe"] for r in fresh.values()),
        native=Counter(r["native"]["status"] for r in decisions),
        independent=Counter(r["independent"]["status"] for r in decisions if "independent" in r),
    )
    for k, name in enumerate(("early", "both"), 1):
        summary = measure(parents, traces, ref, scores, stop, records, fresh, resistant, k)
        if summary is None:
            return
        if k == 1:
            for arm in ("one", "two"):
                del summary["arms"][arm]
                del summary["vs_random"][arm]
        result[name] = summary
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
