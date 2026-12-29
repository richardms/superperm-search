"""The data of issue 287 (data/gap_moves): price walks, symbol reinsertion and the middle re-lay from the 55 strings
of 5,907 inside the gap in M."""
from __future__ import annotations

import collections
import gzip
import importlib.util
import json
import lzma
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "gap_moves"
for p in (str(ROOT), str(ROOT / "experiments" / "symbol_reinsert")):
    if p not in sys.path:
        sys.path.insert(0, p)
import reinsert  # noqa: E402

for d in ("region_walk", "region_control", "gather_corpus"):
    if str(ROOT / "experiments" / d) not in sys.path:
        sys.path.append(str(ROOT / "experiments" / d))
import gather as G  # noqa: E402
import region_novel as N  # noqa: E402

_spec = importlib.util.spec_from_file_location("gap_moves_starts", ROOT / "experiments" / "gap_moves" / "starts.py")
starts = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(starts)

SUMMARY = json.loads((DATA / "gap_moves_summary.json").read_text())
STARTS = [json.loads(x) for x in open(DATA / "starts.jsonl")]
RUNS = [json.loads(x) for x in open(DATA / "walk_runs.jsonl")]
WALKS = [json.loads(x) for x in gzip.open(DATA / "walks.jsonl.gz", "rt")]
REIN = [json.loads(x) for x in gzip.open(DATA / "reinsert.jsonl.gz", "rt")]
MID = [json.loads(x) for x in open(DATA / "mid_relay_runs.jsonl")]
TOKEN = re.compile(r"\d|\[\d+\]")
PRICE = {"d4": (4, 1, 2870), "d1": (1, 0, 2970)}   # D, MU and the seed of start 0 of each kind of walk


def census_M(s):
    """The lower M of the main paths read from s and from s backwards."""
    best = None
    for u in (s, s[::-1]):
        got = G.main_path_of(u)
        if got:
            m = sum(int(x) for x in TOKEN.findall(got[0]) if not x.startswith("["))
            best = m if best is None else min(best, m)
    return best


def test_the_starts_are_the_tools_starts():
    rows = starts.numbered()
    assert [r["i"] for r in STARTS] == list(range(55)) and SUMMARY["starts"] == 55
    for r in STARTS:
        assert (r["L"], r["M"], r["source"]) == (5907, rows[r["i"]]["M"], rows[r["i"]]["source"])
        assert r["M"] == 720 - 5 * r["X"]
    assert SUMMARY["starts_by_M"] == {str(m): c for m, c in sorted(collections.Counter(r["M"] for r in STARTS).items())}


def test_every_walk_has_its_200_regions():
    by_run = collections.defaultdict(list)
    for r in WALKS:
        by_run[r["run"]].append(r)
    assert sorted(by_run) == sorted(t["run"] for t in RUNS)
    for t in RUNS:
        rows = by_run[t["run"]]
        D, MU, seed = PRICE[t["run"][:2]]
        head = rows[0]
        assert [r["step"] for r in rows] == list(range(201))
        assert (head["D"], head["MU"], head["seed"], head["start"]) == (D, MU, seed + t["i"], f"starts.txt:{t['i']}")
        assert (head["size"], head["seconds"], head["loops"], head["fewest_loops"]) == (80, 60.0, 104, 82)
        assert (head["L"], 720 - 5 * head["X"]) == (t["start_L"], t["start_M"]) == (5907, STARTS[t["i"]]["M"])
        st = collections.Counter(r["status"] for r in rows[1:])
        assert (st["found"], st["none"], st["time"]) == (t["found"], t["none"], t["time"]) and sum(st.values()) == 200
        found = [r for r in rows[1:] if r["status"] == "found"]
        costs = [head["cost"]] + [r["cost"] for r in found]
        assert all(a > b for a, b in zip(costs, costs[1:]))     # each step is cheaper at the walk's price
        assert all(r["cost"] == D * r["L"] + MU * r["Y"] for r in [head] + found)
        end = found[-1] if found else head
        assert (t["steps"], t["end_L"], t["end_M"]) == (len(found), end["L"], 720 - 5 * end["X"])


def test_which_starts_were_walked():
    assert sorted(t["i"] for t in RUNS if t["run"][:2] == "d4") == list(range(55))
    d1 = {t["i"] for t in RUNS if t["run"][:2] == "d1"}
    assert {r["i"] for r in STARTS if r["M"] <= 290} <= d1     # meant for these; one more ended before the stop
    assert all(STARTS[i]["M"] == 295 for i in d1 if STARTS[i]["M"] > 290)


def test_no_walk_got_shorter_or_below_M_280():
    visited = [r for r in WALKS if r["step"] == 0 or r["status"] == "found"]
    w = SUMMARY["walks"]
    assert min(r["L"] for r in visited) == w["shortest"] == 5907
    assert min(720 - 5 * r["X"] for r in visited) == w["lowest_M"] == 280
    assert (w["runs"], w["d4"], w["d1"]) == (len(RUNS), 55, len(RUNS) - 55)
    assert w["regions"] == 200 * len(RUNS)
    assert [w[k] for k in ("found", "none", "time")] == [sum(t[k] for t in RUNS) for k in ("found", "none", "time")]
    assert w["reached"] == sum(c for _, c in w["reached_by_L_M"])
    assert w["reached_held_in"] and "gap_moves" not in w["reached_held_in"]   # checked when the data was packed


def test_the_reinsertion_cases():
    assert sorted((r["i"], r["z"]) for r in REIN) == [(i, z) for i in range(55) for z in "1234567"]
    strings = [r["string"] for r in starts.numbered()]
    for r in REIN:
        assert r["own"] == strings[r["i"]].count(r["z"])
        assert r["result"] in ("optimal", "shorter")
        if r["result"] == "shorter":
            assert (r["new_length"], r["status"], r["listed"], r["two_fewer"]) == (5906, "complete", 2, "no")
            assert len(r["M"]) == 2 and all(m >= 315 for m in r["M"])
    s = SUMMARY["reinsert"]
    short = [r for r in REIN if r["result"] == "shorter"]
    assert (s["cases"], s["optimal"], s["shorter"]) == (385, 385 - len(short), len(short))
    assert s["shorter_by_symbol"] == dict(sorted(collections.Counter(r["z"] for r in short).items()))
    by_M = collections.Counter(m for r in short for m in r["M"])
    assert s["listed_by_M"] == {str(m): c for m, c in sorted(by_M.items())}
    assert s["listed_held_in"] == ["menu"]
    assert sum(s["listed_strings_by_M"].values()) == s["listed_strings"] <= 2 * len(short)
    assert set(s["listed_strings_by_M"]) == set(s["listed_by_M"])


def test_one_shorter_reinsertion_again():
    r = next(r for r in REIN if r["result"] == "shorter")
    s = starts.numbered()[r["i"]]["string"]
    found, status, info = reinsert.fewer(s, r["z"], 5, 600)
    assert (status, len(found), info["two_fewer"]) == ("complete", r["listed"], r["two_fewer"])
    assert all(len(t) == 5906 and reinsert.count_permutations(t, 7) == 5040 for t in found)
    assert sorted(census_M(t) for t in found) == r["M"]
    menu = {N.canon(w) for w in lzma.open(ROOT / "data" / "menu" / "new_strings.txt.xz", "rt").read().split()}
    assert all(N.canon(t) in menu for t in found)


def test_the_middle_relay():
    assert [r["i"] for r in MID] == list(range(55))
    kinds = ("dead", "sat_dead", "works", "sat_works")
    for r in MID:
        assert set(r) - {"i", "laid"} <= set(kinds) and r["laid"] == sum(r.get(k, 0) for k in kinds)
    m = SUMMARY["mid_relay"]
    assert (m["window"], m["laid_rows"], m["delta"], m["joins"]) == (6, 8, 5, "all3")
    assert m["laid"] == sum(r["laid"] for r in MID) and sum(m["verdicts"].values()) == m["distinct"] <= m["laid"]
    assert "open" not in m["verdicts"] and "sat_open" not in m["verdicts"]
    assert len(m["works_M"]) == m["verdicts"].get("works", 0) + m["verdicts"].get("sat_works", 0)
    assert all(held for _, held in m["works_held_in"])


def test_no_string_is_stored_here():
    for p in DATA.iterdir():
        text = gzip.open(p, "rt").read() if p.suffix == ".gz" else p.read_text()
        assert not re.search(r"[1-7]{200}", text), p.name
