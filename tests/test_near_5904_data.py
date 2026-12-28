"""Tests of the data of issue 222 (data/near_5904/): every region once, the summary's counts, every answer consistent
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

import lagrange_sweep as sweep  # noqa: E402
import region  # noqa: E402
import region_relink as RL  # noqa: E402

DATA = ROOT / "data" / "near_5904"
BOUND_ALONE = ("joins", "assignment", "lagrange")


@pytest.fixture(scope="module")
def summary():
    return json.loads((DATA / "near_5904_summary.json").read_text())


@pytest.fixture(scope="module")
def runs():
    rows = collections.defaultdict(list)
    for x in gzip.open(DATA / "near_5904_runs.jsonl.gz", "rt"):
        r = json.loads(x)
        rows[r["run"]].append(r)
    return dict(rows)


def test_every_region_once(runs, summary):
    pub = RL.published()
    cycles = sorted(region.neighbours(7))
    assert set(runs) == set(summary) and {"published_k100", "published_k150"} <= set(runs) <= {
        "published_k100", "published_k150", "stopped_k150_share1", "probe_k150_e30"}
    for run, rows in runs.items():
        s = summary[run]
        assert s["strings"] == len(pub) == 98 and s["seeds"] == len(cycles[::s["every"]])
        assert {(r["size"], r["target"], r["seed"], r["novel"], r["every"]) for r in rows} == {
            (s["size"], 5904, 1, 0, s["every"])}
        assert all(r["a_sha"] == RL.sha(pub[r["a"]]) for r in rows)
        grid = [(a, c) for a in range(len(pub)) for c in cycles[::s["every"]]]
        got = [(r["a"], r["cycle"]) for r in rows]
        assert got == sorted(set(got)) and set(got) <= set(grid)
        # the processes' shares of the grid (region j went to process w of n when j % n == w) do not overlap, and
        # each process went through its share in order
        assert all(sum(j % n == w for w, n in s["shares"]) <= 1 for j in range(len(grid)))
        for w, n in s["shares"]:
            share = [g for j, g in enumerate(grid) if j % n == w]
            assert [g for g in share if g in set(got)] == share[:len(set(got) & set(share))]
        assert s["sweep"] == (got == grid)
        assert s["sweep"] or run.startswith(("probe", "stopped"))  # the two sweeps hold every region of their grid
        # the encoding of each share (issue 230): the tool writes `card` only when it is not the default
        assert sorted([w, n] for w, n, _ in s["cards"]) == sorted(s["shares"])
        card_of = {(w, n): c for w, n, c in s["cards"]}
        for j, g in enumerate(grid):
            for w, n in s["shares"]:
                if j % n == w and g in set(got):
                    r = rows[got.index(g)]
                    assert r.get("card", "mtotalizer") == card_of[(w, n)]
    # only share 1 of the regions of 150 ran with the smaller encoding: the memory limit stopped the old one
    assert summary["published_k150"]["cards"] == [[0, 4, "mtotalizer"], [1, 4, "kmtotalizer"],
                                                  [2, 4, "mtotalizer"], [3, 4, "mtotalizer"]]


def test_the_summary_counts_the_rows(runs, summary):
    for run, rows in runs.items():
        s = summary[run]
        assert s["regions"] == len(rows)
        assert s["by"] == dict(sorted(collections.Counter(r["by"] for r in rows).items()))
        assert s["status"] == dict(sorted(collections.Counter(r["status"] for r in rows).items()))
        assert s["found"] == sum(len(r["found"]) for r in rows)
        assert s["seconds"] == pytest.approx(sum(r["seconds"] for r in rows), abs=0.1)
        assert s["median_seconds"] == pytest.approx(statistics.median(r["seconds"] for r in rows), abs=0.01)
        assert s["max_seconds"] == max(r["seconds"] for r in rows)
        assert s["max_steps"] == max(r["steps"] for r in rows)
        assert s["forbidden"] == sum(r["forbidden"] for r in rows) == 0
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
            for s in r["found"]:  # would be a string of 5,904 or less
                assert len(s) <= 5904 and region.string_of(region.route_of(s, 7)) == s


def _again(r):
    nb = region.neighbours(7)
    route = region.route_of(RL.published()[r["a"]], 7)
    return sweep.one(route, sweep.region_of(r["cycle"], r["size"], nb), 5904, 300)


@pytest.mark.parametrize("run", ["published_k100", "published_k150"])
def test_regions_decided_again(runs, run):
    rows = [r for r in runs[run] if r["by"] == "lagrange"]
    # the region the bound settled in the fewest steps, and the one with the most steps below 100 (quick in plain
    # Python too)
    picks = [min(rows, key=lambda r: r["steps"]), max((r for r in rows if r["steps"] < 100), key=lambda r: r["steps"])]
    for r in picks:
        back = _again(r)
        for k in ("status", "by", "bound", "steps", "budget", "nodes", "joins", "proved"):
            assert back[k] == r[k], (run, r["a"], r["cycle"], k)


def test_a_region_settled_by_sat_decided_again(runs):
    """The SAT region of the regions of 100 with the fewest joins left, again (seconds with the compiled bound)."""
    pytest.importorskip("numba")
    r = min((r for r in runs["published_k100"] if r["by"] == "sat" and r["status"] == "none"),
            key=lambda r: r["joins"])
    back = _again(r)
    for k in ("status", "by", "bound", "steps", "budget", "nodes", "joins", "proved", "found"):
        assert back[k] == r[k], (r["a"], r["cycle"], k)


def test_the_stopped_share_and_its_rerun_agree(runs, summary):
    """Share 1 of the regions of 150, stopped by the memory limit with the old encoding, and its rerun with the
    smaller one: the same bound on every region both reached, and the same answer wherever both decided."""
    again = {(r["a"], r["cycle"]): r for r in runs["published_k150"]}
    both = [(r, again[(r["a"], r["cycle"])]) for r in runs["stopped_k150_share1"]]
    assert len(both) == summary["stopped_k150_share1"]["regions"] == summary["stopped_k150_share1"]["rerun"][
        "regions"]
    for x, y in both:
        assert "card" not in x and y["card"] == "kmtotalizer"
        for k in ("nodes", "budget", "bound", "steps", "joins", "by"):
            assert x[k] == y[k], (x["a"], x["cycle"], k)
        assert "time" in (x["status"], y["status"]) or x["status"] == y["status"]
    rerun = summary["stopped_k150_share1"]["rerun"]
    assert rerun["same_status"] == sum(x["status"] == y["status"] for x, y in both)
    assert rerun["settled_now"] == sum(x["status"] == "time" != y["status"] for x, y in both)
    assert rerun["open_now"] == sum(y["status"] == "time" != x["status"] for x, y in both)
