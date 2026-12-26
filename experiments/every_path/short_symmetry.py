"""Reconcile the short-path symmetry counts of #147 with #137 (seven symbols).

Use a fresh scratch checkout of 85d80b27cd9af5351d71cd150bac4b292880f474. From its root,
with both research and PR #137 commits available locally, run

    git show d6a2ccd557649fa2565db59813ddf8bf4eeb90e4:experiments/every_path/loop_groups.py > experiments/every_path/loop_groups.py
    git show d6a2ccd557649fa2565db59813ddf8bf4eeb90e4:experiments/every_path/wider_verdicts.py > experiments/every_path/wider_verdicts.py

    python experiments/every_path/wider_verdicts.py > matches.jsonl
    python /path/to/short_symmetry.py matches.jsonl

The 94,459 initial paths include 807 with completed unrestricted negatives.
Of the 87 with nonidentity set symmetry, 70 are among those 807. This leaves
17 of 93,652 (16 palindromes and one other), all with reversal. The 27-row
exception below has distinct forward and reverse texts. A symmetry of
the occupied set need not preserve the route. No new finish verdict follows.
"""
import gzip
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path.cwd()))
from experiments.mirror_finish.symmetries import maps  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402


def routes(file, field, result):
    with gzip.open(Path("data") / file, "rt") as f:
        return {d["route"] for d in map(json.loads, f) if d[field] == result}


def symmetries(text, images):
    # Maps are permutations. Inclusion of every image suffices for equality.
    ids = lay(text).cycles
    on = np.zeros(len(images), bool)
    on[ids] = True
    candidates = np.flatnonzero(on[images[ids[0]]])
    for c in ids[1:]:
        if len(candidates) == 1:  # identity always survives
            break
        candidates = candidates[on[images[c, candidates]]]
    return candidates


def check(matches):
    narrow = routes("every_path/state_value15_27_to_40_rows.jsonl.gz", "result", "open")
    wider = routes("wider_make/verdicts_value15_30_to_38_rows.jsonl.gz", "settle", "open")
    with open(matches) as f:
        removed = {d["route"] for d in map(json.loads, f)}
    assert (len(narrow), len(wider), len(removed)) == (1866, 92593, 807)
    assert narrow.isdisjoint(wider) and removed <= wider
    initial = narrow | wider
    table, names = maps()
    images = table.T.copy()
    symmetric = set()
    for text in initial:
        keep = symmetries(text, images)
        if len(keep) > 1:
            assert len(keep) == 2 and sum(names[i][1] for i in keep) == 1
            symmetric.add(text)

    for group, expected in [(initial, (94459, 87, 72, 15)), (removed, (807, 70, 56, 14)),
                            (initial - removed, (93652, 17, 16, 1))]:
        subset = symmetric & group
        palindromes = sum(t == mirror(t) for t in subset)
        counts = len(group), len(subset), palindromes, len(subset) - palindromes
        print(*counts)
        assert counts == expected
    with gzip.open("data/mirror_finish/verdicts.jsonl.gz", "rt") as f:
        dead = {d["route"] for d in map(json.loads, f)
                if d["family"] == "plain" and d["result"] == "dead"}
    assert len(symmetric & dead) == 59
    assert len((symmetric - removed) & dead) == 16
    assert symmetric - removed - dead == {"666466646664664666466646666"}


if __name__ == "__main__":
    check(sys.argv[1])
