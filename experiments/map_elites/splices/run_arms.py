"""Bounded search for new routes by joining the resistant paths to any survivor."""

import argparse
from collections import Counter
import gzip
import itertools
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from resistant import mixed
from resistant.run_arms import pin
from resistant.recount import native_solver, solve, validate
from graphs import graph_key
from replay import canonical, mirror, ROWS, stopped
from run_arms import digest, save
from split_check import initial
import verify as v

EVIDENCE = ROOT / "evidence" / "splices.json.gz"


def inputs(stop):
    base = mixed.make_inputs(stop)
    if not base:
        return
    _, pool, reference = base
    recent = ROOT / "evidence" / "mixed_first.jsonl.gz"
    assert digest(recent) == "5218c5ba8ef748011c9c6183e0489fdb944f423421e524707ff84d137c1aaa04"
    with gzip.open(recent, "rt") as f:
        more = {}
        for line in f:
            if stop():
                return
            for _, s, *_ in json.loads(line)["hits"]:
                spelling = canonical(s)
                key = graph_key(spelling)
                if key not in reference:
                    more[key] = min(more.get(key, spelling), spelling)
    reference.update(more)
    pool = pool + sorted(more.values())
    assert len(reference) == 1146 and len(pool) == len({graph_key(s) for s in pool}) == 592
    return pool, reference


def suffix_values(pool):
    counts = Counter()
    for s in pool:
        for text in (s, mirror(s)):
            score = 0
            for k, (d, j) in enumerate(reversed(ROWS.findall(text)), 1):
                score += int(d) - (10 if len(j) == 4 else 5)
                if k >= 8:
                    counts[score] += 1
            assert score == 20
    return counts


def expected(s, width, counts):
    total = 0
    for text in (s, mirror(s)):
        score = 0
        for k, (d, j) in enumerate(ROWS.findall(text), 1):
            if k >= 8:
                need = 20 - score - int(d) + 5 * (width - 2)
                total += counts[need] * (6 if width == 3 else 24)
            score += int(d) - (10 if len(j) == 4 else 5)
    return total


def run(binary, payload, left, width):
    out = subprocess.check_output(
        [binary, str(left), str(width)], cwd=ROOT, text=True, input=payload
    )
    hits = []
    for line in out.splitlines():
        tag, *p = line.split()
        if tag == "W":
            hits.append([*map(int, p[:5]), *p[5:]])
        else:
            assert tag == "S" and line == out.splitlines()[-1]
            return dict(left=left, width=width, counts=list(map(int, p)), hits=hits)
    raise ValueError("No final count")


def check(row, pool, counts, left, width):
    assert (row["left"], row["width"]) == (left, width)
    n, legal, covered, passed, kept = row["counts"]
    assert n == expected(pool[left], width, counts)
    assert n >= legal >= covered >= passed >= kept == len(row["hits"])
    routes = set()
    for side, k, parent, other, j, order, route in row["hits"]:
        assert side in (0, 1) and other in (0, 1) and 0 <= parent < len(pool)
        a, b = pool[left], pool[parent]
        x = ROWS.findall(mirror(a) if side else a)
        y = ROWS.findall(mirror(b) if other else b)
        assert 8 <= k <= len(x) and 0 <= j <= len(y) - 8
        assert sorted(order) == list("1234"[:width])
        rows = x[: k - 1] + [(x[k - 1][0], order)] + y[j:]
        joined = "".join(d + ("[" + o + "]" if o and o != "321" else "") for d, o in rows)
        assert joined == route
        routes.add(canonical(route))
    assert len(routes) == kept
    return routes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", nargs="?", type=Path)
    p.add_argument("--preview", action="store_true")
    p.add_argument("--pause-file", action="append", default=[], type=Path)
    args = p.parse_args()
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
        binary = ROOT / ("splice" + v.SUFFIX)
        files = [
            "escape.cpp",
            "splice.cpp",
            "splices/run_arms.py",
            "perm.dat",
            "graph.txt",
            "resistant/mixed.py",
            "resistant/plan.py",
            "resistant/recount.py",
            "replay.py",
            "graphs.py",
            "split_check.py",
            "component_check.py",
            "donor.in",
            "verify.py",
            "evidence/mixed_first.jsonl.gz",
            binary.name,
            "treefinish" + v.SUFFIX,
        ]
        pin(dest / "manifest.json", {s: digest(ROOT / s) for s in files})
    else:
        assert not args.preview
        saved = json.loads(gzip.decompress(EVIDENCE.read_bytes()))
        assert len(saved["parts"]) == 38
    base = inputs(stop)
    if not base:
        return
    pool, reference = base
    if dest:
        pin(dest / "pool.json", pool)
    counts = suffix_values(pool)
    payload = "\n".join(pool) + "\n"
    routes = {3: set(), 4: set()}
    data = []
    for i, (left, width) in enumerate(itertools.product(range(19), (3, 4))):
        if stop():
            return
        if dest:
            path = dest / f"{left:02d}-{width}.json"
            if path.exists():
                row = json.loads(path.read_bytes())
            else:
                row = run(binary, payload, left, width)
                check(row, pool, counts, left, width)
                save(path, row)
            print("Part", i + 1, row["counts"], flush=True)
        else:
            row = saved["parts"][i]
        routes[width].update(check(row, pool, counts, left, width))
        data.append(row)
        if args.preview and i == 1:
            return
    all_routes = sorted(routes[3] | routes[4])
    reps = {}
    for s in all_routes:
        if stop():
            return
        m, b, _ = v.check(0, 144, 0, s, 20, 20, positive=False)
        assert initial(m, b) is not None
        reps.setdefault(graph_key(s), s)
    fresh = {g: s for g, s in reps.items() if g not in reference}
    if dest:
        cache = dest / "checks"
        cache.mkdir(exist_ok=True)
        proofs = []
        with native_solver() as finish:
            for s in sorted(fresh.values()):
                if stop():
                    return
                rec = solve(s, cache, stop, True, finish)
                if rec is None:
                    return
                if rec["independent"]["status"] == "connected" or (
                    rec["native"]["status"] == rec["independent"]["status"] == "capped"
                ):
                    save(dest / "unresolved.json", rec)
                    print("Saved for further checking", flush=True)
                    return
                proofs.append(rec)
    else:
        proofs = saved["checks"]
    assert [p["route"] for p in proofs] == sorted(fresh.values())
    for rec in proofs:
        validate(rec, True)
    archive = dict(parts=data, checks=proofs)
    if dest and not EVIDENCE.exists():
        temp = EVIDENCE.with_suffix(".part")
        temp.write_bytes(
            gzip.compress(json.dumps(archive, separators=(",", ":")).encode(), mtime=0)
        )
        assert json.loads(gzip.decompress(temp.read_bytes())) == archive
        temp.replace(EVIDENCE)
    assert json.loads(gzip.decompress(EVIDENCE.read_bytes())) == archive

    def totals(group):
        widths = set(group)
        numbers = [sum(v) for v in zip(*(r["counts"] for r in data if r["width"] in widths))]
        distinct = set().union(*(routes[w] for w in group))
        graphs = {graph_key(s) for s in distinct}
        return dict(
            counts=numbers, spellings=len(distinct), keys=len(graphs), fresh=len(graphs - reference)
        )

    print(
        json.dumps(
            dict(
                three=totals([3]),
                four=totals([4]),
                both=totals([3, 4]),
                probe=dict(Counter(p["probe"] for p in proofs)),
                exact=dict(Counter(p["native"]["status"] for p in proofs)),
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
