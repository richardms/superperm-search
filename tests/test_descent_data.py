"""Tests of the data of issue 214 (data/descent/): the strings derived again from the census, every region once, the
summary's counts, and a few regions decided again with experiments/region_walk/lagrange_sweep.py."""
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
import region_novel as N  # noqa: E402
import region_relink as RL  # noqa: E402

DATA = ROOT / "data" / "descent"
FAMILIES = {"egan": ROOT / "data" / "known" / "egan_7_5906_all83.txt", "issue73": DATA / "issue73_far_5906.txt",
            "control": DATA / "control_record_type_5906.txt"}
BOUND_ALONE = ("joins", "assignment", "lagrange")


@pytest.fixture(scope="module")
def summary():
    return json.loads((DATA / "descent_summary.json").read_text())


@pytest.fixture(scope="module")
def runs():
    rows = collections.defaultdict(list)
    for x in gzip.open(DATA / "descent_runs.jsonl.gz", "rt"):
        r = json.loads(x)
        rows[r["run"]].append(r)
    return dict(rows)


@pytest.fixture(scope="module")
def keys():
    return {f: FR.family(p) for f, p in FAMILIES.items()}


def test_the_strings_are_the_census_ones(keys):
    cen = {r["sha"]: r for x in gzip.open(ROOT / "data" / "structure_census" / "strings.jsonl.gz", "rt")
           for r in [json.loads(x)]}
    far, near = set(), set()
    for x in gzip.open(ROOT / "data" / "cross_finish" / "strings_new.jsonl.gz", "rt"):
        r = json.loads(x)
        if r["length"] == 5906:
            k = N.canon(r["string"])
            (far if cen[RL.sha(k)]["nearest_5905"] >= 75 else near).add(k)
    # issue 73's 238 strings of 5,906: 168 far from every 5,905 (Egan's family), 70 one apart (its complete lists)
    assert (len(far), len(near)) == (168, 70)
    assert set(keys["issue73"]) == far and set(keys["control"]) == near
    assert all(cen[RL.sha(k)]["nearest_5905"] == 1 for k in near)
    for f in ("issue73", "control"):
        assert FAMILIES[f].read_text().split() == keys[f]  # stored in the order the tools number them
    assert len(keys["egan"]) == 83
    for f in keys:
        for k in keys[f]:
            assert len(k) == 5906 and region.string_of(region.route_of(k, 7)) == k


def test_every_region_once(runs, summary, keys):
    cycles = sorted(region.neighbours(7))
    assert {"egan_k100", "egan_k100_first", "issue73_k100", "control_k100"} <= set(runs) == set(summary)
    for run, rows in runs.items():
        s = summary[run]
        fam = keys[s["family"]]
        assert s["strings"] == len(fam)
        assert {(r["size"], r["target"], r["seed"], r["novel"], r["every"], r["family"]) for r in rows} == {
            (s["size"], 5905, 1, s["novel"], s["every"], s["family"])}
        assert all(r["a_sha"] == RL.sha(fam[r["a"]]) for r in rows)
        grid = [(a, c) for a in range(len(fam)) for c in cycles[::s["every"]]]
        got = [(r["a"], r["cycle"]) for r in rows]
        assert got == sorted(set(got)) and set(got) <= set(grid)
        # the processes' shares of the grid (region j went to process w of n when j % n == w) do not overlap, and
        # each process went through its share in order
        assert all(sum(j % n == w for w, n in s["shares"]) <= 1 for j in range(len(grid)))
        for w, n in s["shares"]:
            share = [g for j, g in enumerate(grid) if j % n == w]
            assert [g for g in share if g in set(got)] == share[:len(set(got) & set(share))]
        assert set(got) <= {g for j, g in enumerate(grid) if any(j % n == w for w, n in s["shares"])}
        assert s["sweep"] == (got == grid)  # a sweep: every region of the grid around every string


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
        assert s["status_by_cycle"] == {c: dict(sorted(collections.Counter(r["status"] for r in rows
                                                                           if r["cycle"] == c).items()))
                                        for c in sorted({r["cycle"] for r in rows})}


def test_each_answer_agrees_with_its_bound(runs):
    published = set(RL.published())
    for run, rows in runs.items():
        for r in rows:
            if r["by"] in BOUND_ALONE:
                assert r["proved"] and r["status"] == "none" and r["bound"] > r["budget"]
            else:
                assert r["by"] == "sat" and not r["proved"] and r["bound"] <= r["budget"] and r["joins"] > 0
            assert (r["status"] == "found") == bool(r["found"])
            for s in r["found"]:
                assert len(s) <= 5905
                if not run.startswith("control"):
                    raise AssertionError(f"{run}: a string of {len(s)} letters")
                assert N.canon(s) in published  # near the record-type strings, the published strings come back
    # the control finds them in every region grown from 1-cycle 1234567, where every stored string starts
    assert {c: v for c, v in sorted({r["cycle"]: 0 for r in runs["control_k100"]}.items())} == {"1234567": 0,
                                                                                                "1523467": 0}
    for r in runs["control_k100"]:
        assert (r["status"] == "found") == (r["cycle"] == "1234567")


def test_the_two_passes_over_egans_strings_agree(runs, summary):
    """Egan's regions were run twice (the first pass mostly with the bound in plain Python, the second compiled):
    every field but the time agrees, except where the first pass ran out of time, as the summary lists."""
    now = {(r["a"], r["cycle"]): r for r in runs["egan_k100"]}
    differ = []
    for r in runs["egan_k100_first"]:
        q = now[(r["a"], r["cycle"])]
        if any(r[k] != q[k] for k in r if k not in ("run", "seconds")):
            assert r["status"] == "time"
            differ.append(dict(a=r["a"], a_sha=r["a_sha"], cycle=r["cycle"], first=r["status"],
                               first_seconds=r["seconds"], now=q["status"], now_by=q["by"], now_seconds=q["seconds"]))
    fp = summary["egan_k100"]["first_pass"]
    assert fp == dict(regions=len(runs["egan_k100_first"]), same=len(runs["egan_k100_first"]) - len(differ),
                      differ=differ)
    assert summary["egan_k100"]["bound_code"] == "compiled" and summary["egan_k100"]["sweep"]


def _again(r, keys):
    nb = region.neighbours(7)
    route = region.route_of(keys[r["family"]][r["a"]], 7)
    return sweep.one(route, sweep.region_of(r["cycle"], r["size"], nb), 5905, 900)


@pytest.mark.parametrize("run", ["egan_k100", "issue73_k100"])
def test_regions_decided_again(runs, keys, run):
    rows = [r for r in runs[run] if r["by"] == "lagrange"]
    # the region the bound settled in the fewest steps, and the one with the most steps below 100 (quick in plain
    # Python too)
    picks = [min(rows, key=lambda r: r["steps"]), max((r for r in rows if r["steps"] < 100), key=lambda r: r["steps"])]
    for r in picks:
        back = _again(r, keys)
        for k in ("status", "by", "bound", "steps", "budget", "nodes", "joins", "proved"):
            assert back[k] == r[k], (run, r["a"], r["cycle"], k)


def test_a_region_settled_by_sat_decided_again(runs, keys):
    """The SAT region with the fewest joins left, again: seconds with the compiled bound (minutes without)."""
    pytest.importorskip("numba")
    r = min((r for r in runs["egan_k100"] if r["by"] == "sat" and r["status"] == "none"), key=lambda r: r["joins"])
    back = _again(r, keys)
    for k in ("status", "by", "bound", "steps", "budget", "nodes", "joins", "proved", "found"):
        assert back[k] == r[k], (r["a"], r["cycle"], k)
