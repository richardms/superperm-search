"""The compiled lister of closed chains with a rotational symmetry (issue 103)."""
import gzip
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "long_rings"))

pytest.importorskip("numba")

from rings import grow, texts  # noqa: E402
from superperm.routes import _mirror_code, lay  # noqa: E402

STORED = ROOT / "data" / "sym_chains" / "chains_all4_m24.jsonl.gz"


def pairs(unit):
    return [(int(d), j or "321") for d, j in re.findall(r"(\d)(?:\[(\d+)\])?", unit)]


def canon(unit):
    """a closed chain up to the row it is walked from and up to its mirror image"""
    p = pairs(unit)
    m = len(p)
    q = [(p[(m - 1 - i) % m][0], _mirror_code(p[(m - 2 - i) % m][1])) for i in range(m)]
    return min(tuple(s[t:] + s[:t]) for s in (p, q) for t in range(m))


def stored(k, most, rows, joins):
    out = {}
    for line in gzip.open(STORED, "rt"):
        r = json.loads(line)
        p = pairs(r["unit"])
        if r["k"] == k and len(p) <= most and {d for d, j in p} <= set(rows) and {j for d, j in p} <= set(joins):
            out[canon(r["unit"])] = r
    return out


@pytest.mark.skipif(not STORED.exists(), reason="the list of issue 48 is not there")
@pytest.mark.parametrize("k,most,rows,joins,chains", [
    (2, 22, (6, 4, 3), ("321", "4321"), 74), (3, 24, (6, 4, 3), ("321", "4321"), 15),
    (4, 24, (6, 4, 3), ("321", "4321"), 5), (2, 18, (6, 5, 4, 3), ("321", "4321", "4312", "312"), None)])
def test_same_closed_chains_as_the_list_of_issue_48(k, most, rows, joins, chains):
    found, counts, nodes = grow(k, most, 5, list(joins), list(rows), keep_all=True)
    want = stored(k, most, rows, joins)
    mine = {}
    for unit, text, value, nrows, chain_value, good in found:
        mine.setdefault(canon(unit), []).append((unit, text, value, nrows, chain_value, good))
    assert set(mine) == set(want) and (chains is None or len(want) == chains)
    assert sum(a for a, b in counts.values()) == len(found)
    for c, group in mine.items():
        for unit, text, value, nrows, chain_value, good in group:
            assert good == want[c]["first"] and nrows == want[c]["rows"] and chain_value == want[c]["V"]
            path = lay(text, 7, 0)                              # cut open it is a main path of the value given
            assert path is not None and len(path.rows) == nrows and path.score == value
            assert value == chain_value + 5 * (max(len(j) for d, j in pairs(unit)) - 3)


def test_parts_together_are_the_whole_list():
    whole, counts, nodes = grow(2, 20, 5, ["321", "4321"], [6, 4, 3])
    parts = [grow(2, 20, 5, ["321", "4321"], [6, 4, 3], part=p, nparts=3) for p in range(3)]
    assert sorted(whole) == sorted(x for found, _, _ in parts for x in found)
    assert nodes == sum(n for _, _, n in parts) and len(whole) == 22


def test_text_of_a_closed_chain():
    unit, text, beyond = texts([("321", 6), ("4321", 4), ("321", 3)], 2)
    assert (unit, text, beyond) == ("6[4321]43", "43" + "6[4321]43" + "6", 1)
