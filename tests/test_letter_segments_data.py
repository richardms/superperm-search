"""The data of issue 235 (docs/letter_segments.md): the bound of every letter-order segment of the first published
class at 5,904 (`letter_segments.py bound`), and SAT on the open segments closest to the budget (`solve`)."""
import collections
import gzip
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "letter_segments"
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))


def lines():
    with gzip.open(DATA / "letter_segments_runs.jsonl.gz", "rt") as fh:
        return [json.loads(x) for x in fh]


def runs():
    rows = lines()
    assert {r["run"] for r in rows} == {"bound", "sat_900"}
    return [r for r in rows if r["run"] == "bound"], [r for r in rows if r["run"] == "sat_900"]


def summary():
    return json.loads((DATA / "letter_segments_summary.json").read_text())


def better(r):
    two = r.get("two") or {}
    return max(r["bound"], two["bound"]) if two.get("bound") is not None else r["bound"]


def proved(r):
    return r["proved"] or bool((r.get("two") or {}).get("proved"))


def test_every_segment_once_with_the_same_settings():
    pytest.importorskip("pysat")  # the region model
    import letter_segments as LSG
    import region_relink as RL
    cycles = sorted(LSG.R.neighbours(7))
    segs = [(S, o) for S in LSG.letter_sets(7, 4) for o in LSG.segments(set(S), cycles)]
    bound, sat = runs()
    assert [(r["S"], r["order"]) for r in bound] == segs and len(set(segs)) == 210
    keys = [(r["S"], r["order"]) for r in sat]
    assert len(keys) == len(set(keys)) and set(keys) <= set(segs)
    sha = RL.sha(RL.published()[0])
    assert all((r["a"], r["a_sha"], r["target"], r["k"], r["two_within"], r["cycles"]) == (0, sha, 5904, 4, 3.0, 120)
               for r in bound)
    assert all((r["a"], r["a_sha"], r["target"], r["k"], r["seconds_limit"], r["card"], r["cycles"]) ==
               (0, sha, 5904, 4, 900.0, "kmtotalizer", 120) for r in sat)


def test_every_answer_agrees_with_its_bound():
    bound, sat = runs()
    for r in bound:
        assert r["proved"] == (r["by"] is not None)
        if r["by"] == "joins":
            assert r["budget"] < r["nodes"] - 1
        elif r["by"] is not None:
            assert r["bound"] >= r["budget"]
        else:
            assert r["bound"] <= r["budget"]
        two = r.get("two")
        assert (two is not None) == (not r["proved"] and r["budget"] - r["bound"] < 3)
        if two:  # the same model, a bound with more node sets
            assert (two["nodes"], two["budget"], two["own"], two["joins"]) == (r["nodes"], r["budget"], r["own"],
                                                                                r["joins"])
            assert two["proved"] == (two["by"] is not None)
    at = {(r["S"], r["order"]): r for r in bound}
    for r in sat:
        b = at[(r["S"], r["order"])]
        assert not proved(b) and b["budget"] - better(b) < 2.0  # SAT only where the bounds left the segment open
        assert (r["nodes"], r["budget"], r["kept"]) == (b["nodes"], b["budget"], b["kept"])
        assert abs(r["bound"] - b["bound"]) < 1e-5 and r["by"] == "sat"
        assert r["status"] in ("none", "time") and not r["found"]
        assert r["status"] != "time" or r["seconds"] >= 900
        assert r["forbidden"] == 0 and r["again"] == 0
    # and every open segment within 2 letters had its SAT run
    assert {(r["S"], r["order"]) for r in sat} == {k for k, b in at.items()
                                                    if not proved(b) and b["budget"] - better(b) < 2.0}


def test_the_summary_counts_the_lines():
    pytest.importorskip("pysat")
    import hops as H
    import region_relink as RL
    S = summary()
    bound, sat = runs()
    done = {(r["S"], r["order"]) for r in bound if proved(r)}
    assert (S["bound"]["segments"], S["bound"]["proved"], S["bound"]["open"]) == (210, len(done), 210 - len(done))
    for holds, g in ((True, S["bound"]["holds_7"]), (False, S["bound"]["without_7"])):
        rr = [r for r in bound if ("7" in r["S"]) == holds]
        assert (g["segments"], g["proved"]) == (len(rr), sum(1 for r in rr if proved(r)))
        assert g["kept"] == [min(r["kept"] for r in rr), max(r["kept"] for r in rr)]
    assert S["bound"]["two"] == dict(segments=sum(1 for r in bound if r.get("two")),
                                     proved=sum(1 for r in bound if (r.get("two") or {}).get("proved")),
                                     higher=sum(1 for r in bound if r.get("two") and r["two"]["bound"] > r["bound"]))
    assert S["sat"]["segments"] == S["sat"]["chosen"] == len(sat) and S["sat"]["complete"]
    assert S["sat"]["status"] == dict(sorted(collections.Counter(r["status"] for r in sat).items()))
    assert S["sat"]["found"] == 0
    decided = done | {(r["S"], r["order"]) for r in sat if r["status"] == "none"}
    assert (S["decided"]["segments"], S["decided"]["open"]) == (len(decided), 210 - len(decided))
    assert S["decided"]["holds_7"] == sum(1 for k in decided if "7" in k[0])
    s = RL.published()[0]
    assert S["string"]["hops"] == H.hop_counts(s, 7) and S["string"]["never_hops"] == H.never_hopping(s, 7) == ["5"]


def _route_and_cycles():
    import letter_segments as LSG
    import region_relink as RL
    return LSG.R.route_of(RL.published()[0], 7), sorted(LSG.R.neighbours(7))


def test_two_segments_bounded_again():
    """The quickest proved segment and the quickest open one: the same model and the same bound."""
    pytest.importorskip("numba")
    pytest.importorskip("pysat")
    import letter_segments as LSG
    route, cycles = _route_and_cycles()
    bound, _ = runs()
    for want in (True, False):
        r = min((r for r in bound if r["proved"] == want), key=lambda r: r["seconds"])
        got = LSG.bound(route, LSG.segments(set(r["S"]), cycles)[r["order"]], 5904)
        assert {k: got[k] for k in ("nodes", "budget", "own", "joins", "by", "proved")} == {
            k: r[k] for k in ("nodes", "budget", "own", "joins", "by", "proved")}
        assert abs(got["bound"] - r["bound"]) < 1e-4


def test_a_segment_settled_by_sat_again():
    """The quickest "none" by SAT, again with the default encoding: the answer does not depend on it."""
    pytest.importorskip("numba")
    pytest.importorskip("pysat")
    import lagrange_sweep as LS
    import letter_segments as LSG
    route, cycles = _route_and_cycles()
    _, sat = runs()
    r = min((r for r in sat if r["status"] == "none"), key=lambda r: r["seconds"])
    got = LS.one(route, LSG.segments(set(r["S"]), cycles)[r["order"]], 5904, 600)
    assert (got["status"], got["by"], got["found"]) == ("none", "sat", [])
    assert abs(got["bound"] - r["bound"]) < 1e-4
