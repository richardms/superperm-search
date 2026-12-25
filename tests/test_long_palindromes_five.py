"""Palindromes with rows of 5 anywhere: docs/long_palindromes.md, section 9 (issue 102)."""
import collections
import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "experiments" / "long_palindromes") not in sys.path:
    sys.path.insert(0, str(ROOT / "experiments" / "long_palindromes"))

import lister  # noqa: E402
from superperm.routes import lay, mirror, parse  # noqa: E402

DATA = ROOT / "data" / "long_palindromes"
COUNTS = json.loads((DATA / "counts_rows_of_5.json").read_text())


def lines(name):
    with gzip.open(DATA / name, "rt") as fh:
        return [json.loads(x) for x in fh]


def rows_of(text):
    return [r for r, _ in parse(text)]


def test_the_whole_list():
    c = COUNTS
    assert (c["parts"], [p["part"] for p in c["by_part"]]) == (32, list(range(32)))
    assert sum(p["steps"] for p in c["by_part"]) == c["steps"] == 23_316_791_633
    assert sum(p["palindromes"] for p in c["by_part"]) == c["palindromes"] == 4_112_199
    assert c["palindromes_by_value"] == {"15": 4104770, "20": 5443, "25": 1986}
    assert sum(p["pass_the_first_test"] for p in c["by_part"]) == c["pass_the_first_test"] == 36_468
    assert c["pass_by_value"] == {"15": 36423, "20": 41, "25": 4}
    # without a row of 5 it is the list of section 3.1, which has the same number of rows in a half
    pure = lines("verdicts_pure.jsonl.gz")
    assert len(pure) == c["without_a_row_of_5"] == 27_887
    assert c["pass_the_first_test"] == c["without_a_row_of_5"] + c["with_a_row_of_5"]
    assert collections.Counter(str(r["value"]) for r in pure) + collections.Counter(
        str(r["value"]) for r in lines("verdicts_rows_of_5.jsonl.gz")) == c["pass_by_value"]


def test_the_palindromes_with_rows_of_5():
    rows = lines("verdicts_rows_of_5.jsonl.gz")
    assert len(rows) == 8581 == len({r["route"] for r in rows}) == COUNTS["with_a_row_of_5"]
    assert all(mirror(r["route"]) == r["route"] and 5 in rows_of(r["route"]) for r in rows)
    assert not {r["route"] for r in rows} & {r["route"] for r in lines("verdicts_pure.jsonl.gz")}
    assert collections.Counter(r["value"] for r in rows) == {15: 8578, 20: 3}
    assert (min(r["rows"] for r in rows), max(r["rows"] for r in rows)) == (31, 75)
    assert collections.Counter(rows_of(r["route"]).count(5) for r in rows) == {2: 8093, 4: 481, 6: 7}
    for r in rows[::211]:
        k = lay(r["route"], 7, 0)
        assert (len(k.rows), int(k.score)) == (r["rows"], r["value"])
        q = rows_of(r["route"])
        middle = q.pop(len(q) // 2) if len(q) % 2 else 6           # a middle row may hold two 1-cycles
        assert set(q) <= {6, 5, 4, 3} and middle in (6, 5, 4, 3, 2)
    # every one of them is dead
    verdicts = collections.Counter((r["result"], r["tool"]) for r in rows)
    assert verdicts == {("dead", "settle"): 8562, ("dead", "sat"): 19}
    assert COUNTS["verdicts"] == {"dead by sat": 19, "dead by settle": 8562}
    assert max(r["steps"] for r in rows if r["tool"] == "settle") == 91_935


def test_where_the_rows_of_5_are():
    rows = lines("verdicts_rows_of_5.jsonl.gz")
    where = collections.Counter()
    for r in rows:
        q = rows_of(r["route"])
        kind = ("ends and inside" if 5 in q[1:-1] else "ends only") if q[0] == 5 else "inside only"
        assert kind == r["rows_of_5"] and (q[0] == 5) == (q[-1] == 5)
        where[kind] += 1
    assert where == {"ends only": 5434, "ends and inside": 395, "inside only": 2752}
    assert where == COUNTS["where_the_rows_of_5_are"]
    assert all(r["rows_of_5"] == "ends only" for r in rows if r["value"] == 20)
    # a row of 5 before and after a palindrome of section 3.1 that passes the first test
    pure = {r["route"]: r["result"] for r in lines("verdicts_pure.jsonl.gz")}
    ends = [r for r in rows if r["rows_of_5"] == "ends only"]
    assert all(r["route"][0] == r["route"][-1] == "5" for r in ends)
    assert collections.Counter(pure[r["route"][1:-1]] for r in ends) == {"dead": 5431, "open": 2, "works": 1}
    # what the search left open
    second = [r for r in rows if r["tool"] == "sat"]
    assert all(r["rows_of_5"] == "ends only" and r["mirror_symmetric_finish"] == "none" for r in second)
    assert sorted(r["rows"] for r in second) == [31, 33, 37, 37, 37, 37, 39, 39, 40, 40, 41, 41, 41, 43, 46, 47,
                                                 49, 49, 53]
    assert collections.Counter(pure[r["route"][1:-1]] for r in second) == {"dead": 17, "open": 2}
    assert "5666466646646664666466466646665" in {r["route"] for r in second}


def test_the_short_end_of_the_list_again():
    found, hist, nodes = lister.grow(20, 15, ["321", "4321"], [6, 5, 4, 3])      # up to 41 rows
    assert nodes == 217_188
    assert (sum(a for a, b in hist.values()), sum(b for a, b in hist.values())) == (401, 252) and len(found) == 252
    five = sorted(text for text, value, nrows, good in found if good and 5 in rows_of(text))
    stored = sorted(r["route"] for r in lines("verdicts_rows_of_5.jsonl.gz") if r["rows"] <= 41)
    assert five == stored and len(five) == 37
    pure = {r["route"] for r in lines("verdicts_pure.jsonl.gz")}
    assert {text for text, value, nrows, good in found if good} - set(five) <= pure
