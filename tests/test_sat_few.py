"""Tests of the loop-limit finisher and the least-hops census (issue 138)."""
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")
pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))
import least_hops  # noqa: E402
import sat_few  # noqa: E402

# open for any finish after 60 s in issue 109's pass on 36 and 37 rows, dead at once with at most 1 or 2 loops
QUICK = "6646664664666466646446646646664664666"
# the hard 37-row main path of issue 138: 104 loops in any finish, so the pigeonhole cap is 14 (Codex)
HARD = "3666636664666466466646646664664666466"


def shortest_known() -> dict:
    rows = [json.loads(x) for x in open(ROOT / "data" / "never_hop" / "known_5905_paths.jsonl")]
    return min((d for d in rows if "route" in d), key=lambda d: (d["rows"], d["route"]))


def test_known_path_with_its_never_hopper_barred_works():
    d = shortest_known()
    z = d["never_hop"][0] - 1
    r = sat_few.few(d["route"], z, 0, 60)
    assert r["result"] == "works" and r["length"] == 5905 and r["loops_of_z"] == 0
    assert least_hops.least([r["string"]], 7) == {0: 1}


def test_known_path_takes_no_loop_of_its_never_hopper():
    d = shortest_known()
    r = sat_few.few(d["route"], d["never_hop"][0] - 1, 1, 60, least=True)
    assert r["result"] == "dead"


def test_a_cap_above_the_loops_there_are_changes_nothing():
    d = shortest_known()
    r = sat_few.few(d["route"], d["never_hop"][0] - 1, 10_000, 60)
    assert r["result"] == "works"


@pytest.mark.parametrize("k", [1, 2])
def test_quick_path_has_no_finish_with_a_rare_symbol(k):
    assert all(sat_few.few(QUICK, z, k, 30)["result"] == "dead" for z in range(7))


def test_pigeonhole_cap_of_the_hard_path():
    use, hm, on, hop = sat_few.problem(HARD)
    loops = (len(on) - int(on.sum())) // 5
    assert int(on.sum()) == 200 and loops == 104 and loops // 7 == 14 and 7 * 15 > loops


def test_first_symbol_split_of_symbol_one_is_the_plain_cap():
    a = sat_few.few(QUICK, 0, 1, 30)
    b = sat_few.few(QUICK, 0, 1, 30, first=True)
    assert a["result"] == b["result"] == "dead"


def test_impossible_lower_bound_is_dead_without_solving():
    r = sat_few.few(QUICK, 3, 10_000, 30, least=True)
    assert r["result"] == "dead" and r["solves"] == 0


def test_least_hops_census_of_the_stored_strings():
    rows = {d["file"]: d for d in map(json.loads, open(ROOT / "data" / "loop_counts" / "least_hops.jsonl"))}
    assert rows["n6_minimal_872_all45116.txt.xz"]["strings"] == 45116
    assert sum(rows["n6_minimal_872_all45116.txt.xz"]["least"].values()) == 45116
    sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))
    from hops import read
    egan = read(str(ROOT / "data" / "known" / "egan_7_5906_all83.txt"), 7)
    assert {str(k): v for k, v in least_hops.least(egan, 7).items()} == rows["egan_7_5906_all83.txt"]["least"]
    known = sorted({s for f in sorted((ROOT / "data" / "known" / "5905").glob("*.txt")) for s in read(str(f), 7)})
    assert len(known) == rows["5905"]["strings"] and least_hops.least(known, 7) == {0: len(known)}
