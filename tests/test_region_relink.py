"""Tests of experiments/region_walk/region_relink.py and data/region_walk/relink_* (issue 199): path relinking."""
from __future__ import annotations

import collections
import gzip
import json
import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))

import region  # noqa: E402
import region_novel as novel  # noqa: E402
import region_relink as relink  # noqa: E402

DATA = ROOT / "data" / "region_walk"


@pytest.fixture(scope="module")
def keys():
    return relink.published()


@pytest.fixture(scope="module")
def pairs():
    return [json.loads(x) for x in gzip.open(DATA / "relink_pairs.jsonl.gz", "rt")]


@pytest.fixture(scope="module")
def runs():
    out = collections.defaultdict(list)
    for x in gzip.open(DATA / "relink.jsonl.gz", "rt"):
        r = json.loads(x)
        out[r["run"]].append(r)
    return out


@pytest.fixture(scope="module")
def summary():
    return {s["run"]: s for s in json.loads((DATA / "relink_summary.json").read_text())}


def test_the_starts_are_the_98_published_classes(keys):
    names = (ROOT / "data" / "cross_finish" / "strings_5905_reached.txt").read_text().split()
    assert len(keys) == 98 and sorted(relink.sha(k) for k in keys) == sorted(names)
    assert all(novel.canon(k) == k and len(k) == 5905 for k in keys)
    # every order of first occurrences spells its own string, so forbidding it at the start hides nothing else
    for k in keys[::7]:
        for u in (k, k[::-1]):
            assert region.string_of(region.route_of(u, 7)) == u


def test_the_greedy_cover_touches_every_step():
    rng = random.Random(3)
    route = region.route_of(region.greedy(5, rng), 5)
    for _ in range(20):
        steps = [(route[i], route[i + 1]) for i in sorted(rng.sample(range(len(route) - 1), 15))]
        cover = relink.greedy_cover(steps)
        assert len(set(cover)) == len(cover) <= len(steps)
        assert all(region.one_cycle(p) in cover or region.one_cycle(q) in cover for p, q in steps)


def test_the_distances_follow_the_structures(keys, pairs):
    # issue 77: the 98 classes form 8 structures (the same walked 2-cycles); within one, pairs are 1 to 6 1-cycles apart
    struct = relink.structures(keys)
    assert sorted(collections.Counter(struct).values()) == [4, 4, 10, 10, 10, 10, 25, 25]
    for size, a, b, _, _ in relink.jobs(pairs, 200):
        assert (struct[a] == struct[b]) == (size <= 6)


def test_jobs_take_each_pair_once_from_the_end_with_the_smaller_cover():
    rows = [dict(a=0, pairs=[dict(b=1, cover=["x", "y"], broken=3), dict(b=2, cover=["z"], broken=1)]),
            dict(a=1, pairs=[dict(b=0, cover=["w"], broken=2), dict(b=2, cover=["u", "v", "t"], broken=5)]),
            dict(a=2, pairs=[dict(b=0, cover=["s"], broken=1), dict(b=1, cover=["r", "q", "p"], broken=4)])]
    got = relink.jobs(rows, 2)
    assert [(c[1], c[2]) for c in got] == [(0, 2), (1, 0)]
    assert [(c[1], c[2]) for c in relink.jobs(rows, 3)] == [(0, 2), (1, 0), (1, 2)]


def test_the_pairs_file_replays_for_two_starts(keys, pairs):
    assert sorted(r["a"] for r in pairs) == list(range(98))
    assert all(len(r["pairs"]) == 97 and r["a_sha"] == relink.sha(keys[r["a"]]) for r in pairs)
    P = novel.Perms(7)
    by_a = {r["a"]: r for r in pairs}
    for a in (0, 61):
        assert relink.pairs_of(a, keys, P) == by_a[a]["pairs"]
    # `renamings` counts every renaming and direction within reach, also those met before the best one
    seen = collections.Counter(keys.index(novel.canon(lab))
                               for _, lab in novel.near(relink.R.route_of(keys[0], 7), keys[1:], P, relink.LIMIT))
    assert dict(seen) == {p["b"]: p["renamings"] for p in by_a[0]["pairs"]}


def test_the_runs_agree_with_the_summary_and_the_pairs(keys, pairs, runs, summary):
    assert set(runs) == set(summary) == {"k40", "control_k40", "sample_41_62", "probe_63_90"}
    # the sample holds the closest pair for every two structures whose pairs need 41 to 62 1-cycles
    struct = relink.structures(keys)
    sampled = [tuple(sorted(p)) for p in summary["sample_41_62"]["structures"]]
    band = {tuple(sorted((struct[c[1]], struct[c[2]]))) for c in relink.jobs(pairs, 62) if c[0] > 40}
    assert len(sampled) == len(set(sampled)) == len(band) == 8 and set(sampled) == band
    for name, rs in runs.items():
        s = summary[name]
        if s["kind"] == "all":
            want = relink.jobs(pairs, s["max_cover"])
        elif s["kind"] == "control":
            want = relink.jobs(pairs, s["max_cover"])[::s["step"]]
        else:
            struct = relink.structures(keys)
            want = relink.chosen(pairs, s["lo"], s["hi"], struct)[:s.get("count")]
            assert [[c[1], c[2]] for c in want] == s["chosen"]
            assert [[struct[c[1]], struct[c[2]]] for c in want] == s["structures"]
        by_pair = {(c[1], c[2]): c for c in want}
        assert len(rs) == s["pairs"] == s["expected"] == len(by_pair) == len({(r["a"], r["b"]) for r in rs})
        for r in rs:
            c = by_pair[(r["a"], r["b"])]
            assert (r["cover"], r["region"], r["broken"]) == (c[0], sorted(c[3]), c[4])
            assert (r["a_sha"], r["b_sha"]) == (relink.sha(keys[r["a"]]), relink.sha(keys[r["b"]]))
        assert s["status"] == dict(collections.Counter(r["status"] for r in rs))
        assert s["found"] == sum(len(r["found"]) for r in rs) and s["again"] == sum(r["again"] for r in rs)
        assert s["forbidden_max"] == max(r["forbidden"] for r in rs)
        assert s["covers"] == {str(c): v for c, v in sorted(collections.Counter(r["cover"] for r in rs).items())}
        if s["kind"] == "control":
            assert s["came_back"] == sum(r["came_back"] for r in rs) == len(rs)


def test_no_published_class_and_nothing_else_came_back(keys, runs):
    names = {relink.sha(k) for k in keys}
    assert all(r["status"] == "none" and r["found"] == [] for r in runs["k40"])
    for r in runs["control_k40"]:
        assert r["came_back"] and {f["key"] for f in r["found"]} == {keys[r["b"]]}
    for name in ("sample_41_62", "probe_63_90"):
        for r in runs[name]:
            assert not {relink.sha(f["key"]) for f in r["found"]} & names


def test_a_few_regions_replay(keys, runs):
    rs = sorted(runs["k40"], key=lambda r: (r["cover"], r["a"], r["b"]))
    picks = [rs[0], next(r for r in rs if r["cover"] == 5), next(r for r in rs if r["cover"] == 25)]
    controls = sorted(runs["control_k40"], key=lambda r: r["cover"])[:1]
    P = novel.Perms(7)
    for r in picks + controls:
        route = region.route_of(keys[r["a"]], 7)
        cand = novel.near(route, keys, P, 14 * r["cover"])
        got = relink.relink(route, cand, keys, r["b"], r["region"], 120, hide="came_back" in r)
        for k in ("region", "nodes", "forbidden", "expressible", "again", "status"):
            assert got[k] == r[k], k
        assert [f["key"] for f in got["found"]] == [f["key"] for f in r["found"]]
