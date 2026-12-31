"""Rebuild every successful two-cut move and independently count the score-compatible trials."""

from collections import Counter
from functools import lru_cache
import gzip
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paired.plan import arguments, prepare
from paired.recount import tokens
from paired.worker import TURNS, turns, HASH, sha
from graphs import graph_key
from replay import canonical, mirror, ROWS
from resistant.labels import replay_labels
from resistant.run_arms import pin
from resistant.recount import native_solver, solve, validate
from split_check import initial
from run_arms import save, digest
import verify as v

ARCHIVE = ROOT / "evidence"
ORDERS = ["".join(p) for alphabet in ("123", "1234") for p in itertools.permutations(alphabet)]


def text(code):
    assert 0 <= code < 180
    q = ORDERS[code % 30]
    return str(1 + code // 30) + ("[" + q + "]" if q != "321" else "")


def score(s):
    return int(s[0]) - (10 if len(s) == 7 else 5)


@lru_cache(maxsize=None)
def count(a, b, terminal, reverse):
    lhs = Counter(score(text(i)) for i in range(180))
    rhs = Counter(range(-4, 2)) if terminal else lhs.copy()
    if not reverse:
        lhs[a] -= 1
        rhs[b] -= 1
    return sum(n * rhs[a + b - v] for v, n in lhs.items())


def verify_row(parent, rev, counts, hits):
    rows = tokens(parent)
    n = len(rows)
    values = list(map(score, rows))
    expected = 0
    for i in range(n - 1):
        for k in range(i + 1 + int(rev), n):
            b = values[k] if not rev else score(rows[i + 1][0] + rows[k][1:])
            expected += count(values[i], b, k == n - 1, rev)
    if counts is not None:
        assert expected == counts[0]
    for a, b, x, y, s in hits:
        i, k = int(a), int(b)
        assert 0 <= i < k < n
        left, right = text(int(x)), text(int(y))
        if rev:
            assert k > i + 1
            middle = tokens(mirror("".join(rows[i + 1 : k]) + rows[k][0]))[:-1]
        else:
            assert left != rows[i] and right != rows[k]
            middle = rows[i + 1 : k]
        assert s == "".join(rows[:i] + [left] + middle + [right] + rows[k + 1 :])
        assert k < n - 1 or len(right) == 1


def main():
    args, dest, stop = arguments()
    if stop():
        return
    export = args.mode == "export"
    assert export or args.mode in ("replay", "labels")
    archives = [ARCHIVE / (phase + "_turns.gz") for phase in TURNS]
    if args.mode == "labels":
        labels = set()
        for f in archives:
            with gzip.open(f, "rt") as data:
                labels.update((r.split()[-1], 0) for r in data if r.startswith("W "))
        dest.mkdir(parents=True, exist_ok=True)
        manifest = dest / "turn-archives.json"
        pin(manifest, {f.name: digest(f) for f in archives})
        if labels:
            replay_labels(manifest, sorted(labels), dest, dest / "turn-labels", stop)
        return

    if export:
        data = (dest / "parents.txt").read_bytes()
        assert sha(data) == HASH
        parents = [r.split()[0] for r in data.decode().splitlines()]
        keyfile = dest / "keys.json"
        assert digest(keyfile) == "c66ddae0009873557dd1f99f36ba0dbac706bd7b9a404590d3ec2796d88673a7"
        ref = {(20, b[:720], b[720:]) for b in map(bytes.fromhex, json.loads(keyfile.read_bytes()))}
    else:
        base = prepare(stop)
        if not base:
            return
        parents, ref = base
    ref.update(
        graph_key(r["route"]) for r in json.loads((ARCHIVE / "pair_checks.json").read_bytes())
    )
    assert len(ref) == 1180 and len(parents) == 607
    reps = {}
    union = set()
    report = {}
    for phase, target in zip(TURNS, archives, strict=True):
        raw = ((dest / phase / "trials.gz") if export else target).read_bytes()
        records = turns(gzip.decompress(raw), 0, 607)
        spell = set()
        labels = set()
        for s, (counts, hits) in zip(parents, records, strict=True):
            if stop():
                return
            verify_row(s, phase == "reverse", counts, hits)
            labels.update(h[-1] for h in hits)
        spell = {canonical(t) for t in labels}
        union.update(labels)
        keys = set()
        for s in sorted(spell):
            if stop():
                return
            g = graph_key(s)
            keys.add(g)
            reps[g] = min(reps.get(g, s), s)
        totals = [sum(x) for x in zip(*(r[0] for r in records))]
        report[phase] = dict(
            counts=totals,
            labels=len(labels),
            spellings=len(spell),
            keys=len(keys),
            fresh=len(keys - ref),
        )
        if export:
            if not target.exists():
                with target.open("xb") as f:
                    f.write(raw)
            assert target.read_bytes() == raw
            print(phase, report[phase], flush=True)
    path = ARCHIVE / "turn_checks.json"
    if export:
        cache = dest / "checks"
        cache.mkdir(exist_ok=True)
        proofs = []
        with native_solver() as finish:
            for g, s in sorted(reps.items(), key=lambda p: p[1]):
                if stop():
                    return
                m, b, _ = v.check(0, 144, 0, s, 20, 20, positive=False)
                assert initial(m, b) is not None
                r = solve(s, cache, stop, g not in ref, finish)
                if r is None:
                    return
                other = r.get("independent", {}).get("status")
                if other == "connected" or r["native"]["status"] == other == "capped":
                    save(dest / "unresolved.json", r)
                    return
                proofs.append(r)
        if not path.exists():
            save(path, proofs)
        assert json.loads(path.read_bytes()) == proofs
    else:
        proofs = json.loads(path.read_bytes())
    assert [p["route"] for p in proofs] == sorted(reps.values())
    new = []
    for r in proofs:
        fresh = graph_key(r["route"]) not in ref
        validate(r, fresh)
        if fresh:
            new.append(r)
    report["union"] = dict(
        labels=len(union),
        keys=len(reps),
        fresh=len(new),
        native=dict(Counter(r["native"]["status"] for r in proofs)),
        independent=dict(Counter(r["independent"]["status"] for r in proofs if "independent" in r)),
        probe=dict(Counter(r["probe"] for r in new)),
    )
    print(json.dumps(report, sort_keys=True), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
