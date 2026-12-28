"""Data of issue 251 (docs/third_hop.md): region re-solves in which one of the never-hopping symbols of a string of
5,906 in the middle (five of seven never hop in them) must hop, `experiments/never_hop/forced_hop.py --any`.

The rows are in `data/third_hop/third_hop_runs.jsonl.gz` (one line a region, with a field `run`), the counts and a
census of the other data files in `third_hop_summary.json`.  The tool writes the first 16 hex digits of the sha256 of
the start in each row; those are names of strings other notes store, so the packed rows name their start by place
instead (the run's `starts` in the summary: a data file and the line of its string).
"""
from __future__ import annotations

import collections
import gzip
import hashlib
import json
import lzma
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")
pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parent.parent
for sub in ("price_walk", "region_walk", "region_control", "never_hop"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import forced_hop as F  # noqa: E402
import hops as H  # noqa: E402
import lagrange_sweep as LS  # noqa: E402
import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402

DATA = ROOT / "data" / "third_hop"
NB = R.neighbours(7)
CYCLES = sorted(NB)


def sha(k: str) -> str:
    return hashlib.sha256(k.encode()).hexdigest()[:16]


def line_of(ref: dict) -> str:
    return [x for x in lzma.open(ROOT / ref["data"], "rt").read().split("\n") if x][ref["line"]]


@pytest.fixture(scope="module")
def data():
    summary = json.loads((DATA / "third_hop_summary.json").read_text())
    runs = collections.defaultdict(list)
    for line in gzip.open(DATA / "third_hop_runs.jsonl.gz", "rt"):
        r = json.loads(line)
        runs[r["run"]].append(r)
    starts = {run: [line_of(ref) for ref in s["starts"]] for run, s in summary["runs"].items() if "starts" in s}
    new_file = DATA / "new_strings.txt.xz"
    new = [x for x in lzma.open(new_file, "rt").read().split("\n") if x] if new_file.exists() else []
    return dict(runs), summary, starts, new


def test_the_starts_are_the_strings_of_5906_in_the_middle(data):
    runs, summary, starts, _ = data
    assert set(runs) == set(summary["runs"])
    for run, keys in starts.items():
        s = summary["runs"][run]
        if s["mode"] == "around":  # numbered as family_relink.family
            assert keys == sorted(keys, key=lambda k: hashlib.sha256(k.encode()).hexdigest())
        for k, z, hops in zip(keys, s["z"], s["start_hops"]):
            route = R.route_of(k, 7)
            assert N.canon(k) == k and R.string_of(route) == k and len(k) == 5906
            assert 635 <= 720 - 5 * PW.counts(route)["X"] <= 650
            assert z == "".join(H.never_hopping(k, 7)) and len(z) == 5 and hops == H.hop_counts(k, 7)


def test_every_region_once(data):
    runs, summary, _, _ = data
    for run, rows in runs.items():
        s = summary["runs"][run]
        if s["mode"] == "retry":
            continue
        got = [(r["a"], r["cycle"]) for r in rows]
        if s["mode"] == "sweep" and s["target"] == 5906:
            want = [(0, c) for c in CYCLES]
        elif s["mode"] == "sweep":
            want = [(0, c) for i, c in enumerate(CYCLES) if i % 90 in (0, 30, 60)]
        else:
            want = [(a, c) for a in range(len(s["starts"])) for c in CYCLES[::s["every"]]]
        assert sorted(got) == sorted(want), run
        for r in rows:
            assert (r["z"], r["size"], r["target"], r["seed"], r["card"]) == (s["z"][r["a"]], s["size"], s["target"],
                                                                              1, "kmtotalizer")
            assert r["status"] in ("none", "time", "found") and "start" not in r and "a_sha" not in r


def test_the_summary_counts(data):
    runs, summary, _, _ = data
    for run, rows in runs.items():
        s = summary["runs"][run]
        assert s["regions"] == len(rows) and s["status"] == dict(collections.Counter(r["status"] for r in rows))
        if s["mode"] == "retry":
            continue
        assert s["by"] == dict(collections.Counter(r["by"] for r in rows))
        assert s["most_joins_none"] == max(r["joins"] or 0 for r in rows if r["status"] == "none")
    assert summary["found"] == sum(r["status"] == "found" for rows in runs.values() for r in rows)


def test_no_region_lets_a_third_symbol_hop_at_5906(data):
    """At 5,906, the strings' own length, no region of 100 that SAT decided holds a string in which one of the five
    never-hopping symbols hops (joins of at most four letters, the pieces outside the region kept)."""
    runs, summary, _, _ = data
    for run, rows in runs.items():
        if rows[0]["target"] == 5906:
            assert all(r["status"] in ("none", "time") and r.get("found") is None for r in rows), run
            assert all(r["by"] == "sat" for r in rows if r["status"] == "none")  # the bound cannot rule out: own fits


def test_found_strings(data):
    runs, summary, starts, new = data
    classes = {}
    for run, rows in runs.items():
        s = summary["runs"][run]
        for r in rows:
            if r["status"] != "found":
                assert "found" not in r and "found_key" not in r
                continue
            start = starts[run][r["a"]]
            if "found" not in r:  # stored in another data file: check it is there
                key, path = r["found_key"], ROOT / r["found_stored_in"]
                ks = {N.canon(w) for t in SS.texts(path) for w in re.findall(r"(?<![0-9])[1-7]{5905,5912}(?![0-9])", t)}
                assert any(hashlib.sha256((k + "|251").encode()).hexdigest()[:16] == key for k in ks), run
                continue
            t = r["found"]
            free = LS.region_of(r["cycle"], s["size"], NB, 1)
            assert N.is_superpermutation(t, 7) and len(t) <= s["target"]
            assert r["hops"] == H.hop_counts(t, 7) and any(r["hops"][H.SYMBOLS.index(c)] > 0 for c in r["z"])
            route = R.route_of(start, 7)
            assert all(R.string_of(p) in t for p in R.pieces(route, free) if R.one_cycle(p[0]) not in free)
            assert r["name"] == sha(N.canon(t))
            classes.setdefault(N.canon(t), r)
    assert new == sorted(classes, key=lambda k: (len(k), sha(k)))
    assert [x["name"] for x in summary["new"]] == [sha(k) for k in new]
    for x, k in zip(summary["new"], new):
        c = PW.counts(R.route_of(k, 7))
        assert (x["length"], x["M"], x["X"], x["Y"]) == (len(k), 720 - 5 * c["X"], c["X"], c["Y"])
        assert x["never"] == H.never_hopping(k, 7) and x["hops"] == H.hop_counts(k, 7)


def test_some_regions_decided_again(data):
    """The quickest region of each run that SAT answered "none" in, decided again: the same model and answer."""
    runs, _, starts, _ = data
    for run, rows in runs.items():
        if run not in starts:
            continue
        quick = sorted((r for r in rows if r["status"] == "none"), key=lambda r: r["seconds"])[:1]
        for r in quick:
            again = F.one(R.route_of(starts[run][r["a"]], 7), LS.region_of(r["cycle"], r["size"], NB, 1), r["z"],
                          r["target"], 300, r["card"])
            for k in ("nodes", "budget", "own", "hop_joins", "bound", "joins", "hop_kept", "by", "status"):
                assert again[k] == r[k], (run, r["a"], r["cycle"], k)


def test_the_census_of_hopping_symbols(data):
    """Over the data files the summary lists: exactly, when they are all here unchanged; otherwise as bounds.  No
    stored string of 5,906 has three or four hopping symbols; those of the middle have two."""
    _, summary, _, _ = data
    C = summary["census"]
    pat = re.compile("(?<![0-9])[1-7]{5905,5912}(?![0-9])")
    got, complete = set(), True
    for s in C["sources"]:
        p = ROOT / s["path"]
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != s["sha256"]:
            complete = False
            continue
        ks = {N.canon(w) for t in SS.texts(p) for w in pat.findall(t)}
        ks = {k for k in ks if len(set(k)) == 7 and N.is_superpermutation(k, 7)}
        assert len(ks) == s["classes"], s["path"]
        got |= ks
    mine = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for k in got:
        hop = 7 - len(H.never_hopping(k, 7))
        m = 720 - 5 * PW.counts(R.route_of(k, 7))["X"]
        mine[str(len(k))]["hopping"][str(hop)] += 1
        mine[str(len(k))]["M_by_25"][str(m // 25 * 25)] += 1
    for L, d in mine.items():
        for part in ("hopping", "M_by_25"):
            want = C["by_length"][L][part]
            if complete:
                assert dict(d[part]) == want, (L, part)
            else:
                assert all(d[part][b] <= want.get(b, 0) for b in d[part]), (L, part)
    h5906 = C["by_length"]["5906"]["hopping"]
    assert "3" not in h5906 and "4" not in h5906 and h5906["2"] >= 35
    if complete:
        assert len(got) == C["classes"]


def test_the_regions_out_of_time_tried_again(data):
    """Every region of the sweep at 5,906 that ran out of time, tried again with 300 seconds: the same model."""
    runs, summary, _, _ = data
    if "retry_m635_k100_5906" not in runs:
        pytest.skip("no retries were run")
    late = {r["cycle"]: r for r in runs["m635_k100_5906"] if r["status"] == "time"}
    again = runs["retry_m635_k100_5906"]
    assert sorted(r["cycle"] for r in again) == sorted(late)
    for r in again:
        first = late[r["cycle"]]
        for k in ("z", "size", "target", "seed", "card", "nodes", "budget", "own", "hop_joins"):
            assert r[k] == first[k], (r["cycle"], k)
        assert r["status"] in ("none", "time") and r["seconds_limit"] == 300 and r["first_seconds"] == first["seconds"]
    s = summary["runs"]["retry_m635_k100_5906"]
    assert s["of"] == "m635_k100_5906" and s["regions"] == len(again)
