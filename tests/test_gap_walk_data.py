"""The data of issue 277 (data/gap_walk): the record's side walked down in M at 5,906, 5,907 and 5,908."""
import collections
import functools
import json
import lzma
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "gap_walk"
sys.path.insert(0, str(ROOT))
for d in ("between_ends", "sym_chains", "region_walk", "sat_finish", "never_hop", "gather_corpus", "price_walk",
          "region_control"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import extend  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from satfin import finish  # noqa: E402
from superperm.routes import build_string, lay, parse  # noqa: E402

# Put between_ends last again (extend puts nothing first, but keep the order of the other data tests): it has a
# walk.py of its own, and tests/test_symbol_reinsert.py imports experiments/symbol_reinsert/walk.py by name.
BETWEEN = str(ROOT / "experiments" / "between_ends")
while BETWEEN in sys.path:
    sys.path.remove(BETWEEN)
sys.path.append(BETWEEN)

SUMMARY = json.loads((DATA / "gap_walk_summary.json").read_text())
LAID = [json.loads(x) for x in lzma.open(DATA / "laid.jsonl.xz", "rt")]
PATHS = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
MENU = [json.loads(x) for x in lzma.open(ROOT / "data/menu/main_paths.jsonl.xz", "rt")]
VALUE = {5905: 15, 5906: 10, 5907: 5, 5908: 0}


def M_of(route):
    return sum(d for d, _ in parse(route))


def test_the_first_starts_are_the_menus_lowest_main_paths_of_5906():
    low6 = [r for r in MENU if r["L"] == 5906 and r["M"] <= 330]
    assert len(low6) == SUMMARY["starts"]["low6"] == 27 and min(r["M"] for r in low6) == 315
    r1 = SUMMARY["runs"]["r1_6"]
    assert r1["start_count"] == 27 and r1["lowest_working_M"] == 315


def test_every_laid_main_path_lays_at_its_runs_length():
    runs = SUMMARY["runs"]
    count = collections.Counter()
    sat = collections.defaultdict(collections.Counter)
    for r in LAID:
        run = runs[r["run"]]
        assert lay(r["route"], 7).score == VALUE[run["length"]] and r["M"] == M_of(r["route"]), r["run"]
        assert r["rows"] == len(parse(r["route"])) and r["settle"] in ("works", "open")
        count[(r["run"], r["settle"])] += 1
        if r["sat"]:
            assert r["settle"] == "open"
            sat[r["run"]][r["sat"]] += 1
    for name, run in runs.items():
        st = run["settle"]
        assert st["works"] + st["dead"] + st["open"] == run["laid"], name
        # extend.py writes every open main path and the first spelling of each working one
        assert count[(name, "open")] == st["open"] and count[(name, "works")] <= st["works"], name
        assert dict(sat[name]) == run["sat"], name
        assert run["open_left"] == st["open"] - run["sat"].get("works", 0) - run["sat"].get("dead", 0), name


def test_the_working_main_paths_are_those_of_the_runs():
    runs = SUMMARY["runs"]
    got = collections.defaultdict(set)
    for r in LAID:
        if r["settle"] == "works" or r["sat"] == "works":
            got[(runs[r["run"]]["length"], extend.ident(r["route"]))].add(r["run"])
    have = {(p["L"], extend.ident(p["route"])): set(p["runs"]) for p in PATHS}
    assert got == have
    for p in PATHS:
        assert lay(p["route"], 7).score == VALUE[p["L"]] and p["M"] == M_of(p["route"]) and p["rows"] == len(
            parse(p["route"]))
    menu = {(r["L"], extend.ident(r["route"])) for r in MENU}
    assert all(p["in_menu"] == ((p["L"], extend.ident(p["route"])) in menu) for p in PATHS)
    # round 2 and the cuts start from main paths that round 1 found working at 5,907
    r1 = {extend.ident(p["route"]) for p in PATHS if p["L"] == 5907 and "r1_67" in p["runs"]}
    for name in ("r2_7", "r2_6", "cut7_s13", "cut8_s13"):
        assert SUMMARY["runs"][name]["start_length"] == 5907
    assert len(r1) >= SUMMARY["starts"]["low7_300"]


def test_the_lowest_working_main_paths():
    lows = {int(L): s["lowest_M"] for L, s in SUMMARY["lengths"].items()}
    assert lows[5906] == min(p["M"] for p in PATHS if p["L"] == 5906)
    assert lows[5907] == min(p["M"] for p in PATHS if p["L"] == 5907) < 300
    assert 5908 not in lows   # no main path of 5,908 laid by the cuts works
    # at 5,906 the walk gives nothing below the menu's lowest
    assert lows[5906] == 315


def test_the_sat_verdicts_hold_for_a_sample():
    dead = sorted((r for r in LAID if r["sat"] == "dead"), key=lambda r: (r["M"], r["route"]))
    for r in dead[:3] + dead[-2:]:
        assert finish(r["route"], "full", 60, "cadical195")["result"] == "dead", r["route"]
    works = sorted((r for r in LAID if r["sat"] == "works"), key=lambda r: (r["M"], r["route"]))
    for r in works[:2]:
        assert finish(r["route"], "full", 60, "cadical195")["result"] == "works", r["route"]


def test_every_finish_builds_its_string():
    seen = set()
    for p in PATHS:
        if p["in_menu"]:
            assert "finishes" not in p
            continue
        assert p["finishes"], p["route"]
        for f in p["finishes"]:
            s = build_string(p["route"], f["loops"])
            c = N.canon(s)
            assert N.is_superpermutation(c, 7) and len(c) == p["L"]
            if "new" in f:
                assert NEW[f["new"]] == c
                seen.add(f["new"])
    assert seen == set(range(len(NEW))) and len(NEW) == SUMMARY["new_strings"]
    by = collections.Counter(len(c) for c in NEW)
    assert {str(L): n for L, n in by.items()} == {L: s["new_strings"] for L, s in SUMMARY["lengths"].items()
                                                  if s["new_strings"]}


@functools.lru_cache(maxsize=None)
def held(name, L):
    pat = re.compile("(?<![0-9])[1-7]{%d}(?![0-9])" % L)
    return {N.canon(w) for t in SS.texts(ROOT / name, DATA) for w in set(pat.findall(t)) if len(set(w)) == 7}


def test_the_new_strings_are_in_no_other_data_file():
    others = [p for p in sorted((ROOT / "data").rglob("*")) if p.is_file() and DATA not in p.parents]
    for L in sorted({len(c) for c in NEW}):
        mine = {c for c in NEW if len(c) == L}
        for p in others:
            assert not (mine & held(p.relative_to(ROOT).as_posix(), L)), p


def test_the_glued_main_paths_of_5907_with_sat_verdicts():
    glued = [json.loads(x) for x in lzma.open(ROOT / "data/glue/glued.jsonl.xz", "rt")]
    want = {r["route"] for r in glued if r["length"] == 5907 and (r.get("sat_result") or r["result"]) == "open"
            and M_of(r["route"]) >= 200 and r["rows"] >= 36}
    rows = [json.loads(x) for x in lzma.open(DATA / "glue_sat_5907.jsonl.xz", "rt")]
    assert {r["route"] for r in rows} == want and len(rows) == len(want) == SUMMARY["glue_5907"]["main_paths"]
    final = collections.Counter(r["sat"][-1]["result"] if r["sat"] else "not given" for r in rows)
    assert dict(final) == SUMMARY["glue_5907"]["final"] and "works" not in final
