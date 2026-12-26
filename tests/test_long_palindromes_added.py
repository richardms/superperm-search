"""Later runs of docs/long_palindromes.md, sections 7 to 9 (issue 102)."""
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


def test_centres_with_other_four_letter_joins():
    from superperm.routes import parse

    rows = lines("verdicts_four_letter_joins_parts_0_to_9.jsonl.gz")
    rows += lines("verdicts_four_letter_joins_parts_10_to_15.jsonl.gz")
    centres = collections.Counter()
    for r in rows:
        path = parse(r["route"])
        half = len(path) // 2
        centres[path[half][0] if len(path) % 2 else path[half - 1][1]] += 1
    assert centres[2] == 454
    assert centres["4312"] == 2110


def test_central_twos_in_the_rows_of_five_run():
    from superperm.routes import parse

    paths = [parse(r["route"]) for r in lines("verdicts_rows_of_5.jsonl.gz")]
    assert sum(p[len(p) // 2][0] == 2 for p in paths if len(p) % 2) == 476


def test_value_10_with_one_symbol_barred():
    rows = lines("verdicts_value10_one_symbol_barred.jsonl.gz")
    assert len(rows) == 6992 and collections.Counter(r["result"] for r in rows) == {"dead": 6955, "open": 37}
    from superperm import perm_to_str
    from superperm.kernel import make_kernel

    by = collections.defaultdict(dict)
    for r in rows:
        symbol, = r["never_hop"]
        cases = by[r["route"]]
        assert symbol not in cases
        cases[symbol] = r["result"]

    missing = {}
    for route, cases in by.items():
        # The initial permutation is 1234567. The mirror renaming maps
        # its reverse to the final permutation, so retain one per orbit.
        kernel = make_kernel(route.replace("[4321]", "-"))
        relabel = perm_to_str(kernel.end, 7)[::-1]
        expected = {i for i, image in enumerate(relabel, 1) if i <= int(image)}
        assert len(expected) == 5 and cases.keys() <= expected
        if cases.keys() != expected:
            missing[route] = expected - cases.keys()
    assert missing == {"66664466366466644666466366446666": {4, 5, 7}}
    dead = {k for k, v in by.items() if k not in missing and set(v.values()) == {"dead"}}
    assert (len(by), len(dead)) == (1399, 1371)
    size = {k: len(k.replace("[4321]", "")) for k in by}
    assert sum(size[k] >= 34 for k in by) == 1323 and sum(size[k] >= 34 for k in dead) == 1303
    assert max(size[k] for k in by if k not in dead) == 36
    # the palindromes are among those that section 3.3 leaves open
    ten = {r["route"]: r for r in lines("verdicts_pure_value10.jsonl.gz")}
    assert all(ten[k]["result"] == "open" for k in by)
