"""Pieces of main paths between joins [4321], and runs of them that lay one after another (issue 281).

Every known main path of 5,905 is two end parts and four middle segments between five joins [4321].  A piece is
what stands between two joins [4321] of a main path.  `runs(pieces, most)` lays every run of pieces joined by
[4321] (from the identity, as `superperm.routes.lay` does; a main path is a relative word, so this decides it for
every start) and keeps those that meet no 1-cycle twice: a run lays only if the run without its last piece lays, so
the runs of each length are found from those one shorter.

    python stack.py ROUTES.jsonl [MOST]     (ROUTES: a "route" on each line; prints the count of runs by length)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from superperm.routes import lay  # noqa: E402

JOIN = '[4321]'


def pieces(routes) -> list[str]:
    """The different pieces between two joins [4321] of the given routes, sorted."""
    out = set()
    for r in routes:
        out.update(r.split(JOIN)[1:-1])
    return sorted(out)


def lays(text: str) -> bool:
    return lay(text, 7) is not None


def runs(P: list[str], most: int = 6) -> dict[int, list[list[str]]]:
    """length -> every run of that many pieces of P, joined by [4321], that lays; stops at the first empty length."""
    level = [[p] for p in P if lays(p)]
    out = {1: level}
    for n in range(2, most + 1):
        level = [s + [p] for s in level for p in P if lays(JOIN.join(s + [p]))]
        out[n] = level
        if not level:
            break
    return out


if __name__ == '__main__':
    routes = [json.loads(x)['route'] for x in open(sys.argv[1]) if x.strip()]
    most = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    P = pieces(routes)
    print(len(P), 'pieces;', {n: len(v) for n, v in runs(P, most).items()})
