"""The data of issue 283 (data/gap_up): the price walks' strings of 5,908 and 5,909 inside the gap in M laid anew."""
import collections
import functools
import gzip
import json
import lzma
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "gap_up"
sys.path.insert(0, str(ROOT))
for d in ("between_ends", "sym_chains", "region_walk", "sat_finish", "never_hop", "gather_corpus", "price_walk",
          "region_control"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import extend  # noqa: E402
import gather as G  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from satfin import finish  # noqa: E402
from superperm.routes import build_string, lay, parse  # noqa: E402

# Put between_ends last again: it has a walk.py of its own, and tests/test_symbol_reinsert.py imports
# experiments/symbol_reinsert/walk.py by name.
BETWEEN = str(ROOT / "experiments" / "between_ends")
while BETWEEN in sys.path:
    sys.path.remove(BETWEEN)
sys.path.append(BETWEEN)

SUMMARY = json.loads((DATA / "gap_up_summary.json").read_text())
STARTS = [json.loads(x) for x in lzma.open(DATA / "starts.jsonl.xz", "rt")]
LAID = [json.loads(x) for x in lzma.open(DATA / "laid.jsonl.xz", "rt")]
PATHS = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
VALUE = {5905: 15, 5906: 10, 5907: 5, 5908: 0, 5909: -5}
TOKEN = re.compile(r"\d|\[\d+\]")


def M_of(route):
    return sum(d for d, _ in parse(route))


def census(s):
    best = None
    for t in (s, s[::-1]):
        got = G.main_path_of(t)
        if got:
            m = sum(int(x) for x in TOKEN.findall(got[0]) if not x.startswith("["))
            if best is None or m < best[0]:
                best = (m, got[0])
    return best


@functools.lru_cache(maxsize=None)
def held_by_the_price_walks(L):
    """The classes of L letters in data/price_walk and data/price_walk_harvest."""
    pat = SS.Runs(L)
    out = set()
    for folder in ("price_walk", "price_walk_harvest"):
        for p in sorted((ROOT / "data" / folder).rglob("*")):
            if p.is_file():
                for t in SS.texts(p):
                    out |= {N.canon(w) for w in set(pat.findall(t)) if len(set(w)) == 7}
    return frozenset(c for c in out if N.is_superpermutation(c, 7))


def test_the_starts_are_the_stored_classes_inside_the_gap():
    """The stored classes of 5,908 and 5,909 with census M 200 to 299.  When the runs began every one of them was in
    data/price_walk or data/price_walk_harvest (the packer read all of data/), so those two folders are read here:
    later notes store more there (issue 289's data/ridge holds new strings of 5,909 with M 235 to 300)."""
    want = []
    for L in (5908, 5909):
        for k in held_by_the_price_walks(L):
            c = census(k)
            if c and 200 <= c[0] < 300:
                want.append((L, c[0], c[1]))
    assert sorted(want) == [(r["L"], r["M"], r["route"]) for r in STARTS]
    for r in STARTS:
        k = lay(r["route"], 7)
        assert k.score == VALUE[r["L"]] and len(k.cycles) == r["M"] and r["rows"] == len(parse(r["route"]))
        assert r["joins_4321"] == r["route"].count("[4321]") and r["held_in"]
        assert all((ROOT / f).is_file() for f in r["held_in"])
        assert any(f.startswith(("data/price_walk/", "data/price_walk_harvest/")) for f in r["held_in"]), r["held_in"]
    for L, s in SUMMARY["starts"].items():
        assert s["classes"] == sum(r["L"] == int(L) for r in STARTS)


def test_every_laid_main_path_lays_at_its_runs_length():
    runs = SUMMARY["runs"]
    count = collections.Counter()
    sat = collections.defaultdict(collections.Counter)
    for r in LAID:
        run = runs[r["run"]]
        assert lay(r["route"], 7).score == VALUE[run["length"]] and r["M"] == M_of(r["route"]), r["run"]
        assert r["rows"] == len(parse(r["route"])) and r["settle"] in ("works", "open")
        count[(r["run"], r["settle"])] += 1
        if r["settle"] == "open":   # the SAT finisher was given every main path that settle left open
            assert r["sat"] in ("works", "dead")
            sat[r["run"]][r["sat"]] += 1
        else:
            assert r["sat"] is None
    for name, run in runs.items():
        st = run["settle"]
        assert st["works"] + st["dead"] + st["open"] == run["laid"], name
        # extend.py writes every open main path and the first spelling of each working one
        assert count[(name, "open")] == st["open"] and count[(name, "works")] <= st["works"], name
        assert dict(sat[name]) == run["sat"], name


def test_the_working_main_paths_are_those_of_the_runs():
    runs = SUMMARY["runs"]
    got = collections.defaultdict(set)
    for r in LAID:
        if r["settle"] == "works" or r["sat"] == "works":
            got[(runs[r["run"]]["length"], extend.ident(r["route"]))].add(r["run"])
    have = {(p["L"], extend.ident(p["route"])): set(p["runs"]) for p in PATHS}
    assert got == have
    for p in PATHS:
        assert lay(p["route"], 7).score == VALUE[p["L"]] and p["M"] == M_of(p["route"])
        assert p["rows"] == len(parse(p["route"])) and p["joins_4321"] == p["route"].count("[4321]")
    assert not any(p["L"] == 5906 for p in PATHS)
    starts = {extend.ident(r["route"]) for r in STARTS}
    assert not any(extend.ident(p["route"]) in starts for p in PATHS)


def test_the_sat_verdicts_hold_for_a_sample():
    dead = sorted((r for r in LAID if r["sat"] == "dead"), key=lambda r: (r["M"], r["route"]))
    for r in dead[:2] + dead[-2:]:
        assert finish(r["route"], "full", 60, "cadical195")["result"] == "dead", r["route"]
    works = sorted((r for r in LAID if r["sat"] == "works"), key=lambda r: (r["M"], r["route"]))
    for r in works[:2]:
        assert finish(r["route"], "full", 60, "cadical195")["result"] == "works", r["route"]


def test_every_finish_builds_its_string():
    seen = set()
    for p in PATHS:
        assert p["finishes"], p["route"]
        for f in p["finishes"]:
            c = N.canon(build_string(p["route"], f["loops"]))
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
    pat = SS.Runs(L)
    return {N.canon(w) for t in SS.texts(ROOT / name, DATA) for w in set(pat.findall(t)) if len(set(w)) == 7}


def test_the_new_strings_are_in_no_other_data_file():
    others = [p for p in sorted((ROOT / "data").rglob("*")) if p.is_file() and DATA not in p.parents]
    for L in sorted({len(c) for c in NEW}):
        mine = {c for c in NEW if len(c) == L}
        for p in others:
            assert not (mine & held(p.relative_to(ROOT).as_posix(), L)), p


def test_no_working_main_path_is_in_a_file_of_main_paths():
    """The files of main paths of other issues (the packer reads every route of every data file)."""
    assert SUMMARY["route_scan"]["stored"] == 0 and SUMMARY["route_scan"]["read"] <= SUMMARY["route_scan"]["routes"]
    mine = {extend.ident(p["route"]) for p in PATHS}
    ms = {M_of(p["route"]) for p in PATHS}
    seen = 0
    for f in sorted((ROOT / "data").rglob("*main_paths*")):
        if DATA in f.parents or not f.is_file() or ".jsonl" not in f.name:
            continue
        op = gzip.open if f.suffix == ".gz" else lzma.open if f.suffix == ".xz" else open
        for x in op(f, "rt"):
            r = json.loads(x)
            if isinstance(r, dict) and isinstance(r.get("route"), str) and "[" in r["route"]:
                try:
                    if M_of(r["route"]) not in ms:  # another number of 1-cycles: none of mine, without laying it
                        seen += 1
                        continue
                    k = extend.ident(r["route"])
                except Exception:  # not a main path of seven symbols
                    continue
                seen += 1
                assert k not in mine, f
    assert seen
