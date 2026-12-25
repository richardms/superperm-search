"""The complete list of palindromes with every four-letter join: docs/long_palindromes.md, section 8 (issue 102)."""
import collections
import gzip
import json
import re
from pathlib import Path

from superperm.routes import mirror

DATA = Path(__file__).resolve().parents[1] / "data" / "long_palindromes"
EARLY = "verdicts_four_letter_joins_parts_0_to_9.jsonl.gz"
LATE = "verdicts_four_letter_joins_parts_10_to_15.jsonl.gz"


def lines(name):
    with gzip.open(DATA / name, "rt") as fh:
        return [json.loads(x) for x in fh]


def test_the_last_six_parts():
    rows = lines(LATE)
    assert len(rows) == 1873 == len({r["route"] for r in rows})
    assert all(set(re.findall(r"\[(\d+)\]", r["route"])) - {"4321"} for r in rows)       # none is in the pure list
    assert all(mirror(r["route"]) == r["route"] for r in rows)                            # palindromes
    assert collections.Counter((r["result"], r["tool"]) for r in rows) == {
        ("dead", "settle"): 1867, ("dead", "sat"): 6}
    assert collections.Counter(r["value"] for r in rows) == {15: 1869, 20: 4}
    assert (min(r["rows"] for r in rows), max(r["rows"] for r in rows)) == (37, 67)
    second = [r for r in rows if r["tool"] == "sat"]                                      # open after settle
    assert all(r["mirror_symmetric_finish"] == "none" for r in second)
    assert sorted(r["rows"] for r in second) == [37, 39, 41, 41, 43, 45]
    assert sum("[4312]6666466466646646666[4312]" in r["route"] for r in second) == 5
    assert not {r["route"] for r in rows} & {r["route"] for r in lines(EARLY)}


def test_the_whole_list():
    c = json.loads((DATA / "counts_four_letter_joins.json").read_text())
    assert (c["parts"], [p["part"] for p in c["by_part"]]) == (16, list(range(16)))
    assert sum(p["steps"] for p in c["by_part"]) == c["steps"] == 26_234_485_660
    assert sum(p["palindromes"] for p in c["by_part"]) == c["palindromes"] == 882_681
    assert sum(p["pass_the_first_test"] for p in c["by_part"]) == c["pass_the_first_test"] == 29_496
    assert c["pass_by_value"] == {"15": 29454, "20": 40, "25": 2}
    new = lines(EARLY) + lines(LATE)
    assert len(new) == c["with_another_four_letter_join"] == 8068
    assert collections.Counter(r["result"] for r in new) == {"dead": 8066, "open": 2}
    # the rest is the list of section 3.1 to 67 rows
    pure = [r for r in lines("verdicts_pure.jsonl.gz") if r["rows"] <= 67]
    assert len(pure) == c["without_another_four_letter_join"] == 21428
    assert c["pass_the_first_test"] == len(pure) + len(new)
