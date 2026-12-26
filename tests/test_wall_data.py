"""Issue 151, the wall (docs/wall.md): every short main path of 5,905 that #109 left undecided has a stored
verdict with its proof, and the tools give a few of the stored results again."""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
for p in ("experiments/wall", "experiments/mid_lengths", "experiments/sat_finish", "experiments/never_hop",
          "experiments/mirror_finish", ""):
    sys.path.insert(0, str(ROOT / p))

DATA = ROOT / "data" / "wall"


def load():
    return [json.loads(x) for x in gzip.open(DATA / "wall_value15.jsonl.gz", "rt")]


def test_every_undecided_main_path_is_there():
    state = [json.loads(x) for x in gzip.open(ROOT / "data/every_path/state_value15_27_to_40_rows.jsonl.gz", "rt")]
    want = {r["route"] for r in state if r["result"] == "open"}
    rows = load()
    assert len(rows) == len({r["route"] for r in rows})
    assert {r["route"] for r in rows if r["source"] == "every_path"} == want and len(want) == 1866
    hard = [json.loads(x) for x in gzip.open(ROOT / "data/mid_lengths/hard_value15_41_to_50_rows.jsonl.gz", "rt")]
    nine = {r["route"] for r in hard if r["result"] == "open"}
    assert {r["route"] for r in rows if r["source"] == "mid_lengths"} == nine and len(nine) == 9


def test_every_verdict_has_its_proof_and_nothing_works():
    for r in load():
        dead = [t for t in ("fast_settle", "sat60", "restarts") if r.get(t, {}).get("result") == "dead"]
        if "codex_152" in r:
            dead.append("codex_152")
        assert sorted(dead) == sorted(r["dead_by"])
        assert r["verdict"] == ("dead" if dead else "open")
        for t in ("fast_settle", "sat60", "restarts"):
            assert r.get(t, {}).get("result", "open") in ("dead", "open")
        if r["source"] == "every_path":
            assert ("est" in r) == (r["fast_settle"]["result"] == "open")


def test_the_counts_of_the_note():
    rows = load()
    assert Counter((r["source"], r["verdict"]) for r in rows) == {
        ("every_path", "dead"): 1208, ("every_path", "open"): 658, ("mid_lengths", "open"): 9}
    assert Counter(tuple(r["dead_by"]) for r in rows if r["dead_by"]) == {
        ("sat60",): 936, ("fast_settle", "codex_152"): 260, ("codex_152", "sat60"): 7, ("fast_settle",): 4,
        ("codex_152",): 1}
    sat = [r for r in rows if "sat60" in r]
    notrun = [r for r in rows if "est" in r and "sat60" not in r and r["source"] == "every_path"]
    assert len(sat) == 1091 and len(notrun) == 511
    assert max(r["est"] for r in sat) < 1.95e9 and min(r["est"] for r in notrun) > 1.93e9
    assert sum(1 for r in rows if "restarts" in r) == 667


def test_the_estimate_comes_out_again():
    from tree_size import estimate
    rows = sorted((r for r in load() if "est" in r), key=lambda r: r["est"])
    for r in rows[:2] + rows[700:701]:
        e = estimate(r["route"], 2000, 1)
        assert e["est"] == pytest.approx(r["est"], rel=1e-9)
        assert (e["deepest"], e["need"]) == (r["deepest"], r["need"])


def test_quick_deaths_come_out_again():
    import fast_settle as fs
    from satfin import finish
    rows = load()
    quick = sorted((r for r in rows if r.get("fast_settle", {}).get("result") == "dead"),
                   key=lambda r: r["fast_settle"]["steps"])
    for r in quick[-2:]:
        assert fs.fast_settle(r["route"], 100_000)[0::2] == ("dead", r["fast_settle"]["steps"])
    sat = sorted((r for r in rows if r.get("sat60", {}).get("result") == "dead"), key=lambda r: r["sat60"]["seconds"])
    for r in sat[:2]:
        assert finish(r["route"], "full", 30)["result"] == "dead"


def test_another_tie_order_ends_a_search_at_once():
    from restarts import restarts
    r = next(r for r in load() if r["route"] == "646646646664664666466466646646666")
    assert r["codex_152"]["steps"] == 8 and "sat60" not in r and r["est"] > 1e9
    out = restarts(r["route"], 1, 3000)
    assert (out["result"], out["seed"], out["steps"]) == ("dead", 1, 230)


def test_the_calibration_comes_out_again():
    import fast_settle as fs
    from tree_size import estimate
    calib = json.load(open(DATA / "calibration_45_rows.json"))
    assert len(calib) == 12 and min(c["ratio"] for c in calib) == 0.421 and max(c["ratio"] for c in calib) == 1.631
    c = min(calib, key=lambda c: c["steps"])
    assert fs.fast_settle(c["route"], 10**6)[0::2] == ("dead", c["steps"])
    assert estimate(c["route"], c["dives"], c["seed"])["est"] == pytest.approx(c["est"], abs=0.1)


def test_the_split_of_the_cube_test_comes_out_again():
    from side_tests import model, split
    side = json.load(open(DATA / "side_tests.json"))
    x = side["cubes"][0]
    info, on = model(x["route"])
    assert len(split(info, on, x["want"])) == x["parts"]
