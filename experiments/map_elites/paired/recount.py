"""Audit both matched trials and the extra coverage arm without a cloud account."""

from collections import Counter
import functools
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paired.plan import arguments, prepare, encode
from paired.worker import PHASES, HASH, check, sha
from graphs import graph_key
from replay import ROWS, canonical
from resistant.recount import native_solver, solve, validate
from run_arms import save, digest
from split_check import initial, classify
import verify as v

NAMES = ("one", "random", "guided", "full")
ARCHIVE = ROOT / "evidence"
FINGERPRINTS = {
    "paired": "318bb50d9b0702e69b3a77eba8f2253016f4cb318fe86bf7877866f501a0bc6f",
    "deep": "6d2aac262719bc9f31badca78bf5ea9e2094b753d3b3e6c350b033a6fef2c63a",
}


def read_records(data, k, n=607):
    ranges = [(0, 6)] + [(lo, min(lo + 20, n)) for lo in range(6, n, 20)]
    size = None
    for (lo, hi), part in zip(ranges, gzip.decompress(data).split(b"\nB "), strict=True):
        count, rs = check((b"B " if lo else b"") + part, lo, hi, k)
        if size is None:
            size = count
        assert size == count
        yield from rs


def tokens(s):
    rows = [m.group() for m in ROWS.finditer(s)]
    assert "".join(rows) == s
    return rows


def walk(p, rows):
    score = 0
    for row in rows:
        d = int(row[0])
        j = row[2:-1] or "321"
        assert sorted(j) == list(v.ID[: len(j)]) and 3 <= len(j) <= 4
        for _ in range(d - 1):
            p = v.step(p[-1] + p[:-1], "21")
        p = v.step(p[-1] + p[:-1], j)
        score += d - 5 * (len(j) - 2)
    return p, score


def witness(parent, cfg):
    width, budget, _, minimum, shift, four = cfg
    rows = tokens(parent)
    words = [v.ID]
    for r in rows:
        words.append(walk(words[-1], [r])[0])

    @functools.lru_cache(maxsize=None)
    def fragment(a, b, s):
        t = tokens(s)
        assert 0 <= a < b < len(rows) and minimum <= b - a <= width and 1 <= len(t) <= width
        assert t[0] != rows[a] and t[-1] != rows[b - 1]
        assert four or all(len(x) <= 6 for x in t)
        after, score = walk(words[a], t)
        assert after == words[b] and len(t) - score <= budget
        delta = score - walk(words[a], rows[a:b])[1]
        assert abs(delta) <= shift
        return delta

    def restore(hit):
        out = []
        last = -1
        diff = 0
        for i in range(0, len(hit) - 1, 3):
            a, b, s = int(hit[i]), int(hit[i + 1]), hit[i + 2]
            assert a > last
            out.extend(rows[max(0, last) : a])
            out.append(s)
            diff += fragment(a, b, s)
            last = b
        out.extend(rows[last:])
        assert diff == 0 and "".join(out) == hit[-1]

    return restore


@functools.lru_cache(maxsize=None)
def spelling(s):
    c = canonical(s)
    return c, graph_key(c)


def audit(name, payload, ref, raw, stop, reps):
    cfg = PHASES[name]
    totals = [Counter() for _ in NAMES]
    keys = [set() for _ in NAMES]
    metadata = Counter()
    labelled = set()
    pairs = []
    spell = set()
    source = {}
    for idx, (line, (meta, arms)) in enumerate(
        zip(payload.decode().splitlines(), read_records(raw, cfg[2]), strict=True)
    ):
        if stop():
            return
        parent, *values = line.split()
        heat = list(map(int, values))
        both = all(sum(heat[i::2]) for i in (0, 1))
        metadata.update(
            dict(zip(("edits", "singles", "pairs", "compensating", "overlapping", "both"), meta))
        )
        assert max(meta[1:3]) <= cfg[2]
        restore = witness(parent, cfg)
        outcomes = []
        rawsets = []
        for a, (nums, hits) in enumerate(arms):
            totals[a].update(
                dict(zip(("tried", "both", "common", "distinct", "no_gap", "passed"), nums))
            )
            found = set()
            textset = set()
            for hit in hits:
                restore(hit)
                s = hit[-1]
                textset.add(s)
                labelled.add(s)
                route, g = spelling(s)
                if g not in ref:
                    source.setdefault(g, {}).setdefault(NAMES[a], [idx, hit])
                reps[g] = min(reps.get(g, route), route)
                spell.add(route)
                found.add(g)
            assert len(textset) == len(hits)
            keys[a].update(found)
            outcomes.append(len(found - ref))
            rawsets.append(textset)
        assert rawsets[1] | rawsets[2] <= rawsets[3]
        pairs.append((both, arms[1][0][0] != arms[2][0][2], outcomes[1], outcomes[2]))

    def paired(rows):
        return dict(
            n=len(rows),
            guided=sum(y > x for _, _, x, y in rows),
            random=sum(x > y for _, _, x, y in rows),
            ties=sum(x == y for _, _, x, y in rows),
        )

    union = set.union(*keys)
    passing = []
    for s, g in sorted((reps[g], g) for g in union - ref):
        if classify(s)[0] == "undecided":
            passing.append(dict(route=s, examples=source[g]))
    return dict(
        resistant=passing,
        parents=len(pairs),
        labels=len(labelled),
        spellings=len(spell),
        keys=len(union),
        fresh=len(union - ref),
        info=metadata,
        arms={
            n: dict(**t, keys=len(k), fresh=len(k - ref)) for n, t, k in zip(NAMES, totals, keys)
        },
        all_pairs=paired(pairs),
        two_targets=paired([p for p in pairs if p[0]]),
        different_choices=paired([p for p in pairs if p[1]]),
        paired_only=len(keys[3] - keys[0] - ref),
        guided_only=len(keys[2] - keys[1] - ref),
        random_only=len(keys[1] - keys[2] - ref),
    )


def main():
    args, dest, stop = arguments()
    if stop():
        return
    export = args.mode == "export"
    assert export or args.mode == "replay"
    if export:
        payload = (dest / "parents.txt").read_bytes()
        keyfile = dest / "keys.json"
        assert digest(keyfile) == "c66ddae0009873557dd1f99f36ba0dbac706bd7b9a404590d3ec2796d88673a7"
        keys = map(bytes.fromhex, json.loads(keyfile.read_bytes()))
        ref = {(20, b[:720], b[720:]) for b in keys}
    else:
        base = prepare(stop)
        if not base:
            return
        parents, ref = base
        payload = encode(parents, stop)
        if not payload:
            return
    assert sha(payload) == HASH and len(ref) == 1161
    reports = {}
    reps = {}
    for phase, expected in FINGERPRINTS.items():
        target = ARCHIVE / (phase + "_pairs.gz")
        raw = ((dest / phase / "linux-trials.gz") if export else target).read_bytes()
        assert sha(raw) == expected
        report = audit(phase, payload, ref, raw, stop, reps)
        if report is None:
            return
        reports[phase] = report
        if export:
            if not target.exists():
                with target.open("xb") as f:
                    f.write(raw)
            assert target.read_bytes() == raw
            print(phase, json.dumps(report), flush=True)
    path = ARCHIVE / "pair_checks.json"
    if export:
        cache = dest / "checks"
        cache.mkdir(exist_ok=True)
        proofs = []
        with native_solver() as finish:
            for g, s in sorted(reps.items(), key=lambda item: item[1]):
                if stop():
                    return
                m, b, _ = v.check(0, 144, 0, s, 20, 20, positive=False)
                assert initial(m, b) is not None
                rec = solve(s, cache, stop, g not in ref, finish)
                if rec is None:
                    return
                other = rec.get("independent", {}).get("status")
                if other == "connected" or rec["native"]["status"] == other == "capped":
                    save(dest / "unresolved.json", rec)
                    return
                proofs.append(rec)
        if not path.exists():
            save(path, proofs)
        assert json.loads(path.read_bytes()) == proofs
    else:
        proofs = json.loads(path.read_bytes())
    assert [r["route"] for r in proofs] == sorted(reps.values())
    new = []
    for rec in proofs:
        fresh = graph_key(rec["route"]) not in ref
        validate(rec, fresh)
        if fresh:
            new.append(rec)
    reports["union"] = dict(
        keys=len(reps),
        fresh=len(new),
        labels=spelling.cache_info().currsize,
        native=dict(Counter(r["native"]["status"] for r in proofs)),
        independent=dict(Counter(r["independent"]["status"] for r in proofs if "independent" in r)),
        probe=dict(Counter(r["probe"] for r in new)),
    )
    print(json.dumps(reports, sort_keys=True), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
