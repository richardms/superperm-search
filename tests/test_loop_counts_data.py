"""The stored runs of issue 138 (data/loop_counts, docs/loop_counts.md): at most k loops of one symbol on the main
paths that our finishers leave open, and the pigeonhole on single main paths; counts found again, a few cases solved
again."""
from __future__ import annotations

import collections
import gzip
import json
import statistics
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))

import sat_few  # noqa: E402
from superperm.routes import lay  # noqa: E402

DATA = ROOT / "data" / "loop_counts"
COUNTS = json.loads((DATA / "counts.json").read_text())
A = "109: open for any finish after 60 s, 36 and 37 rows"
B = "109: open for any finish, 27 to 35 rows"
C = "109: open for any finish after 300 s, 38 to 40 rows"
P = "132: short main paths without a verdict"


def cases() -> list[dict]:
    with gzip.open(DATA / "at_most_k_loops.jsonl.gz", "rt") as fh:
        return [json.loads(x) for x in fh]


def by_set() -> dict:
    out = collections.defaultdict(lambda: collections.defaultdict(dict))
    for d in cases():
        assert str(d["z"]) not in out[(d["set"], d["k"])][d["route"]]
        out[(d["set"], d["k"])][d["route"]][str(d["z"])] = d["result"]
    return out


def test_counts_found_again():
    sets, secs = by_set(), collections.defaultdict(list)
    for d in cases():
        secs[(d["set"], d["k"])].append(d["seconds"])
    assert len(sets) == len(COUNTS) == 5
    for c in COUNTS:
        paths = sets[(c["set"], c["k"])]
        complete = {r: zs for r, zs in paths.items() if len(zs) == 7}
        assert c["main_paths"] == c["run"] == len(complete) == len(paths)
        assert c["dead_for_every_symbol"] == sum(set(zs.values()) == {"dead"} for zs in complete.values())
        assert c["cases"] == sum(len(zs) for zs in paths.values())
        assert c["results"] == dict(collections.Counter(v for zs in paths.values() for v in zs.values()))
        assert c["median_seconds"] == statistics.median(secs[(c["set"], c["k"])])
        assert sum(r["main paths"] for r in c["by_rows"].values()) == c["main_paths"]


@pytest.mark.parametrize("label,k,paths,dead,cases_dead,n_cases", [
    (A, 1, 183, 182, 1280, 1281), (A, 2, 183, 157, 1248, 1281), (B, 1, 1664, 1601, 11552, 11648),
    (C, 1, 19, 16, 129, 133), (P, 1, 498, 484, 3460, 3486)])
def test_the_table_of_section_5(label, k, paths, dead, cases_dead, n_cases):
    c = next(c for c in COUNTS if c["set"] == label and c["k"] == k)
    assert (c["main_paths"], c["dead_for_every_symbol"], c["results"]["dead"], c["cases"]) == (
        paths, dead, cases_dead, n_cases)
    assert "works" not in c["results"]


def test_the_sets_are_main_paths_of_value_15_and_none_works():
    rows = {}
    for d in cases():
        assert d["result"] in ("dead", "open")
        rows.setdefault(d["route"], d["rows"])
    sets = collections.defaultdict(set)
    for d in cases():
        sets[d["set"]].add(d["route"])
    assert [len(sets[x]) for x in (A, B, C, P)] == [183, 1664, 19, 498]
    assert len(sets[P] & (sets[A] | sets[B] | sets[C])) == 79      # near palindromes of the record make
    assert len(rows) == 183 + 1664 + 19 + 498 - 79
    for i, (route, m) in enumerate(sorted(rows.items())):
        if i % 20 == 0:
            k = lay(route, 7, 0)
            assert int(k.score) == 15 and len(k.rows) == m


def test_main_paths_in_two_sets_get_the_same_verdict():
    sets = by_set()
    p = sets[(P, 1)]
    for label in (A, B, C):
        for route, zs in sets[(label, 1)].items():
            if route in p:
                assert (set(zs.values()) == {"dead"}) == (set(p[route].values()) == {"dead"})


def test_the_132_set_is_what_issue_132_left_open():
    with gzip.open(ROOT / "data" / "near_palindromes" / "value15_left_open_by_settle.jsonl.gz", "rt") as fh:
        left = {d["route"] for d in map(json.loads, fh) if d["result"] not in ("dead", "works")}
    assert set(by_set()[(P, 1)]) == left


def test_the_one_open_case_at_one_loop_among_the_183():
    open_cases = [(r, z) for r, zs in by_set()[(A, 1)].items() for z, v in zs.items() if v == "open"]
    assert open_cases == [("66646646666[4321]6666466644666466466646666", "6")]


def test_a_few_dead_cases_solved_again():
    pytest.importorskip("numba")
    picked = {}
    for d in cases():
        key = (d["set"], d["k"])
        if d["result"] == "dead" and d["seconds"] <= 0.2 and key not in picked:
            picked[key] = d
    assert len(picked) == 5
    for d in picked.values():
        assert sat_few.few(d["route"], d["z"] - 1, d["k"], 30)["result"] == "dead"


def test_the_single_main_paths_of_section_4():
    S = [json.loads(x) for x in open(DATA / "single_paths.jsonl")]
    hard = "3666636664666466466646646664664666466"
    res = collections.defaultdict(collections.Counter)
    for d in S:
        if d["route"] == hard:
            res[d["constraint"]][d["result"]] += 1
    assert res["at most 1"] == {"dead": 7}
    assert res["at most 2"] == {"dead": 6, "open": 1}
    assert res["at most 4"] == {"dead": 4, "open": 3}
    assert res["at most 14 (the cap)"] == {"open": 7}
    assert res["at most 14 and at least 15 of every symbol before z (Codex's split)"] == {"open": 7}
    assert res["at most 15"] == {"open": 7} and res["at least 15"] == {"open": 7}
    assert (720 - len(lay(hard, 7, 0).cycles)) // 5 == 104
    caps = {"666366466646663664666366466466646666": "at most 15", "6666436466646646664666366466466646666": "at most 14"}
    for route, cap in caps.items():
        mine = [d for d in S if d["route"] == route and d["constraint"] == cap]
        assert len(mine) == 7 and all(d["result"] == "dead" for d in mine)
        assert (720 - len(lay(route, 7, 0).cycles)) // 5 // 7 == int(cap.split()[-1])
    egan = [d for d in S if d["route"] == "666646664466646666"]
    assert [(d["z"], d["k"], d["result"]) for d in egan] == [(5, 2, "open")]
