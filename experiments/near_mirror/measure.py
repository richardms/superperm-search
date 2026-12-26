"""How far from mirror-symmetric are the known finishes of the main paths of 5,905?

Reads the list of every finish of the 91 written main paths (`data/cross_finish/every_finish_5905.jsonl`: four
finishes each) and prints, and writes as JSON:
  - for all 91: in how many loops the four finishes differ from each other;
  - for the main paths whose set of 1-cycles is its own mirror image: in how many loops each finish differs
    from its mirror image, and which finish the mirror image is.

usage: measure.py [OUT.json]
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))

from symmetries import T, maps, symmetries  # noqa: E402

SOURCE = ROOT / "data" / "cross_finish" / "every_finish_5905.jsonl"


def measure(source=SOURCE) -> dict:
    table, names = maps()
    TC = np.asarray(T.tc_cycles)
    key = {tuple(sorted(int(c) for c in row)): q for q, row in enumerate(TC)}
    between, mirrored, paths = collections.Counter(), collections.Counter(), []
    for line in open(source):
        r = json.loads(line)
        F = r["finishes"]
        F = json.loads(F) if isinstance(F, str) else F
        sets = [frozenset(f) for f in F]
        between[tuple(sorted(len(a - b) for i, a in enumerate(sets) for b in sets[i + 1:]))] += 1
        mirror_maps = [s for s in symmetries(r["route"], table, names) if s[1] == 1]
        row = dict(route=r["route"], loops=len(F[0]), mirror=None)
        if mirror_maps:
            sr = table[names.index(mirror_maps[0])]
            lm = np.array([key[tuple(sorted(int(sr[c]) for c in row_))] for row_ in TC])
            images = [frozenset(int(lm[q]) for q in f) for f in sets]
            assert all(im in sets for im in images)
            row["mirror"] = dict(renaming=mirror_maps[0][0], unpaired=[len(f - im) for f, im in zip(sets, images)],
                                 image_is_finish=[sets.index(im) for im in images])
            mirrored[tuple(sorted(row["mirror"]["unpaired"]))] += 1
        paths.append(row)
    return dict(main_paths=len(paths), mirror_symmetric=sum(1 for p in paths if p["mirror"]),
                loops_differing_between_the_four_finishes={" ".join(map(str, k)): v for k, v in between.items()},
                loops_without_mirror_partner={" ".join(map(str, k)): v for k, v in mirrored.items()},
                paths=paths)


if __name__ == "__main__":
    out = measure()
    print({k: v for k, v in out.items() if k != "paths"})
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + "\n")
