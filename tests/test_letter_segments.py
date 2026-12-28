"""Tests of the letter-order segments of issue 235 (experiments/region_walk/letter_segments.py): how they cut the
1-cycles and 2-cycles, the bound against the region model of lagrange_sweep.py, and the command line."""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))

import letter_segments as LSG  # noqa: E402

R, LS, FR, RL = LSG.R, LSG.LS, LSG.FR, LSG.RL
CONTROL = ROOT / "data" / "region_control"


def test_segments_cut_the_1_cycles_evenly_and_keep_the_2_cycles_of_other_letters_whole():
    """For every set S of k letters the (k - 1)! cyclic orders cut the 1-cycles into equal segments, and the 1-cycles
    of a 2-cycle (`region.two_cycle`: its first letter x moves round the ring of the others) share a segment exactly
    when x is not in S.  At seven symbols and k = 4: 35 sets, 210 segments of 120, 360 of 840 2-cycles whole."""
    for n, k in ((5, 3), (6, 4), (7, 4)):
        cycles = sorted(R.neighbours(n))
        members = {}
        for t in itertools.permutations(LSG.SYM[:n]):
            p = "".join(t)
            members.setdefault(R.two_cycle(p), set()).add(R.one_cycle(p))
        sets = LSG.letter_sets(n, k)
        assert len(sets) == math.comb(n, k)
        for S in sets:
            seg = LSG.segments(set(S), cycles)
            assert len(seg) == math.factorial(k - 1)
            assert {len(v) for v in seg.values()} == {len(cycles) // math.factorial(k - 1)}
            assert set().union(*seg.values()) == set(cycles)
            where = {c: o for o, v in seg.items() for c in v}
            assert all(LSG.order(p, set(S)) == where[R.one_cycle(p)]
                       for p in ("".join(t) for t in itertools.permutations(LSG.SYM[:n])))
            for (x, _), cs in members.items():
                assert (len({where[c] for c in cs}) == 1) == (x not in S)
            if (n, k) == (7, 4):
                assert sum(len({where[c] for c in cs}) == 1 for cs in members.values()) == 360
    assert len(LSG.letter_sets(7, 4)) * math.factorial(3) == 210


def test_the_bound_is_the_region_models_on_segments_of_the_record():
    """Two segments of published class 0 at 5,904 that the bound settles in seconds: `bound` gives the numbers of
    the region model of `lagrange_sweep.one` (nodes, budget, bound, steps)."""
    pytest.importorskip("numba")  # the compiled bound; the plain one gives the same numbers, slowly
    s = RL.published()[0]
    route = R.route_of(s, 7)
    seg = LSG.segments(set("1367"), sorted(R.neighbours(7)))
    for o in list(seg)[:2]:
        mine = LSG.bound(route, seg[o], 5904)
        theirs = LS.one(route, seg[o], 5904, 60)
        assert mine["proved"] and mine["by"] == theirs["by"] == "lagrange" and theirs["status"] == "none"
        assert (mine["nodes"], mine["budget"], mine["steps"]) == (theirs["nodes"], theirs["budget"], theirs["steps"])
        assert mine["bound"] == pytest.approx(theirs["bound"], abs=1e-6) and mine["own"] == mine["budget"] + 1


def test_the_command_line_and_the_bound_against_sat_at_five_symbols(tmp_path):
    """Every segment (sets of 3 letters, 12 of the 24 1-cycles) of three strings of 154 at five symbols, at 153: one
    line a segment, written once, other settings refused.  Wherever the bound proves a segment, SAT finds nothing
    in it; in the two segments where SAT finds strings of 153 (measured: both in the third string, the bound 3.03
    and 2.18 letters below the budget), the bound proves nothing.  `solve` takes the segments named."""
    pytest.importorskip("numba")
    strings = (CONTROL / "near_n5_154.txt").read_text().split()[:3]
    f = tmp_path / "s154.txt"
    f.write_text("".join(x + "\n" for x in strings))
    keys = FR.family(f)
    cycles = sorted(R.neighbours(5))
    rows = {}
    for a in range(len(keys)):
        out = tmp_path / f"b{a}.jsonl"
        LSG.main(["bound", str(f), str(a), "153", str(out), "--k", "3"])
        got = [json.loads(x) for x in open(out)]
        assert [(r["S"], r["order"]) for r in got] == [(S, o) for S in LSG.letter_sets(5, 3)
                                                        for o in LSG.segments(set(S), cycles)]
        assert all(r["cycles"] == 12 and r["a_sha"] == RL.sha(keys[a]) and r["target"] == 153 for r in got)
        LSG.main(["bound", str(f), str(a), "153", str(out), "--k", "3"])  # resumes: nothing new
        assert sum(1 for _ in open(out)) == len(got)
        rows.update({(a, r["S"], r["order"]): r for r in got})
    with pytest.raises(SystemExit):
        LSG.main(["bound", str(f), "0", "152", str(tmp_path / "b0.jsonl"), "--k", "3"])
    proved = [k for k, r in rows.items() if r["proved"]]
    assert len(proved) == 11 and all(rows[k]["by"] == "lagrange" for k in proved)  # measured: 11 of the 60
    for a, S, o in proved + [(2, "235", "235"), (2, "245", "254")]:
        route = R.route_of(keys[a], 5)
        sat = LS.one(route, LSG.segments(set(S), cycles)[o], 153, 60)
        if rows[(a, S, o)]["proved"]:
            assert sat["status"] == "none" and sat["by"] == "lagrange"
        else:
            assert sat["status"] == "found" and all(len(w) <= 153 for w in sat["found"])
            assert all(len({w[i:i + 5] for i in range(len(w) - 4) if len(set(w[i:i + 5])) == 5}) == 120
                       for w in sat["found"])
    out = tmp_path / "solve.jsonl"
    LSG.main(["solve", str(f), "0", "153", "30", str(out), "--k", "3", "--only", "123:123,345:345"])
    got = [json.loads(x) for x in open(out)]
    assert [(r["S"], r["order"]) for r in got] == [("123", "123"), ("345", "345")]
    assert all(r["status"] == "none" and r["seconds_limit"] == 30 for r in got)
