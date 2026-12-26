"""The stored results of issue 135 (data/wider_make, docs/wider_make.md): every main path of the wider make (rows of
6, 5, 4 and 3, every join of three letters and [4321]) that is new to the record's make, with its verdict."""
from __future__ import annotations

import collections
import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "every_path"))
sys.path.insert(0, str(ROOT / "experiments" / "powers"))
sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))

import allpaths  # noqa: E402
import same_problem  # noqa: E402
import sat_bars  # noqa: E402
from powers import join_codes  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402
from wider_new import record_make  # noqa: E402

DATA = ROOT / "data" / "wider_make"
WIDER = (join_codes("all3,4321"), [6, 5, 4, 3])


def read(name):
    with gzip.open(DATA / name, "rt") as fh:
        return [json.loads(x) for x in fh]


def counts(name):
    return json.loads((DATA / name).read_text())


@pytest.mark.parametrize("mmax,vmin,name", [(46, 20, "counts_value20_to_54_rows.json"),
                                            (34, 15, "counts_value15_to_38_rows.json")])
def test_the_stored_counts_begin_like_a_fresh_list(mmax, vmin, name):
    _, fresh, _ = allpaths.grow(mmax, vmin, *WIDER, count_only=True)
    stored = {(m, v): [a, b] for m, v, a, b in counts(name)["counts"]}
    assert {k: v for k, v in fresh.items() if v[0]} == {k: v for k, v in stored.items() if k[0] <= mmax}


def test_every_new_main_path_of_5904_is_dead():
    c, L = counts("counts_value20_to_54_rows.json"), read("verdicts_value20_41_to_54_rows.jsonl.gz")
    assert len(L) == c["new"] == 322_100 and c["different"] == c["new"] + c["record_make"]
    assert c["passing"] == sum(b for *_, b in c["counts"]) and c["different"] * 2 >= c["passing"]   # palindromes once
    assert {d["result"] for d in L} == {"dead"}
    assert dict(collections.Counter(d["tool"] for d in L)) == c["verdicts"]
    assert len({d["route"] for d in L}) == len(L)
    for d in L[::1000]:
        assert not record_make(d["route"]) and d["route"] <= mirror(d["route"])
        assert int(lay(d["route"], 7, 0).score) == d["value"] >= 20 and 41 <= d["rows"] <= 54
    quick = [d for d in L if d["tool"] == "settle" and d["steps"] <= 3][::5000]
    assert quick and all(settle(d["route"], 7, 0, 1000)[0] == "dead" for d in quick)


def test_the_main_paths_of_5905_and_their_verdicts():
    c, L = counts("counts_value15_to_38_rows.json"), read("verdicts_value15_30_to_38_rows.jsonl.gz")
    assert len(L) == c["new"] == 126_503 and c["different"] == c["new"] + c["record_make"]
    table = collections.defaultdict(collections.Counter)
    for d in L:
        table[str(d["rows"])]["new"] += 1
        table[str(d["rows"])]["settle_" + d["settle"]] += 1
        if d["settle"] == "open":
            table[str(d["rows"])]["barred_all_dead" if d["barred"] == "all dead" else "barred_other"] += 1
            table[str(d["rows"])]["any_finish_dead_132"] += "any_finish" in d
        else:
            assert "barred" not in d and "any_finish" not in d
    for t in table.values():
        if not t["any_finish_dead_132"]:
            del t["any_finish_dead_132"]
    assert {m: dict(t) for m, t in table.items()} == c["table"]
    assert sum(t["settle_dead"] for t in table.values()) == 33_910
    assert sum(t["settle_open"] for t in table.values()) == 92_593
    assert all(d["barred"] == "all dead" for d in L if d["settle"] == "open")
    assert sum(t.get("any_finish_dead_132", 0) for t in table.values()) == 655


def test_verdicts_borrowed_from_issue_132():
    with gzip.open(ROOT / "data" / "near_palindromes" / "value15_left_open_by_settle.jsonl.gz", "rt") as fh:
        dead = {min(d["route"], mirror(d["route"])) for d in map(json.loads, fh) if d["result"] == "dead"}
    L = [d for d in read("verdicts_value15_30_to_38_rows.jsonl.gz") if "any_finish" in d]
    direct = [d for d in L if d["any_finish"] == "dead in #132"]
    assert len(direct) == 626 and len(L) - len(direct) == 29
    assert all(min(d["route"], mirror(d["route"])) in dead for d in direct)
    for d in L:
        if d not in direct:
            other = d["any_finish"].split()[4].rstrip(",")
            assert min(other, mirror(other)) in dead
            if d is L[-1] or d["rows"] == 37:
                assert same_problem.key(d["route"]) == same_problem.key(other)


def test_a_shared_finish_problem_is_the_same_problem():
    L = read("verdicts_value15_30_to_38_rows.jsonl.gz")
    routes = {d["route"] for d in L}
    shared = [d for d in L if "same_problem_as" in d]
    assert shared and all(d["same_problem_as"] in routes and d["rows"] >= 37 for d in shared)
    for d in shared[::4000]:
        assert same_problem.key(d["route"]) == same_problem.key(d["same_problem_as"])


def test_symmetry_skips_only_the_mirror_twin():
    L = [d for d in read("verdicts_value15_30_to_38_rows.jsonl.gz") if "barred_by_symmetry" in d]
    assert len(L) >= 20
    for d in L:
        skipped = {int(z) for z in d["barred_by_symmetry"]}
        run = {z + 1 for z in sat_bars.symbols_to_bar(d.get("same_problem_as", d["route"]))}
        assert skipped and not skipped & run and skipped | run == set(range(1, 8))


def test_a_barred_case_found_again():
    L = read("verdicts_value15_30_to_38_rows.jsonl.gz")
    d = next(d for d in L if d["rows"] == 37 and d["settle"] == "open" and "same_problem_as" not in d)
    assert sat_bars.one((d["route"], 0, 30, "cadical195"))["result"] == "dead"
