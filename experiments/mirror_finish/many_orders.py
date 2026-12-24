"""Many finishes of main paths that are known to work: collect the runs of more_seeds.py and say how far apart
the finishes are (the structure census of issue 77).

usage: many_orders.py OUT.jsonl.gz OUT_STRINGS.txt.xz RESULTS.jsonl [MORE.jsonl ...]

OUT: one line per different string (checked again): fingerprint, length, route, rows, never_hop, seed, steps,
known_before (the string was stored before these runs), loops, walked, flips (four-loop flips of issue 73 that
apply to the finish), and distances in walked 2-cycles:
  apart_stored   from the nearest structure of the census store (everything stored before this run);
  apart_in_run   from the nearest other string of this file (0 for a shared structure or a file of one string);
  structure      number of its structure in this file (strings with the same walked 2-cycles share it);
  group75        its group when strings that share 75% are chained.
OUT_STRINGS: the strings, one per line, in the same order.  Prints a summary and a table by main path.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import lzma
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "experiments" / "structure_census"))
sys.path.insert(0, str(ROOT / "experiments" / "cross_finish"))
sys.path.insert(0, str(ROOT))
from cross import MainPath  # noqa: E402
from flips import flips_of  # noqa: E402
from nearest import STORE  # noqa: E402
from structure import classes, shared, walked  # noqa: E402
from superperm.corpus import canonical  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import lay  # noqa: E402


def stored_before() -> set:
    """canonical forms of the strings stored before these runs: everything under data/ outside mirror_finish
    (collect.stored) and the three string files of the earlier mirror searches"""
    from collect import stored
    known = stored()
    for name in ("strings_mirror.jsonl", "strings_second_pass.jsonl", "strings_other_joins.jsonl"):
        for line in open(ROOT / "data" / "mirror_finish" / name):
            known.add(canonical(json.loads(line)["string"]))
    return known


def gather(files) -> list[dict]:
    """The working runs, one per different string (the first seen)."""
    seen, out = set(), []
    known = stored_before()
    for f in files:
        for line in open(f):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:            # a run still being written
                continue
            if r.get("result") != "works":
                continue
            w = r["string"]
            assert is_superpermutation(w, 7) and len(w) == r["length"]
            key = canonical(w)
            if key in seen:
                continue
            seen.add(key)
            out.append(dict(sha=hashlib.sha256(key.encode()).hexdigest()[:16], length=len(w), route=r["route"],
                            rows=len(lay(r["route"], 7).rows), never_hop=r["still"], seed=r.get("seed", 0),
                            steps=r["nodes"], known_before=key in known, loops=r["loops"], string=w))
    return out


def isolation(rows: list[dict], sample: int = 300, seed: int = 0) -> dict:
    """Adds `flips` to every row: the number of four-loop flips of issue 73 that apply to its finish (each would
    give a finish 4 loops away).  -> how many of `sample` random pairs of finishes of one main path differ in
    more than one part (cross.MainPath.parts: only then can a part be swapped to give a third finish)."""
    paths, by = {}, {}
    for i, r in enumerate(rows):
        P = paths.setdefault(r["route"], MainPath(r["route"]))
        r["flips"] = len(flips_of(P, P.tree(r["loops"])))
        by.setdefault(r["route"], []).append(i)
    rnd = random.Random(seed)
    pairs = [(i, j) for idx in by.values() for a, i in enumerate(idx) for j in idx[a + 1:]]
    pairs = rnd.sample(pairs, min(sample, len(pairs)))
    more = 0
    for i, j in pairs:
        P = paths[rows[i]["route"]]
        more += len(P.parts(P.tree(rows[i]["loops"]), P.tree(rows[j]["loops"]))) > 1
    return dict(strings_with_a_flip=sum(r["flips"] > 0 for r in rows), pairs_tried=len(pairs),
                pairs_with_more_than_one_part=more)


def measure(rows: list[dict]) -> dict:
    """Adds walked, apart_stored, apart_in_run, structure and group75 to every row; -> summary."""
    X = np.array([walked(r["string"]) for r in rows])
    size = X.sum(axis=1)
    d = np.load(STORE)
    Y = np.unpackbits(d["walked"], axis=1)[:, :840].astype(bool)
    far = np.maximum(size[:, None], Y.sum(axis=1)[None, :]) - shared(X, Y)
    S = shared(X)
    D = np.maximum(size[:, None], size[None, :]) - S
    same = classes(S, size, apart=0)
    g75 = classes(S, size, part=0.75)
    near = (D + 999 * np.eye(len(rows), dtype=D.dtype)).min(axis=1) if len(rows) > 1 else np.zeros(1, int)
    for i, r in enumerate(rows):
        r.update(walked=int(size[i]), apart_stored=int(far[i].min()), apart_in_run=int(near[i]),
                 structure=int(same[i]), group75=int(g75[i]))
    reps = np.array([np.flatnonzero(same == c)[0] for c in sorted(set(same.tolist()))])
    iu = np.triu_indices(len(reps), 1)
    pair = D[np.ix_(reps, reps)][iu]
    paths = []
    for route in sorted({r["route"] for r in rows}, key=lambda t: (len(lay(t, 7).rows), t)):
        idx = [i for i, r in enumerate(rows) if r["route"] == route]
        st = sorted({int(same[i]) for i in idx})
        rp = [next(i for i in idx if same[i] == c) for c in st]
        pp = D[np.ix_(rp, rp)][np.triu_indices(len(rp), 1)]
        paths.append(dict(route=route, rows=rows[idx[0]]["rows"], strings=len(idx),
                          new=sum(not rows[i]["known_before"] for i in idx), structures=len(st),
                          groups_at_75=len({int(g75[i]) for i in idx}),
                          pairs=[int(pp.min()), int(np.median(pp)), int(pp.max())] if len(pp) else []))
    return dict(strings=len(rows), new_strings=sum(not r["known_before"] for r in rows), main_paths=len(paths),
                structures=len(reps), groups_at_75=len(set(g75.tolist())),
                apart_stored=[int(far.min(axis=1).min()), int(np.median(far.min(axis=1))), int(far.min(axis=1).max())],
                pairs_of_structures=[int(pair.min()), int(np.median(pair)), int(pair.max())] if len(pair) else [],
                paths=paths)


if __name__ == "__main__":
    out, out_s = Path(sys.argv[1]), Path(sys.argv[2])
    rows = gather(sys.argv[3:])
    summary = measure(rows)
    summary.update(isolation(rows))
    with lzma.open(out_s, "wt") as f:
        for r in rows:
            f.write(r.pop("string") + "\n")
    with gzip.open(out, "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    paths = summary.pop("paths")
    print(json.dumps(summary))
    print("| main path | rows | strings | not stored before | structures | groups at 75% | "
          "pairs of structures apart (least, median, most) |")
    print("|---|---|---|---|---|---|---|")
    for p in paths:
        print(f"| `{p['route']}` | {p['rows']} | {p['strings']} | {p['new']} | {p['structures']} | "
              f"{p['groups_at_75']} | {', '.join(map(str, p['pairs'])) if p['pairs'] else ''} |")
