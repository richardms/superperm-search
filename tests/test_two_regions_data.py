"""Tests of the data of issue 223 (data/two_regions/): every union of two regions once, the summary's counts, every
answer consistent with its bound, and a few unions decided again with experiments/region_walk/lagrange_sweep.py."""
from __future__ import annotations

import collections
import gzip
import itertools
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

DATA = ROOT / "data" / "two_regions"
BOUND_ALONE = ("joins", "assignment", "lagrange")


@pytest.fixture(scope="module")
def summary():
    return json.loads((DATA / "two_regions_summary.json").read_text())


@pytest.fixture(scope="module")
def runs():
    rows = collections.defaultdict(list)
    for x in gzip.open(DATA / "two_regions_runs.jsonl.gz", "rt"):
        r = json.loads(x)
        rows[r["run"]].append(r)
    return dict(rows)


def test_every_union_once(runs, summary):
    pub = RL.published()
    nb = region.neighbours(7)
    cycles = sorted(nb)
    assert set(runs) == set(summary) == {"published_twice_k75"}
    for run, rows in runs.items():
        s = summary[run]
        seeds = cycles[::s["every"]]
        assert s["strings"] == len(pub) == 98 and s["seeds"] == len(seeds) == 8 and s["pairs"] == 28
        assert {(r["size"], r["target"], r["seed"], r["every"]) for r in rows} == {(s["size"], 5904, 1, s["every"])}
        assert all(r["a_sha"] == RL.sha(pub[r["a"]]) for r in rows)
        grid = [(a, c, d) for a in range(len(pub)) for c, d in itertools.combinations(seeds, 2)]
        got = [(r["a"], r["cycle"], r["cycle2"]) for r in rows]
        assert got == sorted(set(got)) and set(got) <= set(grid)
        # the processes' shares of the grid (union j went to process w of n when j % n == w) do not overlap, and
        # each process went through its share in order
        assert all(sum(j % n == w for w, n in s["shares"]) <= 1 for j in range(len(grid)))
        for w, n in s["shares"]:
            share = [g for j, g in enumerate(grid) if j % n == w]
            assert [g for g in share if g in set(got)] == share[:len(set(got) & set(share))]
        # only the shares that ran (the scope of issue 223: shares 0 and 1 of 4, so 14 of the 28 pairs of every
        # class), each to its end
        assert s["shares"] == [[0, 4], [1, 4]] and s["grid"] == len(grid) == 2744
        scope = [g for j, g in enumerate(grid) if any(j % n == w for w, n in s["shares"])]
        assert s["sweep"] and got == scope and s["scope"] == len(scope) == 1372
        assert s["tried"] == [p for p in range(28) if p % 4 in (0, 1)]
        pairs = list(itertools.combinations(seeds, 2))
        assert {(c, d) for _, c, d in got} == {pairs[p] for p in s["tried"]}
        # the two regions of each union, as the tool grows them
        regions = {c: sweep.region_of(c, s["size"], nb) for c in seeds}
        for r in rows:
            x, y = regions[r["cycle"]], regions[r["cycle2"]]
            assert (r["overlap"], r["free"]) == (len(x & y), len(x | y))


def test_each_union_is_one_connected_region_outside_the_regions_of_issue_222(summary):
    """Each union is connected in the graph of 1-cycles that share a 2-cycle (Codex, issue 223): in effect one region
    of another shape. None lies inside a region of issue 222 (150 1-cycles from every 90th seed, 100 from every
    10th)."""
    nb = region.neighbours(7)
    cycles = sorted(nb)
    s = summary["published_twice_k75"]
    regions = {c: sweep.region_of(c, s["size"], nb) for c in cycles[::s["every"]]}
    big = [sweep.region_of(c, 150, nb) for c in cycles[::90]] + [sweep.region_of(c, 100, nb) for c in cycles[::10]]
    disjoint, inside, inside_tried = [], 0.0, 0.0
    for p, (c, d) in enumerate(itertools.combinations(sorted(regions), 2)):
        u = regions[c] | regions[d]
        left = set(u)
        todo = [left.pop()]
        while todo:
            for v in nb[todo.pop()]:
                if v in left:
                    left.remove(v)
                    todo.append(v)
        assert not left, (c, d)
        if not regions[c] & regions[d]:
            disjoint.append([p, c, d, sum(v in regions[d] for x in regions[c] for v in nb[x])])
        share = max(len(u & b) / len(u) for b in big)
        inside = max(inside, share)
        if p in s["tried"]:
            inside_tried = max(inside_tried, share)
    assert s["shapes"] == dict(connected=28, disjoint=disjoint, inside_222=round(inside, 4),
                               inside_222_tried=round(inside_tried, 4))
    # the one pair of regions with no 1-cycle in common still has edges between them, and was not among those run
    assert inside < 1 and len(disjoint) == 1 and disjoint[0][3] > 0 and disjoint[0][0] not in s["tried"]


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
        assert s["free"] == [min(r["free"] for r in rows), max(r["free"] for r in rows)]
        assert s["overlap"] == [min(r["overlap"] for r in rows), max(r["overlap"] for r in rows)]
        assert s["time_rows"] == [{k: r[k] for k in ("a", "a_sha", "cycle", "cycle2", "free", "nodes", "budget",
                                                     "bound", "steps", "joins", "seconds")}
                                  for r in rows if r["status"] == "time"]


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
    free = sweep.region_of(r["cycle"], r["size"], nb) | sweep.region_of(r["cycle2"], r["size"], nb)
    return sweep.one(route, free, 5904, 300)


def test_unions_decided_again(runs):
    rows = [r for r in runs["published_twice_k75"] if r["by"] == "lagrange"]
    # the union the bound settled in the fewest steps, and the one with the most steps below 100 (quick in plain
    # Python too)
    picks = [min(rows, key=lambda r: r["steps"]), max((r for r in rows if r["steps"] < 100), key=lambda r: r["steps"])]
    for r in picks:
        back = _again(r)
        for k in ("status", "by", "bound", "steps", "budget", "nodes", "joins", "proved"):
            assert back[k] == r[k], (r["a"], r["cycle"], r["cycle2"], k)
