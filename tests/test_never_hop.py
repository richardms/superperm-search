"""Symbols that never hop (docs/never_hop.md)."""
import glob
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))

from blocked import levels, shape, usable_by_symbol  # noqa: E402
from cover import check  # noqa: E402
from hops import hop_counts, less, never_hopping, read, steps  # noqa: E402
from superperm.routes import lay  # noqa: E402
from whole import whole  # noqa: E402

DATA = ROOT / "data"


def test_hops_are_read_off_the_string():
    s = "123121321"                                   # 123 231 312 . 213 132 321: one 2-letter step, leaving 312
    assert dict(steps(s, 3)) == {1: 4, 2: 1}
    assert hop_counts(s, 3) == [0, 0, 1]
    assert never_hopping(s, 3) == ["1", "2"]


def test_every_stored_record_string_has_exactly_one_never_hopping_symbol():
    strings = sorted({s for f in glob.glob(str(DATA / "known" / "5905" / "*")) for s in read(f, 7)})
    assert len(strings) >= 80
    for s in strings:
        z = never_hopping(s, 7)
        assert len(z) == 1
        d = less(s, z[0], 7)
        assert d["length"] == 5039 and d["count"] == 866 and d["different"] == 720
        assert min(d["times"]) == 6 and d["times"][6] >= 717      # every arrangement of the other six, six times


def test_other_families():
    egan = read(str(DATA / "known" / "5908-egan.txt"), 7)[0]
    (z,) = never_hopping(egan, 7)
    d = less(egan, z, 7)
    assert (d["length"], d["count"], d["times"], d["steps"]) == (5044, 864, {6: 720}, {1: 3600, 2: 719})
    assert len(never_hopping(read(str(DATA / "known" / "5907-jupiter.txt"), 7)[0], 7)) == 2
    assert len(never_hopping(read(str(DATA / "known" / "5913-palindromic.txt"), 7)[0], 7)) == 6
    six = [len(never_hopping(s, 7)) for s in read(str(DATA / "known" / "egan_7_5906_all83.txt"), 7)]
    assert (six.count(0), six.count(1), six.count(2)) == (39, 42, 2)


def test_loops_of_the_other_symbols_are_the_ring_edges():
    assert check(5) == {z: 24 for z in range(5)}
    assert check(6) == {z: 120 for z in range(6)}


def test_known_main_paths_table():
    rows = [json.loads(line) for line in open(DATA / "never_hop" / "known_5905_paths.jsonl")]
    summary = rows[-1]
    assert summary["main_paths"] == 91 == summary["paths_with_exactly_one_symbol"]
    assert summary["other_cases_dead"] == 546 and summary["other_cases_open"] == 0
    assert summary["strings_found"] == summary["of_them_published"] == summary["published"] == 98
    assert all(len(r["never_hop"]) == 1 for r in rows[:-1])
    assert all(r["rows"] == len(lay(r["route"]).rows) for r in rows[:-1])


def test_barred_search_on_one_known_main_path():
    rows = [json.loads(line) for line in open(DATA / "never_hop" / "known_5905_paths.jsonl")]
    r = rows[0]
    z = r["never_hop"][0]
    hit = whole(r["route"], [z - 1], 2e6)
    assert hit["result"] == "works" and hit["length"] == 5905 and never_hopping(hit["string"], 7) == [str(z)]
    assert whole(r["route"], [6], 2e6)["result"] == "dead"
    assert usable_by_symbol(r["route"])[z - 1] == 0                # the main path blocks every loop of that symbol
    assert levels(r["route"])[2] == z                              # it is the third symbol at the 4-letter joins


def test_known_main_paths_are_built_alike():
    rows = [json.loads(line) for line in open(DATA / "never_hop" / "known_5905_paths.jsonl")][:-1]
    for r in rows:
        f = shape(r["route"])
        assert f["like_record"] and f["symbol"] == r["never_hop"][0]
    egan = shape("666646664466646666")                 # a short main path of 5,906 is not built that way
    assert not egan["like_record"] and egan["usable"] > 8
