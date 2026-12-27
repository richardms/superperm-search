"""Tests of the data of issue 206 (data/region_walk/lagrange_*): every region once, the summary's counts, and a few
regions decided again with the tools of experiments/region_walk/lagrange_sweep.py."""
from __future__ import annotations

import collections
import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))

import lagrange_sweep as sweep  # noqa: E402
import region  # noqa: E402

DATA = ROOT / "data" / "region_walk"
RECORD = ROOT / "data" / "n7_5905_rebuilt_from_teodorescu_kernel.txt"
EGAN = ROOT / "data" / "known" / "egan_7_5906_all83.txt"
BOUND_ALONE = ("joins", "assignment", "lagrange")


def runs_of(name):
    rows = collections.defaultdict(list)
    for x in gzip.open(DATA / name, "rt"):
        r = json.loads(x)
        rows[r["run"]].append(r)
    return dict(rows)


@pytest.fixture(scope="module")
def summary():
    return json.loads((DATA / "lagrange_summary.json").read_text())


@pytest.fixture(scope="module")
def sweeps():
    return runs_of("lagrange_sweeps.jsonl.gz")


@pytest.fixture(scope="module")
def pairs():
    return runs_of("lagrange_pairs.jsonl.gz")


def test_every_sweep_holds_its_regions_once(sweeps, summary):
    cycles = sorted(region.neighbours(7))
    assert {"record_5904_k60", "record_5904_k80", "novel_5905_k60"} <= set(sweeps)
    for run, rows in sweeps.items():
        s = summary[run]
        assert {(r["size"], r["target"], r["seed"], r["novel"]) for r in rows} == {(s["size"], s["target"], 1,
                                                                                    s["novel"])}
        if run.startswith("around"):
            # 8 regions around each of the 98 published classes
            assert [(r["a"], r["cycle"]) for r in rows] == [(a, c) for a in range(98) for c in cycles[::s["every"]]]
            keys = sweep.RL.published()
            assert all(r["a_sha"] == sweep.RL.sha(keys[r["a"]]) for r in rows)
        else:
            # every seed 1-cycle of the record, or every `every`-th
            assert [r["cycle"] for r in rows] == cycles[::s.get("every", 1)]
            assert {r["start"] for r in rows} == {sweep.RL.sha(RECORD.read_text().split()[0])}


def test_the_summary_counts_the_rows(sweeps, pairs, summary):
    for run, rows in list(sweeps.items()) + list(pairs.items()):
        s = summary[run]
        assert s["regions"] == len(rows)
        assert s["by"] == dict(sorted(collections.Counter(r["by"] for r in rows).items()))
        assert s["status"] == dict(sorted(collections.Counter(r["status"] for r in rows).items()))
        assert s["found"] == sum(len(r["found"]) for r in rows)
        assert s["seconds"] == pytest.approx(sum(r["seconds"] for r in rows), abs=0.1)
        assert s["forbidden"] == sum(r["forbidden"] for r in rows) and s["again"] == sum(r["again"] for r in rows)
        assert s["most_forbidden"] == max(r["forbidden"] for r in rows)


def test_each_answer_agrees_with_its_bound(sweeps, pairs):
    for run, rows in list(sweeps.items()) + list(pairs.items()):
        for r in rows:
            assert r["status"] in ("none", "time") and r["found"] == []
            assert r["proved"] == (r["by"] in BOUND_ALONE) and (r["status"] == "none" or not r["proved"])
            if r["by"] == "lagrange":
                assert r["bound"] > r["budget"]
            if r["by"] == "sat":
                assert r["bound"] <= r["budget"] and r["joins"] > 0
            if r["novel"]:
                # the start string is published, so it is always within reach, and forbidden
                assert r["forbidden"] >= r["expressible"] >= 1
    for run in ("record_5904_k60", "record_5904_k80"):
        assert all(r["status"] == "none" for r in sweeps[run])
    assert all(r["proved"] for r in sweeps["record_5904_k60"])


def test_the_egan_regions_are_those_of_issue_202(pairs, summary):
    old = {(r["a"], r["b"]): r for x in gzip.open(DATA / "egan_relink.jsonl.gz", "rt")
           for r in [json.loads(x)] if r["run"] == "egan_5905"}
    rows = pairs["egan_5905_le55"]
    assert {(r["a"], r["b"]): r["region"] for r in rows} == {k: o["region"] for k, o in old.items()}
    assert all(r["status"] == "none" for r in rows)
    late = [r for r in rows if old[(r["a"], r["b"])]["status"] == "time"]
    assert [(r["a"], r["b"], r["by"]) for r in late] == [(33, 78, "lagrange")]
    assert summary["egan_33_78"] == {k: late[0][k] for k in summary["egan_33_78"]}


def test_a_few_regions_come_out_the_same(sweeps, pairs):
    s = RECORD.read_text().split()[0]
    route = region.route_of(s, 7)
    nb = region.neighbours(7)
    picks = [next(r for r in sweeps["record_5904_k60"] if r["by"] == "assignment"),
             max((r for r in sweeps["record_5904_k60"] if r["by"] == "lagrange"), key=lambda r: r["steps"]),
             min(sweeps["record_5904_k80"], key=lambda r: r["seconds"])]
    for r in picks:
        got = sweep.one(route, sweep.region_of(r["cycle"], r["size"], nb), r["target"], 600)
        assert {k: got[k] for k in ("status", "by", "bound", "steps", "budget", "nodes")} == \
            {k: r[k] for k in ("status", "by", "bound", "steps", "budget", "nodes")}
    keys = sweep.FR.family(EGAN)
    r = next(r for r in pairs["egan_5905_le55"] if (r["a"], r["b"]) == (33, 78))
    got = sweep.one(region.route_of(keys[33], 7), set(r["region"]), 5905, 600)
    assert (got["status"], got["by"], got["bound"], got["steps"]) == ("none", "lagrange", r["bound"], r["steps"])


def test_a_novelty_region_comes_out_the_same(sweeps):
    s = RECORD.read_text().split()[0]
    route = region.route_of(s, 7)
    nb = region.neighbours(7)
    pub = sweep.RL.published()
    reach = sweep.Reach(route, pub, sweep.N.Perms(7), 14 * 60)
    r = min(sweeps["novel_5905_k60"], key=lambda r: r["seconds"])
    free = sweep.region_of(r["cycle"], 60, nb)
    forbid = reach.forbidden(free)
    got = sweep.one(route, free, 5905, 600, forbid, set(pub), 20)
    keys = ("status", "by", "bound", "steps", "budget", "joins", "forbidden", "expressible", "again", "found")
    assert {k: got[k] for k in keys} == {k: r[k] for k in keys}
