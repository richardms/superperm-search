"""Pieces cut out of the known 5,905 main paths (issue 79).

A piece is a run of consecutive rows of a known main path, with the joins between them.  Its value says what a
finish would give: 15 a string of 5,905 on a shorter main path, 10 a string of 5,906.

usage: pieces.py list OUT.jsonl [MIN_ROWS]      every piece of value 10 or 15 and the verdict of the plain search
       pieces.py bars IN.jsonl OUT.jsonl CAP    the undecided ones again: each symbol barred from hopping in turn
       pieces.py any  IN.jsonl OUT.jsonl CAP    the undecided ones of value 15 again: any finish, other search

"dead" from `list` and `any` is a proof that the piece has no finish.  "dead" from `bars` is a proof only for
finishes in which that symbol never hops.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))
from superperm.forest import settle  # noqa: E402
from superperm.routes import lay, mirror, parse, unparse  # noqa: E402

KNOWN = ROOT / "data" / "cross_finish" / "every_finish_5905.jsonl"


def pieces(routes, values=(10, 15), min_rows: int = 12) -> dict:
    """{piece: (value, rows)}; a piece and its mirror image once (the smaller text of the two)."""
    out = {}
    for text in routes:
        toks = parse(text)
        for i in range(len(toks)):
            for j in range(i + min_rows, len(toks) + 1):
                if i == 0 and j == len(toks):
                    continue
                sub = unparse(toks[i:j - 1] + [(toks[j - 1][0], "")])
                k = lay(sub, 7)
                if k is not None and k.score in values:
                    out.setdefault(min(sub, mirror(sub)), (k.score, j - i))
    return out


def known_routes() -> list[str]:
    return sorted({json.loads(x)["route"] for x in open(KNOWN)})


def listing(out_path: str, min_rows: int = 12, cap: int = 200_000) -> None:
    found = pieces(known_routes(), min_rows=min_rows)
    with open(out_path, "w") as f:
        for text, (value, rows) in sorted(found.items(), key=lambda kv: (-kv[1][0], kv[1][1], kv[0])):
            res, loops, steps = settle(text, 7, 0, cap, 0)
            rec = dict(route=text, value=value, rows=rows, own_mirror=text == mirror(text), result=res,
                       steps=int(steps))
            if res == "works":
                rec["loops"] = sorted(int(q) for q in loops)
            f.write(json.dumps(rec) + "\n")


def again(in_path: str, out_path: str, cap: float, bars: bool) -> None:
    from whole import whole
    with open(out_path, "w") as f:
        for line in open(in_path):
            r = json.loads(line)
            if r["result"] != "open" or (not bars and r["value"] != 15):
                continue
            for barred in ([(b,) for b in range(7)] if bars else [()]):
                d = whole(r["route"], barred, cap, 0)
                rec = dict(route=r["route"], value=r["value"], rows=r["rows"], never_hop=d["still"],
                           result=d["result"], steps=d["nodes"])
                if d["result"] == "works":
                    rec.update(length=d["length"], loops=d["loops"], string=d["string"])
                f.write(json.dumps(rec) + "\n")
                f.flush()


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "list":
        listing(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 12)
    else:
        again(sys.argv[2], sys.argv[3], float(sys.argv[4]), bars=mode == "bars")
