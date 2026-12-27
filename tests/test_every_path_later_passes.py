"""Section 7 of docs/every_path.md (issue 109): where the 11,547 main paths of value 15 stand that section 3.2 left
open or untried, after other runs of this repository, longer SAT passes, a barred symbol and at most one loop."""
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
sys.path.insert(0, str(ROOT / "experiments" / "every_path"))

import state15  # noqa: E402

DATA = ROOT / "data" / "every_path"
STATE = DATA / "state_value15_27_to_40_rows.jsonl.gz"
PASSES = DATA / "sat_passes_value15_35_to_40_rows.jsonl.gz"
BARS = [DATA / "verdicts_value15_27_to_33_rows_one_symbol_barred.jsonl.gz",
        DATA / "verdicts_value15_34_to_40_rows_one_symbol_barred.jsonl.gz",
        ROOT / "data" / "sat_finish" / "mirror_value15_one_bar.jsonl"]           # issue 70's longer barred runs
FEW = ROOT / "data" / "loop_counts" / "at_most_k_loops.jsonl.gz"

# rows: main paths, dead for any finish, open, of the open barred dead, of the open dead at one loop (the note's table)
TABLE = {27: (3, 0, 3, 2, 0), 29: (11, 0, 11, 10, 7), 30: (10, 0, 10, 10, 4), 31: (49, 1, 48, 48, 34),
         32: (93, 7, 86, 86, 79), 33: (272, 8, 264, 264, 247), 34: (121, 0, 121, 121, 114),
         35: (1133, 12, 1121, 1120, 1116), 36: (2807, 2695, 112, 112, 111), 37: (6864, 6793, 71, 71, 71),
         38: (87, 75, 12, 12, 10), 39: (51, 48, 3, 3, 2), 40: (46, 42, 4, 4, 4)}


def read(path) -> list[dict]:
    with (gzip.open(path, "rt") if str(path).endswith(".gz") else open(path)) as fh:
        return [json.loads(x) for x in fh]


def test_the_table_of_section_7():
    got = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    for d in read(STATE):
        t = got[d["rows"]]
        t[0] += 1
        t[1] += d["result"] == "dead"
        t[2] += d["result"] == "open"
        assert d["result"] != "works"
        if d["result"] == "open":
            t[3] += d["barred"] == "dead"
            t[4] += d["at_most_one_loop"] == "dead"
            assert d["barred"] == "dead" or d["at_most_one_loop"] == "open"     # one loop allows no loop too
        else:
            assert "barred" not in d and d["by"]
    assert {m: tuple(t) for m, t in got.items()} == TABLE
    counts = json.loads((DATA / "state_value15_27_to_40_rows.json").read_text())
    assert (counts["main_paths"], counts["dead"], counts["open"]) == (11547, 9681, 1866)
    assert counts["open_by_symbols"] == {"barred": {"dead": 1863, "open": 3},
                                         "at_most_one_loop": {"dead": 1799, "open": 67}}


def test_the_state_file_is_made_again_from_the_stored_runs():
    out = state15.standing(ROOT / "data", [str(PASSES)])
    state15.symbol_runs(out, [str(b) for b in BARS], "barred")
    state15.symbol_runs(out, [str(FEW)], "at_most_one_loop", k=1)
    stored = {d["route"]: d for d in read(STATE)}
    assert out == stored


def test_the_later_passes():
    by = collections.defaultdict(collections.Counter)
    for d in read(PASSES):
        by[d["pass"]][d["result"]] += 1
    assert by == {"36 and 37 rows, 60 s": {"dead": 9430, "open": 183},
                  "35 rows, 60 s (stopped after 16)": {"dead": 1, "open": 15},
                  "38 to 40 rows open at 30 s, 300 s": {"dead": 162, "open": 19}}


def test_the_barred_cases_of_34_to_40_rows():
    L = read(BARS[1])
    assert len(L) == 77679
    assert [(d["route"], d["never_hop"]) for d in L if d["result"] != "dead"] == [
        ("6664666466646666[4321]6666364666466646666", [1])]


def test_the_open_main_paths_are_the_sets_of_issue_138():
    open_ = {d["route"] for d in read(STATE) if d["result"] == "open"}
    sets = collections.defaultdict(set)
    for d in read(FEW):
        if d["set"].startswith("109:"):
            sets[d["set"]].add(state15.key(d["route"]))
    assert sorted(len(s) for s in sets.values()) == [19, 183, 1664]
    assert set().union(*sets.values()) == open_


def test_lower_bound_and_split_results_do_not_count_as_caps(tmp_path):
    """A "dead" at least k loops (least) or in the first-symbol split (first) is no verdict for "at most k"."""
    sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))
    from sat_bars import symbols_to_bar
    line = next(d for d in read(STATE) if d["result"] == "open" and d.get("at_most_one_loop") == "open")
    text = line["route"]
    zs = [z + 1 for z in symbols_to_bar(text)]
    few = tmp_path / "few.jsonl"
    with open(few, "w") as fh:
        for z in zs:
            fh.write(json.dumps(dict(route=text, z=z, k=1, least=True, first=False, result="dead")) + "\n")
            fh.write(json.dumps(dict(route=text, z=z, k=1, least=False, first=True, result="dead")) + "\n")
    out = {line["route"]: dict(line, at_most_one_loop="open")}
    state15.symbol_runs(out, [str(few)], "at_most_one_loop", k=1)
    assert out[line["route"]]["at_most_one_loop"] == "open"
    with open(few, "a") as fh:
        for z in zs:
            fh.write(json.dumps(dict(route=text, z=z, k=1, least=False, first=False, result="dead")) + "\n")
    state15.symbol_runs(out, [str(few)], "at_most_one_loop", k=1)
    assert out[line["route"]]["at_most_one_loop"] == "dead"
