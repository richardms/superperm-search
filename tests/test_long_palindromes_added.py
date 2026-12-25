"""The two later runs of docs/long_palindromes.md, section 7 (issue 102)."""
import collections
import gzip
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "long_palindromes"


def lines(name):
    with gzip.open(DATA / name, "rt") as fh:
        return [json.loads(x) for x in fh]


def test_palindromes_with_other_four_letter_joins():
    rows = lines("verdicts_four_letter_joins_parts_0_to_9.jsonl.gz")
    assert len(rows) == 6195 == len({r["route"] for r in rows})
    assert all(set(re.findall(r"\[(\d+)\]", r["route"])) - {"4321"} for r in rows)       # none is in the pure list
    assert collections.Counter((r["result"], r["tool"]) for r in rows) == {
        ("dead", "settle"): 6143, ("dead", "sat"): 50, ("open", "sat"): 2}
    second = [r for r in rows if r["tool"] == "sat"]                                      # open after settle
    assert all(r["mirror_symmetric_finish"] == "none" for r in second)
    assert (min(r["rows"] for r in second), sum(r["rows"] == 66 for r in second)) == (32, 3)
    assert sorted(r["rows"] for r in second if r["result"] == "open") == [32, 38]
    assert collections.Counter(r["value"] for r in rows) == {15: 6194, 20: 1}


def test_value_10_with_one_symbol_barred():
    rows = lines("verdicts_value10_one_symbol_barred.jsonl.gz")
    assert len(rows) == 6992 and collections.Counter(r["result"] for r in rows) == {"dead": 6955, "open": 37}
    by = collections.defaultdict(list)
    for r in rows:
        by[r["route"]].append(r["result"])
    dead = {k for k, v in by.items() if set(v) == {"dead"}}
    assert (len(by), len(dead)) == (1399, 1372)
    size = {k: len(k.replace("[4321]", "")) for k in by}
    assert sum(size[k] >= 34 for k in by) == 1323 and sum(size[k] >= 34 for k in dead) == 1303
    assert max(size[k] for k in by if k not in dead) == 36
    # the palindromes are among those that section 3.3 leaves open
    ten = {r["route"]: r for r in lines("verdicts_pure_value10.jsonl.gz")}
    assert all(ten[k]["result"] == "open" for k in by)
