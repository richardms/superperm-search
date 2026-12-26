"""Issue 94: finishes that are mirror-symmetric except for a small defect; lists with [4321] joins anywhere."""
import collections
import gzip
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "near_mirror"))
DATA = ROOT / "data" / "near_mirror"

from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

RECORD = ("46663[213]65[213]46666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666"
          "[4321]66663[213]65[213]46664")


def lines(name):
    op = gzip.open if name.endswith(".gz") else open
    return [json.loads(x) for x in op(DATA / name, "rt")]


def test_the_four_finishes_differ_in_three_places_and_the_mirror_swaps_one():
    import measure
    got = measure.measure()
    assert got["main_paths"] == 91 and got["mirror_symmetric"] == 26
    assert got["loops_differing_between_the_four_finishes"] == {"8 8 10 18 18 26": 91}
    assert got["loops_without_mirror_partner"] == {"10 10 26 26": 26}
    stored = json.loads((DATA / "known_5905_mirror_defect.json").read_text())
    assert {k: v for k, v in stored.items() if k != "paths"} == {k: v for k, v in got.items() if k != "paths"}
    assert sum(mirror(p["route"]) == p["route"] for p in got["paths"]) == 13      # palindromes as texts


def test_stored_smallest_defect_is_ten_on_all_26():
    rows = lines("known_5905_smallest_defect.jsonl")
    assert len(rows) == 26 and len({r["route"] for r in rows}) == 26
    for r in rows:
        assert r["defect_8"]["result"] == "dead" and r["defect_9"]["result"] == "dead"
        assert r["defect_10"]["result"] == "works"
        assert r["defect_10"]["unpaired"] == 10 and r["defect_10"]["length"] == 5905
        assert all(r[f"defect_{d}"]["cuts"] == 0 for d in (8, 9, 10))


def test_the_finisher_on_the_record_main_path():
    pytest.importorskip("pysat")
    pytest.importorskip("numba")
    import near
    assert near.near_finish(RECORD, 9, 120)["result"] == "dead"
    r = near.near_finish(RECORD, 10, 120)
    assert r["result"] == "works" and r["unpaired"] == 10 and len(r["string"]) == 5905
    assert is_superpermutation(r["string"], 7)
    sq = near.mirror_map(RECORD)
    have = set(r["loops"])
    assert sum(1 for q in r["loops"] if int(sq[q]) not in have) == 10


def test_new_lists_with_four_letter_joins():
    paths, ver = lines("paths_four_letter_joins_to_55_rows.jsonl.gz"), lines("verdicts_four_letter_joins.jsonl.gz")
    assert len(paths) == len(ver) == 50851 and [p["route"] for p in paths] == [v["route"] for v in ver]
    assert len({p["route"] for p in paths}) == 50851
    assert collections.Counter(p["value"] for p in paths) == {10: 35621, 15: 15220, 20: 10}
    tally = collections.Counter((v["value"], v["tool"], v["result"]) for v in ver)
    assert tally == {(10, "search", "dead"): 35072, (10, "solver", "dead"): 495, (10, "solver", "open"): 54,
                     (15, "search", "dead"): 15191, (15, "solver", "dead"): 29, (20, "search", "dead"): 10}
    # the value-10 main paths that the plain search left: none has a finish in mirror pairs
    paired = [v for v in ver if v["value"] == 10 and v["tool"] == "solver"]
    assert len(paired) == 549 and all(v["mirror_pairs"] == "dead" for v in paired)
    assert sum(v["result"] == "dead" for v in ver) == 50797
    assert all(v["cuts"] == 0 for v in ver if v["tool"] == "solver")
    rows = {v: [x["rows"] for x in ver if x["value"] == v] for v in (10, 15, 20)}
    assert [(min(r), max(r)) for r in rows.values()] == [(36, 54), (41, 55), (50, 54)]
    assert sorted({x["rows"] for x in ver if x["result"] == "open"}) == [36, 38, 40, 42, 44]
    # The row alphabet applies to each half. The generator separately tries 6, 4 and 2 at the centre.
    central_twos = central_joins = 0
    for p, v in zip(paths, ver):
        assert (p["value"], p["rows"]) == (v["value"], v["rows"])
        word = p["route"].replace("[4321]", "X")
        assert word == word[::-1] and "X" in word and set(word) <= set("6432X")
        assert word.count("X") == v["four_letter_joins"]
        central_joins += word.count("X") == 1
        lengths = word.replace("X", "")
        assert len(lengths) == p["rows"]
        assert sum(int(d) - 5 for d in lengths) - 5 * word.count("X") == p["value"]
        if "2" in lengths:
            assert lengths.count("2") == 1 and len(lengths) % 2 and lengths[len(lengths) // 2] == "2"
            assert p["value"] == 15  # issue 102 excludes these from the 6/4/3 baseline
            central_twos += 1
    assert (central_twos, central_joins) == (842, 9301)
    for p in paths[::997]:
        L = lay(p["route"], 7, 0)
        assert mirror(p["route"]) == p["route"] and len(L.rows) == p["rows"] and L.score == p["value"]


def test_earlier_value15_paths_with_four_letter_joins():
    # Section 5 excludes earlier entries. Two of those still lack an unrestricted verdict.
    prior = []
    for name in ("mirror_value15_any_finish", "mirror_value15_42_to_47_rows_any_finish"):
        with gzip.open(DATA.parent / "sat_finish" / (name + ".jsonl.gz"), "rt") as f:
            for r in map(json.loads, f):
                word = r["route"].replace("[4321]", "X")
                if r["value"] == 15 and "X" in word and set(word) <= set("6432X") and word.count("2") <= 1:
                    prior.append(r)
    earlier = {r["route"] for r in prior}
    assert len(earlier) == len(prior) == 705
    assert all("2" not in t.replace("[4321]", "") for t in earlier)
    strict = {p["route"] for p in lines("paths_four_letter_joins_to_55_rows.jsonl.gz")
              if p["value"] == 15 and "2" not in p["route"].replace("[4321]", "")}
    assert len(strict) == 14378 and len(strict | earlier) == 15083
    assert earlier.isdisjoint(p["route"] for p in lines("paths_four_letter_joins_to_55_rows.jsonl.gz"))
    assert collections.Counter(r["result"] for r in prior) == {"dead": 703, "open": 2}
    assert sorted(r["rows"] for r in prior if r["result"] == "open") == [32, 35]


def test_sample_of_listed_value10_main_paths_for_any_finish():
    rows = lines("sample_value10_any_finish.jsonl")
    assert len(rows) == 120 and all(r["value"] == 10 for r in rows)
    long = [r for r in rows if r["rows"] >= 38]
    assert len(long) == 40 and all(r["result"] == "dead" for r in long)
    short = collections.Counter(r["result"] for r in rows if r["rows"] <= 36)
    assert short == {"dead": 52, "open": 28}
    assert not any(r["result"] == "works" for r in rows)


def test_defect_ten_on_shorter_main_paths_runs_out_of_time():
    rows = lines("defect_10_on_shorter_main_paths.jsonl")
    assert [(r["rows"], r["value"], r["result"]) for r in rows] == [
        (27, 15, "open"), (29, 15, "open"), (31, 15, "open"), (36, 10, "open"), (34, 10, "open")]
