"""The lister of main paths that walk one unit several times in a row (issue 105)."""
import gzip
import itertools
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "powers"))

pytest.importorskip("numba")

from powers import grow, join_codes, tag  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import lay  # noqa: E402

DATA = ROOT / "data" / "powers"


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


def test_join_words():
    assert join_codes("321,4321") == ["321", "4321"] and len(join_codes("all3")) == 5 and len(join_codes("all4")) == 28
    assert join_codes("all3,4321") == join_codes("all3") + ["4321"] and "1234" not in join_codes("all4")


@pytest.mark.skipif(not (DATA / "verdicts_squares.jsonl.gz").exists(), reason="data file not there")
def test_stored_squares():
    rows = [json.loads(x) for x in gzip.open(DATA / "verdicts_squares.jsonl.gz", "rt")]
    counts = json.load(open(DATA / "counts_squares.json"))
    assert sum(b for _, _, a, b in counts["counts"]) == len(rows) == 4010
    assert all(r["route"] == r["unit"] + tag(r["connectors"][0]) + r["unit"] and r["copies"] == 2 for r in rows)
    assert all(r["result"] == "dead" for r in rows)                       # no square can be finished
    assert sum(r["value"] == 20 for r in rows) == 244 and sum(r["value"] == 25 for r in rows) == 2
    found, hist, nodes = grow(2, 23, 15, ["321", "4321"], [6, 4, 3], join_codes("all4"))   # the short end again
    assert {text for _, _, text, _, _, _ in found} == {r["route"] for r in rows if r["rows"] <= 46}
    for r in [r for r in rows if r["tool"] == "settle" and r["steps"] <= 2000][::300]:
        assert lay(r["route"], 7, 0).score == r["value"] and settle(r["route"], 7, 0, 100_000)[0] == "dead"


@pytest.mark.skipif(not (DATA / "verdicts_squares.jsonl.gz").exists(), reason="data file not there")
def test_every_cut_chain_of_issue_103_is_a_square():
    """two listers, one family: a closed chain with a half turn, cut at a join, is a square"""
    squares = {json.loads(x)["route"] for x in gzip.open(DATA / "verdicts_squares.jsonl.gz", "rt")}
    chains = [json.loads(x) for x in gzip.open(ROOT / "data" / "long_rings" / "verdicts_half_turn.jsonl.gz", "rt")]
    cut = {r["route"] for r in chains if r["value"] >= 15}
    assert len(cut) == 1617 and cut <= squares


@pytest.mark.skipif(not (DATA / "verdicts_three_and_more_copies.jsonl.gz").exists(), reason="data file not there")
def test_stored_higher_powers():
    rows = [json.loads(x) for x in gzip.open(DATA / "verdicts_three_and_more_copies.jsonl.gz", "rt")]
    table = json.load(open(DATA / "counts_three_and_more_copies.json"))
    assert len(rows) == 234 and all(r["result"] == "dead" for r in rows)
    assert sorted({r["copies"] for r in rows}) == [3, 5] and sum(r["value"] == 20 for r in rows) == 84
    assert sorted({t["copies"] for t in table}) == list(range(3, 26))
    assert all(t["rows"] == [6, 5, 4, 3, 2] for t in table)
    assert all(t["listed"] == 0 for t in table if t["copies"] >= 6)
    found, hist, nodes = grow(5, 15, 15, ["321", "4321"], [6, 4, 3], join_codes("all4"))
    mine = {r["route"] for r in rows if r["copies"] == 5}
    assert {text for _, _, text, _, _, _ in found} <= mine and len(found) == 112


@pytest.mark.skipif(not (DATA / "verdicts_squares_rows_of_5.jsonl.gz").exists(), reason="data file not there")
def test_stored_squares_with_rows_of_5():
    rows = [json.loads(x) for x in gzip.open(DATA / "verdicts_squares_rows_of_5.jsonl.gz", "rt")]
    counts = json.load(open(DATA / "counts_squares_rows_of_5.json"))
    assert sum(b for _, _, a, b in counts["counts"]) == len(rows) == 4405 and counts["rows"] == [6, 5, 4, 3]
    assert all(r["result"] == "dead" for r in rows) and sum("5" in r["unit"] for r in rows) == 994
    pure = {json.loads(x)["route"]: json.loads(x)["rows"] for x in gzip.open(DATA / "verdicts_squares.jsonl.gz", "rt")}
    assert {t for t, n in pure.items() if n <= 68} == {r["route"] for r in rows if "5" not in r["unit"]}


@pytest.mark.skipif(not (DATA / "verdicts_squares_three_letter_joins.jsonl.gz").exists(), reason="data file not there")
def test_stored_squares_with_three_letter_joins():
    rows = [json.loads(x) for x in gzip.open(DATA / "verdicts_squares_three_letter_joins.jsonl.gz", "rt")]
    counts = json.load(open(DATA / "counts_squares_three_letter_joins.json"))
    assert sum(b for _, _, a, b in counts["counts"]) == len(rows) == 3739 and len(counts["joins"]) == 6
    assert all(r["result"] == "dead" for r in rows)
    pure = {json.loads(x)["route"]: json.loads(x)["rows"] for x in gzip.open(DATA / "verdicts_squares.jsonl.gz", "rt")}
    plain = {r["route"] for r in rows if not any(j in r["unit"] for j in ("[312]", "[231]", "[132]", "[213]"))}
    assert {t for t, n in pure.items() if n <= 56} == plain and len(plain) == 1041


def test_distinct_value_20_passes():
    names = ("squares", "squares_rows_of_5", "squares_three_letter_joins", "three_and_more_copies")
    passes = []
    for name in names:
        path = DATA / f"verdicts_{name}.jsonl.gz"
        if not path.exists():
            pytest.skip(f"missing {path.name}")
        with gzip.open(path, "rt") as lines:
            passes.append({r["route"] for r in map(json.loads, lines) if r["value"] == 20})
    squares, with_fives, other_joins, higher = passes
    extra = with_fives - squares
    assert len(extra) == 2 and all("5" in text and len(lay(text, 7, 0).rows) == 60 for text in extra)
    assert not other_joins
    assert len(squares | with_fives | higher) == 330
