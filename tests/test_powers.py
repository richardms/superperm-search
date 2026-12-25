"""The lister of main paths that walk one unit several times in a row (issue 105)."""
import itertools
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "powers"))

pytest.importorskip("numba")

from powers import grow, tag  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import lay  # noqa: E402


def by_hand(r, most, vmin, joins, rows, connectors):
    """every unit text, every choice of connectors, laid by superperm.routes.lay"""
    out = {}
    for m in range(1, most + 1):
        for ds in itertools.product(rows, repeat=m):
            for js in itertools.product(joins, repeat=m - 1):
                unit = str(ds[0]) + "".join(tag(j) + str(d) for j, d in zip(js, ds[1:]))
                if lay(unit, 7, 0) is None:
                    continue
                for con in itertools.product(connectors, repeat=r - 1):
                    text = unit + "".join(tag(c) + unit for c in con)
                    path = lay(text, 7, 0)
                    if path is not None and path.score >= vmin and (720 - len(path.cycles)) % 5 == 0:
                        out[text] = (path.score, len(path.rows))
    return out


@pytest.mark.parametrize("r,most,vmin,joins,rows,connectors", [
    (2, 6, -10, ("321", "4321"), (6, 4, 3), ("321", "4321")),
    (2, 5, -20, ("321", "4321", "4312"), (6, 5, 3), ("321", "312", "4231")),
    (3, 4, -15, ("321", "4321"), (6, 4), ("321", "312", "231", "132", "213", "4321")),
    (4, 3, -40, ("321",), (6, 4, 3), ("321", "4321", "4312"))])
def test_same_main_paths_as_by_hand(r, most, vmin, joins, rows, connectors):
    want = by_hand(r, most, vmin, joins, rows, connectors)
    found, counts, nodes = grow(r, most, vmin, list(joins), list(rows), list(connectors), keep_all=True)
    mine = {text: (value, nrows) for unit, con, text, value, nrows, good in found}
    assert len(mine) == len(found) and mine == want and len(want) > 20
    assert sum(a for a, b in counts.values()) == len(found)
    parts = [grow(r, most, vmin, list(joins), list(rows), list(connectors), part=p, nparts=3, keep_all=True)
             for p in range(3)]
    assert sorted(found) == sorted(x for f, _, _ in parts for x in f) and nodes == sum(n for _, _, n in parts)


def test_first_test_is_a_proof():
    found, counts, nodes = grow(2, 14, 5, ["321", "4321"], [6, 4, 3], ["321", "4321"], keep_all=True)
    bad = [f for f in found if not f[5]]
    assert len(bad) > 10
    for unit, con, text, value, nrows, good in bad[:: max(1, len(bad) // 25)]:
        assert settle(text, 7, 0, 1000)[0] == "dead"
