"""The stored samples of issue 140 (data/gap_lengths, docs/gap_lengths.md): files, counts, verdicts, one part drawn
again and a few verdicts found again."""
from __future__ import annotations

import collections
import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "every_path"))
sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))

import sample_parts  # noqa: E402
import sat_few  # noqa: E402
import satfin  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

DATA = ROOT / "data" / "gap_lengths"
COUNTS = json.loads((DATA / "counts.json").read_text())
FILES = {"5906": "sample_value10_30_to_50_rows.jsonl.gz", "5905": "sample_value15_41_to_58_rows.jsonl.gz"}


def read(tag):
    with gzip.open(DATA / FILES[tag], "rt") as fh:
        return [json.loads(x) for x in fh]


def rows_of(text):
    return sum(ch.isdigit() for ch in text.replace("[4321]", ""))


@pytest.mark.parametrize("tag,value,lo,hi,parts", [("5906", 10, 30, 50, 100_000), ("5905", 15, 41, 58, 10_000)])
def test_the_samples_and_their_counts(tag, value, lo, hi, parts):
    L, c = read(tag), COUNTS[tag]
    assert c["file"] == FILES[tag] and len(L) == c["main_paths"]
    assert len({min(d["route"], mirror(d["route"])) for d in L}) == len(L)
    assert not any(d["route"] == mirror(d["route"]) for d in L)
    assert {p["part"] for p in c["parts"]} == {d["part"] for d in L} and len(c["parts"]) == 20
    assert all(d["value"] == value and d["nparts"] == parts and lo <= d["rows"] <= hi for d in L)
    assert c["steps"] == sum(p["nodes"] for p in c["parts"])
    size = {p["part"]: p["passing"] for p in c["parts"]}
    drawn = collections.Counter((d["part"], d["rows"]) for d in L)
    for d in L:
        assert d["of"] == size[d["part"]][str(d["rows"])] >= drawn[d["part"], d["rows"]]
    for d in L[::97]:
        laid = lay(d["route"], 7, 0)
        assert int(laid.score) == value and rows_of(d["route"]) == d["rows"]
    tally = collections.defaultdict(collections.Counter)
    for d in L:
        tally[str(d["rows"])]["main paths"] += 1
        tally[str(d["rows"])]["open for any finish"] += d["verdict"] == "open"
    for m, t in tally.items():
        assert c["by_rows"][m]["main paths"] == t["main paths"]
        assert c["by_rows"][m]["open for any finish"] == t["open for any finish"]


@pytest.mark.parametrize("tag", ["5906", "5905"])
def test_the_verdicts_hang_together(tag):
    for d in read(tag):
        assert d["settle"]["result"] in ("dead", "open")
        if d["settle"]["result"] == "dead":
            assert "sat" not in d and d["verdict"] == "dead"
        elif "sat" in d:
            assert d["verdict"] == d["sat"]["result"]
        else:
            assert d["verdict"] == "open"
        assert sorted(d["barred"]) == [str(z) for z in range(1, 8)]
        assert "works" not in d["barred"].values() and "works" not in d.get("at_most_one_loop", {}).values()
        if d["verdict"] == "dead" and "at_most_one_loop" in d:
            assert set(d["at_most_one_loop"].values()) <= {"dead", "open"}


def test_no_main_path_of_5905_has_a_finish():
    L = read("5905")
    assert len(L) == 3264 and {d["verdict"] for d in L} == {"dead"}
    assert sum(d["settle"]["result"] == "dead" for d in L) == 3113
    assert all(set(d["barred"].values()) == {"dead"} for d in L)
    assert all(d["rows"] <= 49 for d in L if "sat" in d)


def test_what_the_5906_sample_leaves_open():
    L = read("5906")
    open_ = [d for d in L if d["verdict"] == "open"]
    assert len(L) == 1560 and len(open_) == 43 and all(d["rows"] <= 39 for d in open_)
    assert sum(d["rows"] >= 36 for d in open_) == 3 and sum(d["rows"] >= 36 for d in L) == 1421
    barred = [d for d in open_ if set(d["barred"].values()) == {"dead"}]
    one = [d for d in open_ if set(d.get("at_most_one_loop", {"": "not run"}).values()) == {"dead"}]
    assert len(barred) == 39 and len(one) == 30 and {d["route"] for d in one} <= {d["route"] for d in barred}
    assert all(d["rows"] <= 35 for d in open_ if d not in one)


def test_a_part_drawn_again():
    want = [d for d in read("5906") if d["part"] == 2385]
    drawn, size, steps = sample_parts.sample(50, 10, 30, 100_000, 5, 2385)
    assert [(t, m) for t, m, _ in drawn] == [(d["route"], d["rows"]) for d in want]
    part = next(p for p in COUNTS["5906"]["parts"] if p["part"] == 2385)
    assert {str(m): n for m, n in size.items()} == part["passing"] and steps == part["nodes"]


def test_some_verdicts_found_again():
    L = read("5905")
    quick = sorted((d for d in L if d["settle"]["result"] == "dead"), key=lambda d: (d["settle"]["steps"], d["route"]))
    for d in quick[::400]:
        assert settle(d["route"], 7, 0, 1000)[0] == "dead"
    by_sat = sorted((d for d in L if "sat" in d), key=lambda d: (d["sat"]["seconds"], d["route"]))[:2]
    for d in by_sat:
        assert satfin.finish(d["route"], "full", 30)["result"] == "dead"
    d = by_sat[0]
    assert sat_few.few(d["route"], 0, 0, 30)["result"] == "dead"


def test_the_longer_runs_on_the_open_5906_main_paths():
    """Section 7: the cases left open at 4 s (barred) and 20 s (at most one loop), run again for 600 s and 300 s."""
    open_ = {d["route"]: d for d in read("5906") if d["verdict"] == "open"}
    runs = [json.loads(x) for x in open(DATA / "longer_runs_5906.jsonl")]
    want = {(r, int(z), k) for r, d in open_.items()
            for k, field in ((0, "barred"), (1, "at_most_one_loop")) for z, v in d[field].items() if v != "dead"}
    assert len(runs) == len(want) == 25 and {(d["route"], d["z"], d["k"]) for d in runs} == want
    assert [(d["route"], d["z"], d["k"]) for d in runs if d["result"] != "dead"] == [
        ("663464466466466644666466466646666", 1, 1)]
    late = {(d["route"], str(d["z"]), d["k"]): d["result"] for d in runs}
    both = collections.Counter()
    for r, d in open_.items():
        b = all(v == "dead" or late.get((r, z, 0)) == "dead" for z, v in d["barred"].items())
        k = all(v == "dead" or late.get((r, z, 1)) == "dead" for z, v in d["at_most_one_loop"].items())
        both[b, k] += 1
    assert both == {(True, True): 42, (True, False): 1}
