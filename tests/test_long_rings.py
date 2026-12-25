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


DATA = ROOT / "data" / "long_rings"


@pytest.mark.skipif(not (DATA / "verdicts_half_turn.jsonl.gz").exists(), reason="data file not there")
def test_stored_half_turn_chains_are_all_dead():
    counts = json.load(open(DATA / "counts_half_turn.json"))
    rows = [json.loads(x) for x in gzip.open(DATA / "verdicts_half_turn.jsonl.gz", "rt")]
    assert (counts["k"], counts["mmax"], counts["joins"], counts["rows"]) == (2, 37, ["321", "4321"], [6, 4, 3])
    assert sum(a for _, _, a, _ in counts["counts"]) == 381841 and sum(b for _, _, _, b in counts["counts"]) == 3792
    assert len(rows) == 3792 and {r["result"] for r in rows} == {"dead"} and max(r["rows"] for r in rows) == 74
    assert all(("source" in r) == (r["rows"] <= 48) and (r["tool"] == "settle") == (r["rows"] >= 50) for r in rows)
    assert sorted({r["value"] for r in rows}) == [10, 15, 20, 25]
    assert sum(r["value"] == 15 for r in rows) == 1610            # value 10 with a [4321] join: cut there
    for r in rows[::97]:                                             # cut open, a chain is the main path given
        path = lay(r["route"], 7, 0)
        m = len(pairs(r["unit"]))
        assert path is not None and len(path.rows) == r["rows"] == 2 * m and path.score == r["value"]
        assert r["value"] == r["chain_value"] + 5 * ("[4321]" in r["unit"])
        assert r["route"].replace("[4321]", "").count("") - 1 == 2 * m


@pytest.mark.skipif(not (DATA / "verdicts_third_turn.jsonl.gz").exists(), reason="data file not there")
def test_stored_third_turn_chains():
    counts = json.load(open(DATA / "counts_third_turn.json"))
    assert counts["counts"] == [[33, 15, 1, 1], [45, 15, 3, 3], [57, 15, 8, 0], [69, 15, 16, 0], [75, 15, 40, 0]]
    rows = [json.loads(x) for x in gzip.open(DATA / "verdicts_third_turn.jsonl.gz", "rt")]
    assert len(rows) == 4 and all(r["result"] == "dead" and r["k"] == 3 for r in rows)


def test_units_of_any_value():
    """step 1 (`any` on the command line, issue 112): units whose value is no multiple of 5 are listed too"""
    five, c5, n5 = grow(2, 16, 3, ["321", "4321"], [6, 4, 3], keep_all=True)
    every, c1, n1 = grow(2, 16, 3, ["321", "4321"], [6, 4, 3], keep_all=True, step=1)
    assert n5 == n1 == 27164 and (len(five), len(every)) == (2, 63)
    assert {x for x in every if (x[4] // 2) % 5 == 0} == set(five)
    assert c5 == {(32, 10): [2, 2]} and c1[(16, 8)] == [1, 1] and c1[(26, 6)] == [12, 10]
    assert "6646664666466646" in {text for unit, text, *rest in every}        # the 16-row chain `4666`x4
