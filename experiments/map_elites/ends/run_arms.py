"""Replace one end with up to seven rows, even if no parent has those rows."""

import argparse
from collections import Counter
import gzip
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pool import run_arms as pool
from resistant.labels import replay_labels
from resistant.recount import native_solver, solve, validate
from resistant.run_arms import pin
from replay import ROWS, mirror, stopped
from graphs import graph_key
from run_arms import save, digest
from split_check import initial
import verify as v

EVIDENCE = ROOT / "evidence" / "ends.json.gz"
ORDERS = ["".join(p) for p in itertools.permutations("123")]


def distinct(route):
    """Check the tail by walking letters before offering it as a native prefix."""
    seen = set()
    p = v.ID
    for d, j in ROWS.findall(route):
        for i in range(int(d)):
            x = p[-1] + p[:-1]
            c = v.lookup[x]
            if c in seen:
                return False
            seen.add(c)
            p = v.step(x, "21" if i + 1 < int(d) else (j or "321"))
    return True


def make_parts(tails, values):
    # Each synthetic tail scores at most three. Two synthetic tails cannot
    # have total score 20. The native search runs only the new prefix indices.
    old = set(tails)
    hist = Counter(values)
    for length in (1, 2, 3):
        counts = Counter(attempts=0, existing=0, collision=0, new=0)
        new = []
        for ds in itertools.product(range(1, 7), repeat=length):
            value = sum(ds) - 5 * length
            weight = 6 * hist[20 - value]
            if not weight:
                continue
            for joins in itertools.product(ORDERS, repeat=length - 1):
                s = "".join(
                    str(d) + ("[" + j + "]" if j != "321" else "")
                    for d, j in zip(ds, (*joins, "321"), strict=True)
                )
                counts["attempts"] += weight
                if s in old:
                    counts["existing"] += weight
                elif not distinct(s):
                    counts["collision"] += weight
                else:
                    assert distinct(mirror(s))
                    new.append(s)
                    counts["new"] += weight
        assert len(new) == len(set(new))
        assert counts["attempts"] == sum(counts[k] for k in ("existing", "collision", "new"))
        yield length, new, dict(counts)


def extensions(tails, values, stop):
    """Enumerate simple ends only. Independently count the unfiltered product."""
    old = set(tails)
    hist = Counter(values)
    moves = []
    for p in v.perms:
        x = p[-1] + p[:-1]
        moves.append((1 << v.lookup[x], v.step(x, "21"), [v.step(x, j) for j in ORDERS]))
    table = dict(zip(v.perms, moves, strict=True))
    controls = iter(make_parts(tails, values))
    distribution = Counter({0: 1})
    for length in range(1, 8):
        expanded = Counter()
        for total, k in distribution.items():
            for d in range(1, 7):
                expanded[total + d - 5] += k * (6 if length > 1 else 1)
        distribution = expanded
        attempts = sum(k * 6 * hist[20 - score] for score, k in distribution.items())
        new = []
        counts = dict(attempts=attempts, existing=0, new=0)
        visits = 0

        def walk(p, used, score, remaining, prefix):
            nonlocal visits
            visits += 1
            if visits % 8192 == 0 and stop():
                raise InterruptedError
            # Remaining rows gain at most one each. The highest suffix score
            # is 22. Dropping a repeated class or insufficient gain is exact.
            for d in range(1, 7):
                bit, p, options = table[p]
                if used & bit:
                    break
                used |= bit
                value = score + d - 5
                if value + remaining - 1 < -2:
                    continue
                s = prefix + str(d)
                if remaining == 1:
                    weight = 6 * hist[20 - value]
                    if weight:
                        if s in old:
                            counts["existing"] += weight
                        else:
                            counts["new"] += weight
                            new.append(s)
                else:
                    for j, q in zip(ORDERS, options, strict=True):
                        walk(
                            q, used, value, remaining - 1, s + ("[" + j + "]" if j != "321" else "")
                        )

        try:
            walk(v.ID, 0, 0, length, "")
        except InterruptedError:
            return
        counts["collision"] = attempts - counts["existing"] - counts["new"]
        assert counts["collision"] >= 0
        if length <= 3:
            k, exact, stats = next(controls)
            assert k == length and sorted(new) == sorted(exact) and stats == counts
        else:
            yield length, new, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path)
    parser.add_argument("--pause-file", action="append", type=Path, default=[])
    parser.add_argument("--labels", action="store_true")
    parser.add_argument("--longer", action="store_true", help="Check lengths four through seven")
    args = parser.parse_args()
    dest = args.directory
    output = EVIDENCE.with_name("ends_long.json.gz") if args.longer else EVIDENCE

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
    if args.labels:
        assert dest is not None
        dest.mkdir(parents=True, exist_ok=True)
        data = json.loads(gzip.decompress(output.read_bytes()))
        words = {h[-1] for row in data["parts"] for h in row["hits"][2]}
        labels = sorted((s, 0) for s in words | set(map(mirror, words)))
        if labels:
            replay_labels(output, labels, dest, dest / "end-labels", stop)
        else:
            print("No surviving spelling")
        return

    if dest:
        dest.mkdir(parents=True, exist_ok=True)
        binary = ROOT / ("join_pool" + v.SUFFIX)
        files = [
            "escape.cpp",
            "join_pool.cpp",
            "ends/run_arms.py",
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
        pin(
            dest / "manifest.json",
            dict(longer=args.longer, files={f: digest(ROOT / f) for f in files}),
        )
    else:
        saved = json.loads(gzip.decompress(output.read_bytes()))
    base = pool.inputs(stop)
    if not base:
        return
    parents, reference = base
    for archive, sha in [
        (pool.ORIGINAL, "6c6b655e49971f00ca7a1fccd78521ab113a942e2224c9088eff0c58f61a1953"),
        (pool.EVIDENCE, "dd32727ce58bb9bde9ea334199632ae90cbfe15ea82947bc555689e82c176c07"),
    ]:
        assert digest(archive) == sha
        reference.update(
            graph_key(r["route"])
            for r in json.loads(gzip.decompress(archive.read_bytes()))["checks"]
        )
    assert len(reference) == 1160
    if args.longer:
        assert (
            digest(EVIDENCE) == "8ead7a7bfbc3024a138716c9ffe11054cf78beb37787fbb993be7448a56c0030"
        )
        reference.update(
            graph_key(r["route"])
            for r in json.loads(gzip.decompress(EVIDENCE.read_bytes()))["checks"]
        )
        assert len(reference) == 1161
    tails, kinds, values = pool.sections(parents)
    assert max(values) == 22
    observed = set()
    parts = []
    report = {}
    hist = Counter(values)
    plan = extensions(tails, values, stop) if args.longer else make_parts(tails, values)
    for length, new, stats in plan:
        routes = set()
        nums = [0] * 5
        for first in range(0, max(1, len(new)), 8192):
            if stop():
                return
            batch = new[first : first + 8192]
            words = batch + tails
            groups = [2] * len(batch) + kinds
            n = len(batch)
            expected = [
                0,
                0,
                sum(
                    6 * hist[20 + 5 * length - sum(int(d) for d, _ in ROWS.findall(s))]
                    for s in batch
                ),
            ]
            if dest:
                path = dest / f"part-{length}-{first}.json"
                if path.exists():
                    row = json.loads(path.read_bytes())
                else:
                    if batch:
                        payload = "".join(f"{g} {s}\n" for g, s in zip(groups, words, strict=True))
                        row = pool.run(binary, payload, 0, n)
                    else:
                        row = dict(
                            lo=0, hi=0, counts=[[0] * 5 for _ in range(3)], hits=[[], [], []]
                        )
                    pool.check(row, words, groups, 0, n, expected)
                    save(path, row)
                print("Length", length, first + n, "of", len(new), row["counts"][2], flush=True)
            else:
                row = saved["parts"][len(parts)]
            routes.update(pool.check(row, words, groups, 0, n, expected)[2])
            nums = [a + b for a, b in zip(nums, row["counts"][2], strict=True)]
            parts.append(row)
        assert nums[0] == stats["new"]
        keys = {graph_key(s) for s in routes}
        report[length] = dict(
            **stats,
            ends=len(new),
            counts=nums,
            spellings=len(routes),
            keys=len(keys),
            fresh=len(keys - reference),
        )
        observed.update(routes)
    if stop():
        return
    assert len(report) == (4 if args.longer else 3)
    reps = {}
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
    if dest and not output.exists():
        tmp = output.with_suffix(".part")
        tmp.write_bytes(gzip.compress(json.dumps(archive, separators=(",", ":")).encode(), mtime=0))
        assert json.loads(gzip.decompress(tmp.read_bytes())) == archive
        tmp.replace(output)
    assert json.loads(gzip.decompress(output.read_bytes())) == archive
    print(
        json.dumps(
            dict(
                lengths=report,
                spellings=len(observed),
                keys=len(reps),
                fresh=len(fresh),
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
