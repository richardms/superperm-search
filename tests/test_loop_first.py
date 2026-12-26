"""Loop-first search (issue 51): fix the loops, then list the main paths through exactly what they leave."""
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "loop_first"))

from superperm.routes import parse  # noqa: E402
from through import groups_of, join_codes, search  # noqa: E402

KNOWN = ROOT / "data" / "cross_finish" / "every_finish_5905.jsonl"
# the one known main path of the record's make (rows 6, 4, 3; joins 321 and 4321)
RECORD_MAKE = "4666446666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666446664"
# the score-20 near miss of 12 December: the record's kernel with 666 in front and 66 at the back
K_STAR = "6664666446666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]666644666466"


def known():
    return [json.loads(x) for x in KNOWN.open()]


def test_target_is_the_number_of_1_cycles_on_the_main_path_for_every_known_finish():
    pairs = 0
    for x in known():
        m = sum(d for d, _ in parse(x["route"]))
        for f in x["finishes"]:
            comp, ng = groups_of(f)
            assert int((comp < 0).sum()) + ng == m
            pairs += 1
    assert pairs == 364


def test_the_364_known_pairs_use_96_different_finishes():
    assert len({tuple(sorted(f)) for x in known() for f in x["finishes"]}) == 96


def test_record_make_through_a_known_finish_gives_back_only_its_own_main_path():
    x = next(r for r in known() if r["route"] == RECORD_MAKE)
    res = search(x["finishes"][0], join_codes("321,4321"), [6, 4, 3], 15, 2e8)
    assert not res["capped"] and not res["overflow"]
    assert res["target"] == 390 and res["groups"] == 10
    assert [(f["route"], f["length"], f["ok"]) for f in res["found"]] == [(RECORD_MAKE, 5905, True)]


def test_the_window_near_the_ends_holds_every_known_main_path():
    # rows of 5 and joins other than 321 and 4321 lie in the first 8 rows or the last 42 1-cycles
    for x in known():
        p = parse(x["route"])
        rows = [d for d, _ in p]
        before = [None] + [j for _, j in p[:-1]]
        for i, d in enumerate(rows):
            if d == 5 or (i > 0 and before[i] not in ("321", "4321")):
                assert i < 8 or sum(rows[i:]) <= 42


def test_window_search_keeps_the_rule_it_is_given():
    x = next(r for r in known() if r["route"] == RECORD_MAKE)
    # with the window shut the wider make is the record's make: the same search, step for step
    a = search(x["finishes"][0], join_codes("321,4321"), [6, 4, 3], 15, 2e8)
    b = search(x["finishes"][0], join_codes("321,312,231,132,213,4321"), [6, 5, 4, 3], 15, 2e8, ends=0, tail=0)
    assert a["steps"] == b["steps"] and [f["route"] for f in a["found"]] == [f["route"] for f in b["found"]]


def test_the_near_miss_has_exactly_four_forests_that_leave_five_and_none_that_leaves_fewer():
    pytest.importorskip("pysat")
    from near_forest import near_forests
    forests, _ = near_forests(K_STAR, 5, 50)
    assert len(forests) == 4 and all(len(f["left"]) == 5 for f in forests)
    for f in forests:
        comp, ng = groups_of(f["loops"])
        assert int((comp < 0).sum()) + ng == 425            # its 420 1-cycles and the 5 left
    assert near_forests(K_STAR, 4, 5)[0] == []
