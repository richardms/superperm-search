"""The stored results of issue 132 (data/near_palindromes, docs/near_palindromes.md): files, counts, the control and
a few re-runs."""
from __future__ import annotations

import collections
import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")
pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "mixed_finish"))
sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))

import mixed  # noqa: E402
import satfin  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

DATA = ROOT / "data" / "near_palindromes"
COUNTS = json.loads((DATA / "counts.json").read_text())
SEED_70 = "4666446666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666446664"


def read(name):
    path = DATA / name
    with (gzip.open(path, "rt") if name.endswith(".gz") else open(path)) as fh:
        return [json.loads(x) for x in fh]


def known_main_paths():
    lines = [json.loads(x) for x in open(ROOT / "data" / "never_hop" / "known_5905_paths.jsonl")]
    return {min(d["route"], mirror(d["route"])) for d in lines if "route" in d}


def test_the_seeds_are_the_value_15_palindromes_of_issue_102():
    seeds = read("seeds.jsonl.gz")
    with gzip.open(ROOT / "data" / "long_palindromes" / "verdicts_pure.jsonl.gz", "rt") as fh:
        pure = {d["route"] for d in map(json.loads, fh) if d["value"] == 15}
    assert len(seeds) == COUNTS["settings"]["seeds"] == len(pure)
    assert {d["route"] for d in seeds} == pure
    assert all(d["route"] == mirror(d["route"]) for d in seeds[::500])


def test_the_cases_of_5904_are_all_dead():
    L = read("cases_5904.jsonl.gz")
    assert len(L) == COUNTS["cases_5904"]["cases"]
    assert dict(collections.Counter(d["result"] for d in L)) == COUNTS["cases_5904"]["results"] == {"dead": len(L)}
    assert len({(d["route"], d["count"]) for d in L}) == len(L)
    for d in L[::40]:
        assert int(lay(d["route"], 7, 0).score) == d["value"] and d["value"] - d["count"] == 20
        assert d["route"] == min(d["route"], mirror(d["route"]))


def test_the_cases_of_5903_are_all_dead():
    L = read("cases_5903.jsonl.gz")
    assert len(L) == COUNTS["cases_5903"]["cases"] == 14
    assert COUNTS["cases_5903"]["results"] == {"dead": 14}
    for d in L:
        assert int(lay(d["route"], 7, 0).score) == d["value"] == 25 and d["count"] == 0


def test_the_value_15_main_paths_left_open_by_settle():
    L = read("value15_left_open_by_settle.jsonl.gz")
    tot = COUNTS["value15_loops"]["totals"]
    assert len(L) == COUNTS["value15_loops"]["main_paths"] - tot["dead in our search"]
    assert len({d["route"] for d in L}) == len(L)
    tally = collections.Counter(d["result"] for d in L)
    assert {k: v for k, v in tot.items() if k not in ("main paths", "seeds", "dead in our search")} == dict(tally)
    for d in L:
        if d.get("sat") == "dead":
            assert d["result"] == "dead"
        if d["result"] == "no finish with a symbol that never hops":
            assert d["rows"] <= 40 and d["barred"] and set(d["barred"].values()) == {"dead"}
    for d in L[::200]:
        assert int(lay(d["route"], 7, 0).score) == 15


def test_what_works_is_the_record_read_again():
    W = read("value15_works.jsonl")
    assert len(W) == 12 == COUNTS["value15_loops"]["works_known"]
    assert {min(w["route"], mirror(w["route"])) for w in W} <= known_main_paths()
    assert {w["length"] for w in W} == {5905}


def test_the_cases_with_whole_3_cycles():
    c = COUNTS["cases_3cycles"]
    assert sum(c["results"].values()) == c["cases"]
    assert sum(c["by_value_b"].values()) == c["cases"]
    for key in c["by_value_b"]:
        value, b, _ = key.split(",")
        assert int(value) - int(b) in (15, 20) and int(b) >= 1 and int(b) % 5 == int(value) % 5
    assert len(read("cases_3cycles_not_dead.jsonl")) == c["cases"] - c["results"].get("dead", 0)


def test_the_control_seed_gives_twelve_known_main_paths():
    pytest.importorskip("numba")
    import neighbours
    kept, _, _ = neighbours.around([SEED_70], 15, 8, 9)
    passing = {c for c, (_, _, _, _, good) in kept.items() if good}
    assert len(passing) == COUNTS["control"]["passing_neighbours"]
    assert len(passing & known_main_paths()) == 12


def test_some_verdicts_again():
    for d in [x for x in read("cases_5904.jsonl.gz") if (x.get("conflicts") or 0) < 2000][:3]:
        assert mixed.finish(d["route"], d["count"], 30.0)["result"] == "dead"
    left = read("value15_left_open_by_settle.jsonl.gz")
    for d in [x for x in left if x.get("sat") == "dead" and x["rows"] >= 60][:2]:
        assert satfin.finish(d["route"], "full", 60.0)["result"] == "dead"
    w = read("value15_works.jsonl")[0]
    r = satfin.finish(w["route"], "full", 60.0)
    assert r["result"] == "works" and r["length"] == 5905
