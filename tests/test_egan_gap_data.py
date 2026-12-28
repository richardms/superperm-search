"""Tests of the data of issue 227 (data/egan_gap/): the starts and where they are stored, every region of the walks
grown again from its seed, the summary's counts, every answer consistent with its bound, and regions decided again
with experiments/price_walk/price_walk.py."""
from __future__ import annotations

import collections
import gzip
import json
import random
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "price_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))

import family_relink as FR  # noqa: E402
import lagrange_sweep as LS  # noqa: E402
import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import region_relink as RL  # noqa: E402
import stored_strings as SS  # noqa: E402

DATA = ROOT / "data" / "egan_gap"
STARTS = DATA / "starts_m180.txt"
D, MU = 3, -1
WORD = re.compile("(?<![0-9])[1-7]{5906}(?![0-9])")


@pytest.fixture(scope="module")
def summary():
    return json.loads((DATA / "egan_gap_summary.json").read_text())


@pytest.fixture(scope="module")
def runs():
    rows = collections.defaultdict(list)
    for x in gzip.open(DATA / "egan_gap_runs.jsonl.gz", "rt"):
        r = json.loads(x)
        rows[r["run"]].append(r)
    return dict(rows)


def counts(route):
    c = PW.counts(route)
    return dict(c, M=720 - 5 * c["X"], rows=1 + c["w3"] + c["w4"] + c["more"], cost=PW.cost_of(route, D, MU))


def test_the_starts_are_strings_of_5906_of_egans_kind_with_main_paths_of_180(summary):
    starts = FR.family(str(STARTS))
    assert len(starts) == summary["starts"] == 10 and STARTS.read_text().split() == starts
    for s in starts:
        route = PW.settle(s)
        assert R.string_of(route) == s and N.is_superpermutation(s, 7)
        c = counts(route)
        assert (c["L"], c["M"], c["Y"], c["rows"], c["cost"]) == (5906, 180, 33, 34, 17685)
        assert {k: c[k] for k in summary["start_counts"]} == summary["start_counts"]
    # each start is stored where the summary says (by its canonical form)
    for w in summary["walks"]:
        s = starts[w["start"]]
        assert w["start_sha"] == RL.sha(s) and w["files"]
        for f in w["files"]:
            assert any(N.canon(x) == s for t in SS.texts(ROOT / f) for x in WORD.findall(t)), (w["start"], f)


def test_every_region_is_grown_again_from_the_walks_seed(runs, summary):
    cycles = sorted(R.neighbours(7))
    walks = [r for r in runs if r.startswith("walk_")]
    assert sorted(walks) == sorted(w["run"] for w in summary["walks"]) == [f"walk_s{j}" for j in range(10)]
    for w in summary["walks"]:
        head, steps = runs[w["run"]][0], runs[w["run"]][1:]
        j = w["start"]
        assert head["step"] == 0 and head["start"] == f"data/egan_gap/starts_m180.txt:{j}"
        assert RL.sha(PW.start_string(head["start"])) == head["start_sha"] == w["start_sha"]
        assert (head["D"], head["MU"], head["size"], head["seconds"], head["seed"], head["cap"]) == (
            D, MU, summary["size"], summary["seconds_limit"], 8000 + j, None)
        assert {k: head[k] for k in ("L", "X", "Y", "w3", "w4", "more", "cost")} == {
            k: summary["start_counts"][k] for k in ("L", "X", "Y", "w3", "w4", "more", "cost")}
        rng = random.Random(head["seed"])
        for i, r in enumerate(steps, 1):
            assert r["step"] == i and (r["cycle"], r["region_seed"]) == (rng.choice(cycles), rng.randrange(10 ** 9))
        assert len(steps) == summary["steps"] == 40
        assert all(r["status"] in ("none", "time") for r in steps)  # no walk took a step


def test_the_summary_counts_the_rows(runs, summary):
    rows = [r for run, rr in runs.items() if run.startswith("walk_") for r in rr[1:]]
    assert summary["regions"] == len(rows) == 400 and summary["complete"] and summary["steps_taken"] == 0
    assert summary["status"] == dict(sorted(collections.Counter(r["status"] for r in rows).items()))
    assert summary["by"] == dict(sorted(collections.Counter(r["by"] for r in rows).items()))
    assert summary["seconds"] == pytest.approx(sum(r["seconds"] for r in rows), abs=0.1)
    assert summary["nodes"] == [min(r["nodes"] for r in rows), max(r["nodes"] for r in rows)]
    sat = [r for r in rows if r["by"] == "sat"]
    assert summary["none_sat_joins_max"] == max(r["joins"] for r in sat if r["status"] == "none")
    late = [r["joins"] for r in rows if r["status"] == "time"]
    assert summary["time_joins"] == [min(late), max(late)]
    for w in summary["walks"]:
        steps = runs[w["run"]][1:]
        assert w["regions"] == len(steps)
        assert w["status"] == dict(sorted(collections.Counter(r["status"] for r in steps).items()))
        assert w["by"] == dict(sorted(collections.Counter(r["by"] for r in steps).items()))
    # what a step from a start needs: 3 L - Y below the start's cost, with L = 5,909 + Y - M / 5 (issue 50)
    cost = summary["start_counts"]["cost"]
    for L, v in summary["needed"].items():
        y = 3 * int(L) - (cost - 1)
        assert v == dict(Y=y, M=5 * (5909 + y - int(L)))
    assert summary["needed"]["5906"] == dict(Y=34, M=185) and summary["needed"]["5905"] == dict(Y=31, M=175)


def test_each_answer_agrees_with_its_bound(runs, summary):
    for run, rr in runs.items():
        for r in rr[1 if run.startswith("walk_") else 0:]:
            if r["by"] == "sat":
                assert r["bound"] <= r["budget"] and r["joins"] > 0 and r["status"] in ("none", "time")
            else:
                assert r["by"] == "lagrange" and r["status"] == "none" and r["bound"] > r["budget"]
            assert r["status"] != "time" or r["seconds"] >= (summary["seconds_limit"] if run.startswith("walk_")
                                                             else r["seconds_limit"])


def test_the_retry_takes_the_regions_out_of_time_with_the_fewest_joins(runs, summary):
    if "retry_kmt_300" not in runs:
        pytest.skip("no retry stored")
    late = {(r["run"], r["step"]): r for run, rr in runs.items() if run.startswith("walk_") for r in rr[1:]
            if r["status"] == "time"}
    rows = runs["retry_kmt_300"]
    s = summary["retry_kmt_300"]
    assert s["regions"] == len(rows) and s["of"] == len(late)
    assert s["status"] == dict(sorted(collections.Counter(r["status"] for r in rows).items()))
    got = {(r["walk"], r["step"]) for r in rows}
    assert len(got) == len(rows) and got <= set(late)
    # fewest joins first: every region out of time with at most the cutoff's joins, once
    assert got == {k for k, r in late.items() if r["joins"] <= s["joins_cutoff"]}
    for r in rows:
        o = late[(r["walk"], r["step"])]
        assert (r["cycle"], r["region_seed"], r["nodes"], r["budget"], r["joins"], r["first_joins"]) == (
            o["cycle"], o["region_seed"], o["nodes"], o["budget"], o["joins"], o["joins"])
        assert r["first_seconds"] == o["seconds"] and r["card"] == "kmtotalizer" and r["seconds_limit"] == 300


def _again(run_rows, r, seconds=600):
    head = run_rows[0]
    route = PW.settle(PW.start_string(head["start"]))
    free = LS.region_of(r["cycle"], head["size"], R.neighbours(7), r["region_seed"])
    return PW.resolve(route, free, head["D"], head["MU"], seconds, cap=head["cap"])


def test_regions_decided_again(runs):
    """The region the bound settled fastest and the SAT region with the fewest joins, again."""
    pytest.importorskip("numba")  # the bound compiled; the plain one gives the same numbers, slowly
    rows = [(run, r) for run, rr in runs.items() if run.startswith("walk_") for r in rr[1:]]
    picks = [min(((run, r) for run, r in rows if r["by"] == "lagrange"), key=lambda x: x[1]["seconds"]),
             min(((run, r) for run, r in rows if r["by"] == "sat" and r["status"] == "none"),
                 key=lambda x: x[1]["joins"])]
    for run, r in picks:
        status, new, info = _again(runs[run], r)
        assert status == r["status"] == "none" and new is None
        assert info == {k: r[k] for k in info}  # nodes, budget, bound, by (and joins kept, when SAT ran)
        assert set(r) - set(info) == {"run", "step", "cycle", "region_seed", "status", "seconds"}
