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
from through import every_start, groups_of, join_codes, search, window_need  # noqa: E402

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


def test_window_need_of_the_known_main_paths():
    paths = [x["route"] for x in known()]
    assert window_need(RECORD_MAKE, 0) == 0
    assert max(window_need(r, 8) for r in paths) == 37 and max(window_need(r, 7) for r in paths) > 42
    x = next(r for r in known() if window_need(r["route"], 8) == 37)
    wide = join_codes("321,312,231,132,213,4321")
    for tail, held in ((37, True), (36, False)):
        res = search(x["finishes"][0], wide, [6, 5, 4, 3], 15, 2e9, ends=8, tail=tail)
        assert (x["route"] in [f["route"] for f in res["found"]]) == held


def test_window_search_keeps_the_rule_it_is_given():
    x = next(r for r in known() if r["route"] == RECORD_MAKE)
    # with the window shut the wider make is the record's make: the same search, step for step
    a = search(x["finishes"][0], join_codes("321,4321"), [6, 4, 3], 15, 2e8)
    b = search(x["finishes"][0], join_codes("321,312,231,132,213,4321"), [6, 5, 4, 3], 15, 2e8, ends=0, tail=0)
    assert a["steps"] == b["steps"] and [f["route"] for f in a["found"]] == [f["route"] for f in b["found"]]


def test_the_near_miss_has_exactly_four_forests_that_leave_five_and_none_that_leaves_fewer():
    pytest.importorskip("pysat")
    from near_forest import near_forests
    forests, _, status = near_forests(K_STAR, 5, 50)
    assert status == "complete"                             # the solver proved that there is no fifth
    assert len(forests) == 4 and all(len(f["left"]) == 5 for f in forests)
    for f in forests:
        comp, ng = groups_of(f["loops"])
        assert int((comp < 0).sum()) + ng == 425            # its 420 1-cycles and the 5 left
    assert near_forests(K_STAR, 4, 5)[::2] == ([], "complete")


def test_a_forest_list_cut_short_does_not_say_complete():
    pytest.importorskip("pysat")
    from near_forest import near_forests
    forests, _, status = near_forests(K_STAR, 5, 2)
    assert len(forests) == 2 and status == "count"
    assert near_forests(K_STAR, 5, 50, seconds=0)[::2] == ([], "time")


def test_other_first_permutations_through_the_record_make_finish():
    # all 5,040 were run once (data/loop_first/every_start_record_make.json): only permutation 0 has a main path
    x = next(r for r in known() if r["route"] == RECORD_MAKE)
    total, hits = every_start(x["finishes"][0], join_codes("321,4321"), [6, 4, 3], 15, 2e8, starts=[0, 1, 7, 5039])
    assert [(p, [f["route"] for f in r["found"]]) for p, r in hits] == [(0, [RECORD_MAKE])]


def test_near_forest_enumeration_does_not_block_strict_supersets(monkeypatch):
    """At-most K can permit different forest sizes; compare with every disjoint packing."""
    pytest.importorskip("pysat")
    from itertools import combinations
    import numpy as np
    import near_forest

    # Seven loops, each with its own main-path root and five off-path members.
    # Any two loops intersect in at most one off-path member.
    sets = [
        (9, 13, 21, 26, 30), (0, 9, 20, 24, 32), (3, 4, 14, 29, 30),
        (0, 8, 15, 17, 19), (1, 10, 12, 21, 29), (1, 5, 11, 14, 32),
        (6, 12, 16, 25, 33),
    ]
    n, k = 35, 30
    hm = np.array([(n + i, *s) for i, s in enumerate(sets)])
    on = np.array([False] * n + [True] * len(sets))
    monkeypatch.setattr(near_forest, "problem", lambda _: (np.arange(len(sets)), hm, on))
    expected = set()
    for size in range(len(sets) + 1):
        for ids in combinations(range(len(sets)), size):
            covered = [c for i in ids for c in sets[i]]
            if len(covered) == len(set(covered)) and n - len(covered) <= k:
                expected.add(ids)
    assert len(expected) == 26
    forests, _, status = near_forest.near_forests("synthetic", k, 500)
    assert status == "complete"
    assert {tuple(f["loops"]) for f in forests} == expected
    assert len(forests) == len(expected)


def test_an_empty_forest_list_is_written_with_its_status(tmp_path):
    """No near miss has a forest that leaves four or fewer: the list is empty and proved so, unless cut short."""
    pytest.importorskip("pysat")
    import subprocess

    route = (ROOT / "data" / "loop_first" / "near_misses.txt").read_text().split()[0]
    for seconds, expected in (("120", "complete"), ("0", "time")):
        output = tmp_path / f"{expected}.jsonl"
        subprocess.run([sys.executable, str(ROOT / "experiments" / "loop_first" / "near_forest.py"),
                        route, "4", "5", str(output), seconds],
                       check=True, capture_output=True, text=True)
        lines = [json.loads(x) for x in output.read_text().splitlines()]
        assert len(lines) == 1
        assert lines[0]["route"] == route and lines[0]["listing"] == expected
        assert lines[0]["forests"] == 0 and lines[0]["left_at_most"] == 4
        assert "forest" not in lines[0]


DATA = ROOT / "data" / "loop_first"


def data(name):
    return [json.loads(x) for x in (DATA / name).open()]


def test_stored_searches_through_the_known_finishes():
    from superperm.routes import mirror
    rows = data("known_finishes.jsonl")
    paths = {x["route"] for x in known()}
    assert len(rows) == 96 and sum(len(x["main_paths"]) for x in rows) == 364
    for x in rows:
        assert x["record_make"]["found"] == ([RECORD_MAKE] if RECORD_MAKE in x["main_paths"] else [])
        w = x["window_8_42"]
        assert set(x["main_paths"]) <= set(w["found"])
        assert all(r in paths or mirror(r) in paths for r in w["found"])
        assert x["value_20"]["found"] == []
        assert not (x["record_make"]["capped"] or w["capped"] or x["value_20"]["capped"])


def test_stored_searches_through_other_loops():
    egan = data("egan_5906.jsonl")
    assert len(egan) == 83 and all(x["value_10"]["found"] == [x["main_path"]] for x in egan)
    near = data("near_miss_forests.jsonl")
    assert len(near) == 32 and all(len(x["left"]) == 5 for x in near)
    assert all(x["window_12_66_value_20"]["found"] == [] == x["record_make_15"]["found"] for x in near)
    known_sets = {tuple(x["loops"]) for x in data("known_finishes.jsonl")}
    for x in data("corpus_5906.jsonl"):
        assert x["window_8_42_value_15"]["found"] == [] or tuple(x["loops"]) in known_sets
    start = json.loads((DATA / "every_start_record_make.json").read_text())
    assert start["starts"] == 5040 and start["found"] == [dict(start=0, routes=[RECORD_MAKE])] and start["capped"] == []


def test_stored_near_miss_lists_are_complete_and_match_the_stored_forests():
    lists = data("near_miss_lists.jsonl")
    assert [x["route"] for x in lists] == (DATA / "near_misses.txt").read_text().split()
    assert all(x["status"] == "complete" and x["left_at_most"] == 5 and len(x["forests"]) == 4 for x in lists)
    assert all(len(f["left"]) == 5 for x in lists for f in x["forests"])        # so none leaves 4 or fewer
    # each listed forest gives one of the stored searches (the same 1-cycles outside its loops, the same groups)
    stored = {groups_of(x["loops"])[0].tobytes(): set(x["near_misses"]) for x in data("near_miss_forests.jsonl")}
    seen = set()
    for x in lists:
        for f in x["forests"]:
            key = groups_of(f["loops"])[0].tobytes()
            assert x["route"] in stored[key]
            seen.add(key)
    assert seen == set(stored)


def test_stored_value_10_searches_through_the_record_make_finish():
    side = json.loads((DATA / "side_tests.json").read_text())
    assert side["main_path"] == RECORD_MAKE
    for key in ("record_make_value_10", "window_8_42_value_10"):
        s = side[key]
        assert not s["capped"] and s["found"] == [dict(route=RECORD_MAKE, value=15, length=5905)]
