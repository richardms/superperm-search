"""Tests of the data of issue 217 (data/far_descent/): the start strings and how they were picked, the stored classes
of 5,906 the runs block, every region once, the summary's counts, and a few regions decided again with
experiments/region_walk/lagrange_sweep.py."""
from __future__ import annotations

import collections
import gzip
import hashlib
import json
import lzma
import statistics
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "structure_census"))

import family_relink as FR  # noqa: E402
import lagrange_sweep as sweep  # noqa: E402
import region  # noqa: E402
import region_novel as N  # noqa: E402
import region_relink as RL  # noqa: E402
import structure  # noqa: E402

DATA = ROOT / "data" / "far_descent"
KNOWN = "0f2c84f86f17158e"
BOUND_ALONE = ("joins", "assignment", "lagrange")
LIMIT = {"probe_k100": 900, "first_look_k100": 120, "picks_k100": 120, "retry_k100_900s": 900}
SETTINGS = ("size", "target", "seed", "novel", "every", "known")


def numbered(words) -> list:
    """Classes in the order family_relink.family numbers the strings of a file."""
    return sorted({N.canon(w) for w in words}, key=lambda k: hashlib.sha256(k.encode()).hexdigest())


def xz_lines(path: Path) -> list:
    return lzma.decompress(path.read_bytes()).decode().split()


@pytest.fixture(scope="module")
def summary():
    return json.loads((DATA / "far_descent_summary.json").read_text())


@pytest.fixture(scope="module")
def groups():
    return json.loads((DATA / "far_groups.json").read_text())


@pytest.fixture(scope="module")
def runs():
    rows = collections.defaultdict(list)
    for x in gzip.open(DATA / "far_descent_runs.jsonl.gz", "rt"):
        r = json.loads(x)
        rows[r["run"]].append(r)
    return dict(rows)


@pytest.fixture(scope="module")
def known():
    return xz_lines(DATA / "known_5906.txt.xz")


@pytest.fixture(scope="module")
def keys():
    """The start strings of each family, numbered as the runs number them."""
    gf = {RL.sha(N.canon(s)): N.canon(s) for s in xz_lines(ROOT / "data" / "group_finish" / "strings_5907.txt.xz")}
    diff = [json.loads(x) for x in gzip.open(ROOT / "data" / "group_finish" / "different_finishes.jsonl.gz", "rt")]
    probe = json.loads((DATA / "far_descent_summary.json").read_text())["probe_k100"]["names"]
    return dict(picks=xz_lines(DATA / "far_picks_5907.txt.xz"),
                issue95_far=numbered(gf[r["sha"]] for r in diff if r["apart_stored"] >= 62),
                probe=numbered(gf[s] for s in probe))


def test_the_start_strings(keys):
    assert {f: len(k) for f, k in keys.items()} == dict(picks=628, issue95_far=864, probe=6)
    assert keys["picks"] == numbered(keys["picks"])  # stored in the order the tools number them
    assert set(keys["probe"]) <= set(keys["issue95_far"])
    for f in keys:
        for k in keys[f]:
            assert len(k) == 5907 and region.string_of(region.route_of(k, 7)) == k


def test_how_the_picks_were_chosen(groups, keys):
    classes = groups["classes"]
    assert len(classes) == groups["stored_5907"] == 3313 and len({c[0] for c in classes}) == 3313
    far = [c for c in classes if c[1] >= 62]
    assert len(far) == groups["far"] == 3008 and all(c[3] is not None for c in far)
    assert all(c[3] is None for c in classes if c[1] < 62)
    size = collections.Counter(c[3] for c in far)
    assert len(size) == groups["groups"] == len(groups["picks"]) == 628
    assert groups["group_sizes"] == sorted(size.values(), reverse=True)
    assert {p["sha"] for p in groups["picks"]} == {RL.sha(k) for k in keys["picks"]}
    for p in groups["picks"]:
        members = [c for c in far if c[3] == p["group"]]
        assert p["size"] == len(members)
        best = max(members, key=lambda c: (c[1], c[0]))  # farthest from every 5,906, then the larger name
        assert best[0] == p["sha"] and [best[1], best[2]] == [p["apart_5906"], p["apart_5905"]]
    assert groups["known_5906"] == KNOWN
    # the main path where the data records it: the census (issue 77), then issue 95's finishes
    route = {}
    for x in gzip.open(ROOT / "data" / "structure_census" / "strings.jsonl.gz", "rt"):
        r = json.loads(x)
        if r["route"]:
            route.setdefault(r["sha"], r["route"])
    for x in gzip.open(ROOT / "data" / "group_finish" / "different_finishes.jsonl.gz", "rt"):
        r = json.loads(x)
        route.setdefault(r["sha"], r["route"])
    assert [p["route"] for p in groups["picks"]] == [route.get(p["sha"]) for p in groups["picks"]]


def test_the_distances_of_some_picks(groups, keys, known):
    """The census distances of every 32nd pick to the nearest stored 5,906 and to the nearest published 5,905."""
    by = {RL.sha(k): k for k in keys["picks"]}
    picks = groups["picks"][::32]
    X = np.array([structure.walked(by[p["sha"]]) for p in picks])
    Y6 = np.array([structure.walked(k) for k in known])
    Y5 = np.array([structure.walked(k) for k in RL.published()])
    for Y, field in ((Y6, "apart_5906"), (Y5, "apart_5905")):
        S = structure.shared(X, Y)
        apart = np.maximum(X.sum(1)[:, None], Y.sum(1)[None, :]) - S
        assert apart.min(1).tolist() == [p[field] for p in picks]
    assert [int(x) for x in X.sum(1)] == [p["walked"] for p in picks]


def test_the_blocked_classes_of_5906(known, runs):
    assert len(known) == 742 and known == numbered(known)
    assert RL.sha("\n".join(sorted(known))) == KNOWN  # the name `lagrange_sweep.py --known` gives them
    assert all(r["known"] == KNOWN for rows in runs.values() for r in rows)
    published, padded = set(RL.published()), 0
    for k in known:
        assert len(k) == 5906 and N.canon(k) == k
        s = region.string_of(region.route_of(k, 7))
        if s != k:  # a published 5,905 with one letter more at the end
            assert s == k[:-1] and N.canon(s) in published
            padded += 1
    assert padded == 45
    # they hold both stored families of 5,906: Egan's and the census's
    assert set(FR.family(ROOT / "data" / "known" / "egan_7_5906_all83.txt")) <= set(known)
    census = [json.loads(x) for x in gzip.open(ROOT / "data" / "structure_census" / "strings.jsonl.gz", "rt")]
    assert {r["sha"] for r in census if r["length"] == 5906} <= {RL.sha(k) for k in known}


def test_every_region_once(runs, summary, keys):
    cycles = sorted(region.neighbours(7))
    assert set(runs) == set(LIMIT) and set(summary) == set(LIMIT) | {"met_twice"}
    for run, rows in runs.items():
        s = summary[run]
        fam = keys[s["family"]]
        assert s["seconds_limit"] == LIMIT[run]
        assert {tuple(r[k] for k in SETTINGS) + (r["family"],) for r in rows} == {(100, 5906, 1, 20, 360, KNOWN,
                                                                                    s["family"])}
        assert all(r["a_sha"] == RL.sha(fam[r["a"]]) for r in rows)
        got = [(r["a"], r["cycle"]) for r in rows]
        assert got == sorted(set(got))
        if run == "retry_k100_900s":  # regions of the run it retries, on that run's strings
            assert "strings" not in s and s["of"] == "picks_k100" and s["family"] == summary["picks_k100"]["family"]
            continue
        assert s["strings"] == len(fam)
        grid = [(a, c) for a in range(len(fam)) for c in cycles[::360]]
        assert set(got) <= set(grid)
        # the processes' shares of the grid (region j went to process w of n when j % n == w) do not overlap, and
        # each process went through its share in order
        assert all(sum(j % n == w for w, n in s["shares"]) <= 1 for j in range(len(grid)))
        for w, n in s["shares"]:
            share = [g for j, g in enumerate(grid) if j % n == w]
            assert [g for g in share if g in set(got)] == share[:len(set(got) & set(share))]
        assert set(got) <= {g for j, g in enumerate(grid) if any(j % n == w for w, n in s["shares"])}
        assert s["sweep"] == (got == grid)
    assert summary["picks_k100"]["sweep"] and summary["probe_k100"]["sweep"]


def test_the_retry_reruns_the_regions_out_of_time(runs, summary):
    """The sweep's regions that ran out of time, again with 900 seconds, fewest joins first."""
    first = {(r["a"], r["cycle"]): r for r in runs["picks_k100"]}
    order = sorted((r for r in runs["picks_k100"] if r["status"] == "time"),
                   key=lambda r: (r["joins"], r["a"], r["cycle"]))
    again = runs["retry_k100_900s"]
    done = {(r["a"], r["cycle"]) for r in again}
    assert [(r["a"], r["cycle"]) for r in order[:len(done)]] == sorted(done, key=lambda g: (first[g]["joins"], *g))
    for r in again:
        q = first[(r["a"], r["cycle"])]
        assert (r["first_seconds"], r["first_joins"]) == (q["seconds"], q["joins"])
        assert all(r[k] == q[k] for k in ("a_sha", "nodes", "budget", "forbidden"))
    s = summary["retry_k100_900s"]
    assert s["of"] == "picks_k100" and s["most_joins"] == max(r["first_joins"] for r in again)
    assert s["left"] == [{k: r[k] for k in ("a", "a_sha", "cycle", "joins")} for r in order[len(done):]]


def test_the_summary_counts_the_rows(runs, summary):
    for run, rows in runs.items():
        s = summary[run]
        assert s["regions"] == len(rows)
        assert s["by"] == dict(sorted(collections.Counter(r["by"] for r in rows).items()))
        assert s["status"] == dict(sorted(collections.Counter(r["status"] for r in rows).items()))
        assert s["found"] == sum(len(r["found"]) for r in rows) == 0
        assert s["seconds"] == pytest.approx(sum(r["seconds"] for r in rows), abs=0.1)
        assert s["median_seconds"] == pytest.approx(statistics.median(r["seconds"] for r in rows), abs=0.01)
        assert s["max_seconds"] == max(r["seconds"] for r in rows)
        assert s["max_steps"] == max(r["steps"] for r in rows)
        assert s["forbidden"] == sum(r["forbidden"] for r in rows) == 0
        assert s["status_by_cycle"] == {c: dict(sorted(collections.Counter(r["status"] for r in rows
                                                                           if r["cycle"] == c).items()))
                                        for c in sorted({r["cycle"] for r in rows})}
        if "time_rows" in s:
            assert s["time_rows"] == [{k: r[k] for k in ("a", "a_sha", "cycle", "nodes", "budget", "bound", "joins",
                                                         "seconds")} for r in rows if r["status"] == "time"]


def test_each_answer_agrees_with_its_bound(runs):
    for run, rows in runs.items():
        for r in rows:
            if r["by"] in BOUND_ALONE:
                assert r["proved"] and r["status"] == "none" and r["bound"] > r["budget"]
            else:
                assert r["by"] == "sat" and not r["proved"] and r["bound"] <= r["budget"] and r["joins"] > 0
            assert r["status"] in ("none", "time") and not r["found"]
            assert r["status"] != "time" or r["seconds"] >= LIMIT[run]
            # no stored class of 5,906 was met either: the start strings are far from all of them
            assert r["again"] == 0 and r["expressible"] == 0


def test_regions_met_by_two_runs_agree(runs, summary):
    by_region = collections.defaultdict(list)
    for run in ("probe_k100", "first_look_k100", "picks_k100"):
        for r in runs[run]:
            by_region[(r["a_sha"], r["cycle"])].append(r)
    fields = ("nodes", "budget", "bound", "steps", "proved", "by", "joins", "status", "found")
    met = []
    for (sha, c), rs in sorted(by_region.items()):
        if len(rs) > 1:
            same = all(all(x[k] == rs[0][k] for k in fields) for x in rs)
            assert same or any(x["status"] == "time" for x in rs)
            met.append(dict(a_sha=sha, cycle=c, runs=[x["run"] for x in rs], status=[x["status"] for x in rs],
                            seconds=[x["seconds"] for x in rs], same=same))
    assert met == summary["met_twice"] and met


def _again(r, keys, known):
    nb = region.neighbours(7)
    route = region.route_of(keys[r["family"]][r["a"]], 7)
    return sweep.one(route, sweep.region_of(r["cycle"], r["size"], nb), 5906, 900, known=set(known), most=20)


def test_regions_decided_again(runs, keys, known):
    rows = [r for r in runs["picks_k100"] if r["by"] == "lagrange"]
    # the region the bound settled in the fewest steps, and the one with the most steps below 100 (quick in plain
    # Python too)
    picks = [min(rows, key=lambda r: r["steps"]), max((r for r in rows if r["steps"] < 100), key=lambda r: r["steps"])]
    for r in picks:
        back = _again(r, keys, known)
        for k in ("status", "by", "bound", "steps", "budget", "nodes", "joins", "proved"):
            assert back[k] == r[k], (r["a"], r["cycle"], k)


def test_a_region_settled_by_sat_decided_again(runs, keys, known):
    """The SAT region with the fewest joins left, again: seconds with the compiled bound (minutes without)."""
    pytest.importorskip("numba")
    r = min((r for r in runs["picks_k100"] if r["by"] == "sat" and r["status"] == "none"), key=lambda r: r["joins"])
    back = _again(r, keys, known)
    for k in ("status", "by", "bound", "steps", "budget", "nodes", "joins", "proved", "found", "again"):
        assert back[k] == r[k], (r["a"], r["cycle"], k)
