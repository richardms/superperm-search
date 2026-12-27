"""Issue 155 (docs/wider_wall.md): the verdicts on the wider make's undecided main paths of 5,905 with 30 to 38 rows.

Every count of the note comes from data/wider_wall; these tests check that the files agree with each other, that
the grouping and the group-size test come out again, and run some of the exact searches and SAT runs again."""
from __future__ import annotations

import collections
import gzip
import json
import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "wider_wall"
sys.path.insert(0, str(ROOT))
for sub in ("wall", "every_path", "mid_lengths", "sat_finish"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import groups  # noqa: E402

VERDICTS = {"dead_elsewhere", "dead_search", "dead_group_sizes", "dead_sat_5s", "dead_sat_60s", "open", "pending"}


def problems():
    with gzip.open(D / "problems.jsonl.gz", "rt") as fh:
        return [json.loads(x) for x in fh]


def paths():
    with gzip.open(D / "main_paths.jsonl.gz", "rt") as fh:
        return [json.loads(x) for x in fh]


def test_the_files_agree():
    ps, ms = problems(), paths()
    assert {d["verdict"] for d in ps} <= VERDICTS
    members = collections.Counter(m["key"] for m in ms)
    assert len({d["key"] for d in ps}) == len(ps) == len(members)
    for d in ps:
        assert members[d["key"]] == d["main_paths"]
    rows = collections.defaultdict(list)
    for m in ms:
        rows[m["key"]].append(m["rows"])
    assert all(d["rows"] == min(rows[d["key"]]) for d in ps)
    assert len({m["route"] for m in ms}) == len(ms)
    summary = json.loads((D / "summary.json").read_text())
    assert (summary["problems"], summary["main_paths"]) == (len(ps), len(ms))
    for v, s in summary["by_verdict"].items():
        mine = [d for d in ps if d["verdict"] == v]
        assert s["groups"] == len(mine) and s["main_paths"] == sum(d["main_paths"] for d in mine)
    route = {d["key"]: d.get("route") for d in ps}
    by_route = {m["route"]: m["key"] for m in ms}
    assert all(by_route[r] == k for k, r in route.items() if r)


def test_the_grouping_comes_out_again():
    import same_problem
    ms = paths()
    for m in random.Random(155).sample(ms, 150):
        assert same_problem.key(m["route"]) == m["key"]


def test_the_group_size_test_comes_out_again():
    ps = problems()
    failing = [d for d in ps if d["verdict"] == "dead_group_sizes"]
    also = [d for d in ps if d["verdict"] == "dead_search" and "groups" in d]
    assert failing and also
    for d in random.Random(1).sample(failing, 200) + random.Random(2).sample(also, 50):
        sizes, lone = groups.groups(d["route"])
        assert sizes == d["groups"] and any(s % 5 for s in sizes)
    for d in random.Random(3).sample([d for d in ps if d["verdict"] in ("dead_sat_5s", "open")], 100):
        assert not groups.fails(d["route"])


def test_some_exact_searches_come_out_again():
    import fast_settle
    ps = [d for d in problems() if d["verdict"] == "dead_search"]
    for d in random.Random(4).sample(ps, 25):
        res, loops, nodes = fast_settle.fast_settle(d["route"], d["steps"])
        assert res == "dead" and nodes == d["steps"]


def test_some_sat_verdicts_come_out_again():
    pytest.importorskip("pysat")
    import satfin
    ps = sorted((d for d in problems() if d["verdict"] == "dead_sat_5s"), key=lambda d: d["seconds"])
    for d in ps[:3] + ps[len(ps) // 2:len(ps) // 2 + 2]:
        assert satfin.finish(d["route"], "full", 60)["result"] == "dead"


def test_no_main_path_works():
    assert not any(d["verdict"] == "works" for d in problems())
