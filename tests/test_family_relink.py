"""Tests of experiments/region_walk/family_relink.py and data/region_walk/egan_* (issue 202): relinking inside Egan's
family of 5,906."""
from __future__ import annotations

import collections
import gzip
import json
import lzma
import re
import sys
import zipfile
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))

import family_relink as fam  # noqa: E402
import region  # noqa: E402
import region_novel as novel  # noqa: E402

DATA = ROOT / "data" / "region_walk"
EGAN = ROOT / "data" / "known" / "egan_7_5906_all83.txt"
OUTS = {DATA / x for x in ("egan_pairs.jsonl.gz", "egan_relink.jsonl.gz", "egan_relink_summary.json",
                           "egan_new_5906.txt")}


@pytest.fixture(scope="module")
def keys():
    return fam.family(EGAN)


@pytest.fixture(scope="module")
def pub():
    return fam.RL.published()


@pytest.fixture(scope="module")
def pairs():
    return [json.loads(x) for x in gzip.open(DATA / "egan_pairs.jsonl.gz", "rt")]


@pytest.fixture(scope="module")
def runs():
    out = collections.defaultdict(list)
    for x in gzip.open(DATA / "egan_relink.jsonl.gz", "rt"):
        r = json.loads(x)
        out[r["run"]].append(r)
    return out


@pytest.fixture(scope="module")
def summary():
    return {s["run"]: s for s in json.loads((DATA / "egan_relink_summary.json").read_text())}


def test_the_family_is_egans_83_strings(keys):
    words = [x for x in EGAN.read_text().split() if x]
    assert len(words) == len(keys) == 83 and {novel.canon(w) for w in words} == set(keys)
    assert all(len(k) == 5906 and novel.canon(k) == k for k in keys)
    for k in keys[::20]:
        assert len(set(region.route_of(k, 7))) == 5040


def test_no_published_string_lies_within_reach_of_the_family(pairs, keys):
    assert sorted(r["a"] for r in pairs) == list(range(83))
    assert all(r["a_sha"] == fam.RL.sha(keys[r["a"]]) for r in pairs)
    assert all(r["published"] == [] for r in pairs)
    # distances are symmetric up to the greedy cover: a pair within reach is listed from both ends
    within = {(r["a"], p["b"]) for r in pairs for p in r["family"]}
    assert all((b, a) in within for a, b in within)


def test_the_distances_replay_for_one_start(pairs, keys, pub):
    by_a = {r["a"]: r for r in pairs}
    P = novel.Perms(7)
    got = fam.pairs_of(4, keys, pub, P)
    assert got["family"] == by_a[4]["family"] and got["published"] == by_a[4]["published"] == []
    # `renamings` counts every renaming and direction within reach, also those met before the best one
    others = keys[:4] + keys[5:]
    seen = collections.Counter(keys.index(novel.canon(lab))
                               for _, lab in novel.near(region.route_of(keys[4], 7), others, P, fam.RL.LIMIT))
    assert dict(seen) == {p["b"]: p["renamings"] for p in by_a[4]["family"]}


def test_the_runs_agree_with_the_summary_and_the_pairs(pairs, keys, runs, summary):
    rows = [dict(a=r["a"], pairs=r["family"]) for r in pairs]
    assert set(runs) == {"egan_5905", "egan_5906", "egan_control"} <= set(summary)
    for name, rs in runs.items():
        s = summary[name]
        want = fam.RL.jobs(rows, s["max_cover"])[::s.get("step", 1)]
        by_pair = {(c[1], c[2]): c for c in want}
        assert len(rs) == s["pairs"] == s["expected"] == len(by_pair) == len({(r["a"], r["b"]) for r in rs})
        for r in rs:
            c = by_pair[(r["a"], r["b"])]
            assert (r["cover"], r["region"], r["broken"]) == (c[0], sorted(c[3]), c[4])
            assert (r["target"], r["hide"]) == (s["target"], s["hide"])
        assert s["status"] == dict(collections.Counter(r["status"] for r in rs))
        assert s["found"] == sum(len(r["found"]) for r in rs) and s["again"] == sum(r["again"] for r in rs)
    assert summary["egan_5905"]["found"] == 0 and set(summary["egan_5905"]["status"]) <= {"none", "time"}
    assert summary["egan_control"]["came_back"] == summary["egan_control"]["pairs"]


def test_every_string_found_is_a_superpermutation_and_new(keys, pub, runs, summary):
    names = {fam.RL.sha(k) for k in keys} | {fam.RL.sha(k) for k in pub}
    for r in runs["egan_5906"]:
        for f in r["found"]:
            assert f["length"] == 5906 and len(set(region.route_of(f["string"], 7))) == 5040
            assert novel.canon(f["string"]) == f["key"] and fam.RL.sha(f["key"]) not in names
    for r in runs["egan_control"]:
        assert keys[r["b"]] in {f["key"] for f in r["found"]}
    path = DATA / "egan_new_5906.txt"
    new = [x for x in path.read_text().split() if x] if path.exists() else []
    found = {f["key"] for r in runs["egan_5906"] for f in r["found"]}
    assert {novel.canon(x) for x in new} <= found and len(new) == summary["new_5906"]["new"]
    assert summary["new_5906"]["found_classes"] == len(found)


def test_a_few_regions_replay(keys, pub, runs):
    P = novel.Perms(7)
    picks = [sorted(runs[name], key=lambda r: (r["cover"], r["a"], r["b"]))[0]
             for name in ("egan_5905", "egan_5906", "egan_control")]
    for r in picks:
        route = region.route_of(keys[r["a"]], 7)
        cand = novel.near(route, pub + (keys if r["target"] >= 5906 else []), P, 14 * r["cover"])
        got = fam.relink(route, cand, keys, pub, r["b"], r["region"], r["target"], 120, 50 if not r["hide"] else 200,
                         r["hide"])
        for k in ("region", "nodes", "forbidden", "expressible", "again", "status"):
            assert got[k] == r[k], k
        assert [f["key"] for f in got["found"]] == [f["key"] for f in r["found"]]


def stored(length, paths):
    """Canonical forms of every word of `length` digits 1-7 written out in these files (gzip unpacked)."""
    pat = re.compile("(?<![1-9])[1-7]{%d}(?![1-9])" % length)
    keys = set()
    for path in paths:
        op = gzip.open if path.suffix == ".gz" else open
        with op(path, "rt") as fh:
            for line in fh:
                keys.update(novel.canon(w) for w in pat.findall(line))
    return keys


def named_in_data(names):
    """Which of these short names a file of data/ holds, other than this run's own files (gzip, xz, npz unpacked)."""
    seen = set()
    for p in sorted((ROOT / "data").rglob("*")):
        if not p.is_file() or p in OUTS:
            continue
        raw = [p.read_bytes()]
        if p.suffix == ".gz":
            raw = [gzip.decompress(raw[0])]
        elif p.suffix == ".xz":
            raw = [lzma.decompress(raw[0])]
        elif p.suffix == ".npz":
            with zipfile.ZipFile(p) as z:
                raw = [z.read(m) for m in z.namelist()]
        seen |= {n for n in names for b in raw if n.encode() in b or n.encode("utf-32-le") in b}
    return seen


def test_every_class_of_5906_found_is_checked_against_the_data(keys, runs, summary):
    found = {f["key"] for r in runs["egan_5906"] for f in r["found"]}
    found |= {f["key"] for r in runs["egan_control"] for f in r["found"] if f["key"] != keys[r["b"]]}
    every = [p for p in (ROOT / "data").rglob("*")
             if p.is_file() and p not in OUTS and p.suffix in (".txt", ".jsonl", ".json", ".gz", ".md")]
    by_string = found & stored(5906, every)
    by_name = named_in_data({fam.RL.sha(k) for k in found})
    s = summary["new_5906"]
    assert (s["found_classes"], s["stored_by_string"], s["stored_by_name"]) == (len(found), len(by_string),
                                                                                  len(by_name))
    fresh = {k for k in found if k not in by_string and fam.RL.sha(k) not in by_name}
    path = DATA / "egan_new_5906.txt"
    listed = {novel.canon(x) for x in path.read_text().split()} if path.exists() else set()
    assert fresh == listed and s["new"] == len(fresh) and s["names"] == sorted(fam.RL.sha(k) for k in fresh)
