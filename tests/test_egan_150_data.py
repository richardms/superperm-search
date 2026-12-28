"""Tests of the data of issue 232 (data/egan_150/): every region once, the summary's counts, every answer consistent
with its bound, and a few regions decided again with experiments/region_walk/lagrange_sweep.py."""
from __future__ import annotations

import collections
import gzip
import json
import statistics
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))

import family_relink as FR  # noqa: E402
import lagrange_sweep as sweep  # noqa: E402
import region  # noqa: E402
import region_relink as RL  # noqa: E402

DATA = ROOT / "data" / "egan_150"
EGAN = ROOT / "data" / "known" / "egan_7_5906_all83.txt"
BOUND_ALONE = ("joins", "assignment", "lagrange")


@pytest.fixture(scope="module")
def summary():
    return json.loads((DATA / "egan_150_summary.json").read_text())


@pytest.fixture(scope="module")
def runs():
    rows = collections.defaultdict(list)
    for x in gzip.open(DATA / "egan_150_runs.jsonl.gz", "rt"):
        r = json.loads(x)
        rows[r["run"]].append(r)
    return dict(rows)


@pytest.fixture(scope="module")
def keys():
    return FR.family(EGAN)


RETRY = "retry_kmt_600"


def test_every_region_once(runs, summary, keys):
    cycles = sorted(region.neighbours(7))
    assert set(runs) == set(summary) == {"egan_k150", "probe_k150", RETRY} and len(keys) == 83
    for run, rows in runs.items():
        if run == RETRY:
            continue
        s = summary[run]
        assert s["strings"] == len(keys) and s["source"] == "data/known/egan_7_5906_all83.txt"
        assert s["seeds"] == len(cycles[::s["every"]]) == 8
        assert {(r["size"], r["target"], r["seed"], r["novel"], r["every"], r["card"]) for r in rows} == {
            (s["size"], 5905, 1, 0, s["every"], s["card"])} == {(150, 5905, 1, 0, 90, "kmtotalizer")}
        assert all(r["a_sha"] == RL.sha(keys[r["a"]]) for r in rows)
        grid = [(a, c) for a in range(len(keys)) for c in cycles[::s["every"]]]
        got = [(r["a"], r["cycle"]) for r in rows]
        assert got == sorted(set(got)) and set(got) <= set(grid)
        # the processes' shares of the grid (region j went to process w of n when j % n == w) do not overlap, and
        # each process went through its share in order
        assert all(sum(j % n == w for w, n in s["shares"]) <= 1 for j in range(len(grid)))
        for w, n in s["shares"]:
            share = [g for j, g in enumerate(grid) if j % n == w]
            assert [g for g in share if g in set(got)] == share[:len(set(got) & set(share))]
        assert set(got) <= {g for j, g in enumerate(grid) if any(j % n == w for w, n in s["shares"])}
        assert s["sweep"] == (got == grid)
    assert summary["egan_k150"]["sweep"] and summary["egan_k150"]["regions"] == 664


def test_the_summary_counts_the_rows(runs, summary):
    for run, rows in runs.items():
        if run == RETRY:
            continue
        s = summary[run]
        sat = [r for r in rows if r["by"] == "sat"]
        assert s["regions"] == len(rows)
        assert s["by"] == dict(sorted(collections.Counter(r["by"] for r in rows).items()))
        assert s["status"] == dict(sorted(collections.Counter(r["status"] for r in rows).items()))
        assert s["found"] == sum(len(r["found"]) for r in rows)
        assert s["seconds"] == pytest.approx(sum(r["seconds"] for r in rows), abs=0.1)
        assert s["median_seconds"] == pytest.approx(statistics.median(r["seconds"] for r in rows), abs=0.01)
        assert s["max_seconds"] == max(r["seconds"] for r in rows)
        assert s["max_steps"] == max(r["steps"] for r in rows)
        assert s["forbidden"] == sum(r["forbidden"] for r in rows) == 0
        assert s["none_sat_joins_max"] == max((r["joins"] for r in sat if r["status"] == "none"), default=None)
        assert s["status_by_cycle"] == {c: dict(sorted(collections.Counter(r["status"] for r in rows
                                                                           if r["cycle"] == c).items()))
                                        for c in sorted({r["cycle"] for r in rows})}
        assert s["time_rows"] == [{k: r[k] for k in ("a", "a_sha", "cycle", "nodes", "budget", "bound", "steps",
                                                     "joins", "seconds")} for r in rows if r["status"] == "time"]


def test_each_answer_agrees_with_its_bound(runs, summary):
    for run, rows in runs.items():
        for r in rows:
            if r["by"] in BOUND_ALONE:
                assert r["proved"] and r["status"] == "none" and r["bound"] > r["budget"]
            else:
                assert r["by"] == "sat" and not r["proved"] and r["bound"] <= r["budget"] and r["joins"] > 0
            assert (r["status"] == "found") == bool(r["found"])
            assert r["status"] != "time" or r["seconds"] >= summary[run]["seconds_limit"]
            for s in r["found"]:  # would be a string of 5,905 or less near Egan's family
                assert len(s) <= 5905 and region.string_of(region.route_of(s, 7)) == s


def _again(r, keys):
    nb = region.neighbours(7)
    route = region.route_of(keys[r["a"]], 7)
    return sweep.one(route, sweep.region_of(r["cycle"], r["size"], nb), 5905, 300)


def test_regions_decided_again(runs, keys):
    """The region the bound settled in the fewest steps, and the one with the most steps below 100, again: the bound
    does not depend on the encoding of the budgets, so the tool's default gives the same answer."""
    rows = [r for r in runs["egan_k150"] if r["by"] == "lagrange"]
    picks = [min(rows, key=lambda r: r["steps"]), max((r for r in rows if r["steps"] < 100), key=lambda r: r["steps"])]
    for r in picks:
        back = _again(r, keys)
        for k in ("status", "by", "bound", "steps", "budget", "nodes", "joins", "proved"):
            assert back[k] == r[k], (r["a"], r["cycle"], k)


def test_a_region_settled_by_sat_decided_again(runs, keys):
    """The SAT region with the fewest joins left, again (seconds with the compiled bound)."""
    pytest.importorskip("numba")
    r = min((r for r in runs["egan_k150"] if r["by"] == "sat" and r["status"] == "none"), key=lambda r: r["joins"])
    back = _again(r, keys)
    for k in ("status", "by", "bound", "steps", "budget", "nodes", "joins", "proved", "found"):
        assert back[k] == r[k], (r["a"], r["cycle"], k)


def test_the_retry_takes_the_regions_out_of_time_with_the_fewest_joins(runs, summary):
    """The retry re-solves every region of the sweep that ran out of time with at most `joins_cutoff` joins kept,
    fewest joins first, each once (process w of n taking the places w mod n), with the same region and model and
    more seconds; its summary counts its rows."""
    s, rows = summary[RETRY], runs[RETRY]
    first = {(r["a"], r["cycle"]): r for r in runs["egan_k150"]}
    late = sorted((r for r in first.values() if r["status"] == "time" and r["joins"] <= s["joins_cutoff"]),
                  key=lambda r: (r["joins"], r["a"], r["cycle"]))
    assert sorted((r["a"], r["cycle"]) for r in rows) == sorted((r["a"], r["cycle"]) for r in late)
    assert s["complete"] and s["regions"] == s["late"] == len(late) == len(rows)
    assert s["of_time"] == summary["egan_k150"]["status"]["time"]
    assert all(sum(j % n == w for w, n in s["shares"]) == 1 for j in range(len(late)))
    for r in rows:
        x = first[(r["a"], r["cycle"])]
        assert r["seconds_limit"] == s["seconds_limit"] and r["card"] == "kmtotalizer"
        assert r["first_seconds"] == x["seconds"] and r["first_joins"] == x["joins"]
        for k in ("a_sha", "size", "target", "seed", "novel", "every", "nodes", "budget", "joins"):
            assert r[k] == x[k], (r["a"], r["cycle"], k)
        assert r["status"] != "time" or r["seconds"] >= s["seconds_limit"]
        assert r["by"] == "sat" and r["status"] in ("none", "time") and not r["found"]
    assert s["status"] == dict(sorted(collections.Counter(r["status"] for r in rows).items()))
    assert s["by"] == dict(sorted(collections.Counter(r["by"] for r in rows).items()))
    assert s["found"] == 0 and s["seconds"] == pytest.approx(sum(r["seconds"] for r in rows), abs=0.1)
    assert s["none_joins_max"] == max((r["joins"] for r in rows if r["status"] == "none"), default=None)
    assert s["time_rows"] == [{k: r[k] for k in ("a", "a_sha", "cycle", "joins", "seconds")}
                              for r in rows if r["status"] == "time"]
