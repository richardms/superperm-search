"""The stored results of issue 146 (data/rows_of_two, docs/rows_of_two.md): every main path of value 20 with rows of 2
(to 54 rows) and with every four-letter join (to 50 rows) that is new to the earlier lists, with its verdict."""
from __future__ import annotations

import collections
import gzip
import json
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "every_path"))
sys.path.insert(0, str(ROOT / "experiments" / "powers"))

import allpaths  # noqa: E402
from powers import join_codes  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402
from wider_new import rows2_make, wider_make  # noqa: E402

DATA = ROOT / "data" / "rows_of_two"
ROWS = [6, 5, 4, 3, 2]
LISTS = {"rows2": ("all3,4321", "counts_value20_rows_of_two_to_54_rows.json",
                   "verdicts_value20_rows_of_two_42_to_54_rows.jsonl.gz"),
         "all4": ("all4", "counts_value20_every_join_to_50_rows.json",
                  "verdicts_value20_every_join_45_to_50_rows.jsonl.gz")}


def read(tag):
    with gzip.open(DATA / LISTS[tag][2], "rt") as fh:
        return [json.loads(x) for x in fh]


def counts(tag):
    return json.loads((DATA / LISTS[tag][1]).read_text())


def allpaths_rows(text):
    return sum(ch.isdigit() for ch in re.sub(r"\[\d+\]", "", text))


def passing(c, value=20):
    return collections.Counter({m: b for m, v, a, b in c["counts"] if v == value})


@pytest.mark.parametrize("tag,mmax", [("rows2", 45), ("all4", 44)])
def test_the_stored_counts_begin_like_a_fresh_list(tag, mmax):
    _, fresh, _ = allpaths.grow(mmax, 20, join_codes(LISTS[tag][0]), ROWS, count_only=True)
    stored = {(m, v): [a, b] for m, v, a, b in counts(tag)["counts"]}
    assert {k: v for k, v in fresh.items() if v[0]} == {k: v for k, v in stored.items() if k[0] <= mmax}


@pytest.mark.parametrize("tag", ["rows2", "all4"])
def test_every_new_main_path_is_dead(tag):
    c, L = counts(tag), read(tag)
    assert len(L) == c["new"] == {"rows2": 133_338, "all4": 655}[tag]
    assert c["passing"] == sum(b for *_, b in c["counts"]) == 2 * c["different"] - c["palindromes"]
    assert {d["result"] for d in L} == {"dead"} and {d["value"] for d in L} == {20}
    assert dict(collections.Counter(d["tool"] for d in L)) == c["verdicts"]
    assert {str(k): v for k, v in sorted(collections.Counter(d["rows"] for d in L).items())} == c["new_by_rows"]
    assert len({d["route"] for d in L}) == len(L) and sum(d["palindrome"] for d in L) == c["new_palindromes"]
    old = wider_make if tag == "rows2" else rows2_make
    for d in L[:: max(1, len(L) // 150)] + [d for d in L if d["palindrome"]]:
        text = d["route"]
        assert not old(text) and text <= mirror(text) and (text == mirror(text)) == d["palindrome"]
        assert int(lay(text, 7, 0).score) == d["value"] and d["rows"] == allpaths_rows(text)
        if tag == "rows2":
            assert "2" in re.sub(r"\[\d+\]", "", text)
        else:
            assert set(re.findall(r"\[(\d{4})\]", text)) - {"4321"}
    quick = [d for d in L if d["tool"] == "settle" and d["steps"] <= 3][:: max(1, len(L) // 20)]
    assert quick and all(settle(d["route"], 7, 0, 1000)[0] == "dead" for d in quick)


def test_the_part_without_rows_of_2_is_issue_135s_list():
    c, L = counts("rows2"), read("rows2")
    w = json.loads((ROOT / "data" / "wider_make" / "counts_value20_to_54_rows.json").read_text())
    assert c["wider_make"] == w["different"] == 356_001 and c["different"] == c["wider_make"] + c["new"]
    new = collections.Counter(d["rows"] for d in L)
    pal = collections.Counter(d["rows"] for d in L if d["palindrome"])
    ours, theirs = passing(c), passing(w)
    assert all(ours[m] - theirs[m] == 2 * new[m] - pal[m] for m in range(40, 55))
    assert [x for x in c["counts"] if x[1] != 20] == [x for x in w["counts"] if x[1] != 20] == [[54, 25, 12, 0]]


def test_the_list_with_every_join_holds_the_list_with_rows_of_2():
    c2, c4 = counts("rows2"), counts("all4")
    to50 = sum(b for m, b in passing(c2).items() if m <= 50)
    assert c4["different"] == c4["rows_of_two_make"] + c4["new"] and c4["new_palindromes"] == 0
    assert 2 * c4["rows_of_two_make"] - to50 == c4["palindromes"] == 13
    assert all(passing(c4)[m] >= passing(c2)[m] for m in range(40, 51))
    joins = collections.Counter(j for d in read("all4") for j in set(re.findall(r"\[(\d{4})\]", d["route"])) - {"4321"})
    assert joins == {"4312": 380, "4231": 176, "2431": 28, "3241": 28, "4132": 21, "3214": 11, "4213": 8, "1432": 3}


def test_rows_of_2_raise_the_largest_value_once():
    c2 = counts("rows2")
    w = json.loads((ROOT / "data" / "wider_make" / "counts_value20_to_54_rows.json").read_text())
    assert [(m, a, b) for m, (a, b) in enumerate(zip(c2["gain"], w["gain"])) if a != b] == [(50, 24, 23)]
    assert counts("all4")["gain"] == c2["gain"][:51]
    found, hist, _ = allpaths.grow(50, 24, join_codes("all3,4321"), ROWS, any_value=True, keep_all=True, room=100)
    texts = sorted(t for t, *_ in found)
    assert hist == {(50, 24): [2, 0]} and texts[0] == mirror(texts[1]) and "2" in texts[0]
