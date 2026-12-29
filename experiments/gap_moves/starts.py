"""The 55 starts of issue 287: the working main paths of 5,907 with M below 300 in data/gap_walk (issue 277) and
data/gap_up (issue 283), each with the string its first finish spells, in the canonical form of
`region_novel.canon`.

Start I is the I-th string in `family_relink.family` order (sorted by the sha256 of the canonical form), the order in
which `price_walk.py` reads a file as FILE:I.  data/gap_moves names every start by this I.  STRINGS.txt gets the
strings in the order of the source files, ROUTES.txt (if given) the stored route of each start in the order of I,
for `mid_relay.py`.

    python experiments/gap_moves/starts.py STRINGS.txt [ROUTES.txt]
"""
from __future__ import annotations

import hashlib
import json
import lzma
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
for d in ("region_walk", "region_control"):
    sys.path.insert(0, str(ROOT / "experiments" / d))
import region_novel as N  # noqa: E402
from superperm.routes import build_string  # noqa: E402

SOURCES = ("data/gap_walk/main_paths.jsonl.xz", "data/gap_up/main_paths.jsonl.xz")


def starts() -> list[dict]:
    """M, canonical string, source folder and stored route of each start, in the order of the source files."""
    out = []
    for f in SOURCES:
        for x in lzma.open(ROOT / f, "rt"):
            p = json.loads(x)
            if p["L"] == 5907 and p["M"] < 300:
                s = N.canon(build_string(p["route"], p["finishes"][0]["loops"]))
                out.append(dict(M=p["M"], string=s, source=f.split("/")[1], route=p["route"]))
    return out


def numbered() -> list[dict]:
    """The starts in the order of their number I (`family_relink.family` order)."""
    return sorted(starts(), key=lambda r: hashlib.sha256(r["string"].encode()).hexdigest())


if __name__ == "__main__":
    rows = starts()
    Path(sys.argv[1]).write_text("".join(r["string"] + "\n" for r in rows))
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text("".join(r["route"] + "\n" for r in numbered()))
    print(len(rows), "starts written to", " and ".join(sys.argv[1:]))
