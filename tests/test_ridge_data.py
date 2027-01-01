"""The data of issue 289 (data/ridge): the price walks' strings of 5,910 and 5,911 inside the gap in M with their
ends laid anew one letter shorter, and the working main paths found laid anew one letter shorter again."""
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
DATA = ROOT / "data" / "ridge"
sys.path.insert(0, str(ROOT))
for d in ("between_ends", "sym_chains", "region_walk", "sat_finish", "gather_corpus", "price_walk", "region_control"):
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

SUMMARY = json.loads((DATA / "ridge_summary.json").read_text())
STARTS = [json.loads(x) for x in lzma.open(DATA / "starts.jsonl.xz", "rt")]
PER = [json.loads(x) for x in lzma.open(DATA / "start_runs.jsonl.xz", "rt")]
LAID = [json.loads(x) for x in lzma.open(DATA / "laid.jsonl.xz", "rt")]
PATHS = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
NEW_M = json.loads((DATA / "new_census_M.json").read_text())
VERDICTS = ("works", "dead", "sat_works", "sat_dead", "sat_open")
TOKEN = re.compile(r"\d|\[\d+\]")


def value(L):
    return 15 - 5 * (L - 5905)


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
def words():
    """The words of 5,905 to 5,916 letters in every other file of data/, read once (`SS.texts(p, DATA)`: lines of
    data/corpus gathered from data/ridge do not count)."""
    pat = SS.Runs(5905, 5916)
    out = collections.defaultdict(set)
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and DATA not in p.parents:
            for t in SS.texts(p, DATA):
                for w in set(pat.findall(t)):
                    if len(set(w)) == 7:
                        out[len(w)].add(w)
    return out


@functools.lru_cache(maxsize=None)
def stored(L):
    return frozenset(N.canon(w) for w in words()[L] if N.is_superpermutation(w, 7))


@functools.lru_cache(maxsize=None)
def held_by_the_price_walks(L):
    """The classes of L letters in data/price_walk and data/price_walk_harvest."""
    pat = SS.Runs(L)
    out = set()
    for folder in ("price_walk", "price_walk_harvest"):
        for p in sorted((ROOT / "data" / folder).rglob("*")):
            if p.is_file():
                for t in SS.texts(p, DATA):
                    out |= {N.canon(w) for w in set(pat.findall(t)) if len(set(w)) == 7}
    return frozenset(c for c in out if N.is_superpermutation(c, 7))


def test_the_starts_are_the_stored_classes_inside_the_gap():
    """The classes of 5,910 and 5,911 with census M 175 to 299 and the standard value, by M and route.  When the runs
    began every stored one was in data/price_walk or data/price_walk_harvest (the packer checked all of data/), so
    those two folders are read here: later notes may store more."""
    for run, L in (("u10_9", 5910), ("u11_10", 5911)):
        want = []
        for c in held_by_the_price_walks(L):
            m = census(c)
            if m and 175 <= m[0] < 300 and lay(m[1], 7).score == value(L):
                want.append(m[1])
        mine = sorted((r for r in STARTS if r["run"] == run), key=lambda r: r["i"])
        assert sorted(want, key=lambda r: (M_of(r), r)) == [r["route"] for r in mine], run
        for r in mine:
            k = lay(r["route"], 7)
            assert r["L"] == L and k.score == value(L) and len(k.cycles) == r["M"] == M_of(r["route"])
            assert r["rows"] == len(parse(r["route"])) and r["joins_4"] == r["route"].count("[4321]")
            assert r["from_run"] is None and r["held_in"] and all((ROOT / f).is_file() for f in r["held_in"])
        assert SUMMARY["starts"][str(L)]["classes"] == len(mine)


def test_the_later_starts_are_working_main_paths_of_the_earlier_runs():
    found = collections.defaultdict(set)
    for p in PATHS:
        for run in p["runs"]:
            found[run].add(extend.ident(p["route"]))
    for name, run in SUMMARY["runs"].items():
        mine = sorted((r for r in STARTS if r["run"] == name), key=lambda r: r["i"])
        assert [r["i"] for r in mine] == list(range(run["start_count"])), name
        assert len({extend.ident(r["route"]) for r in mine}) == len(mine), name
        for r in mine:
            k = lay(r["route"], 7)
            assert r["L"] == run["start_length"] and k.score == value(r["L"]) and len(k.cycles) == r["M"], name
            if r["from_run"] is not None:
                assert extend.ident(r["route"]) in found[r["from_run"]], name
                assert SUMMARY["runs"][r["from_run"]]["length"] == r["L"], name


def test_every_start_has_one_line_of_verdicts():
    per = collections.defaultdict(list)
    for r in PER:
        per[r["run"]].append(r)
    for name, run in SUMMARY["runs"].items():
        rs = per[name]
        assert sorted(r["start"] for r in rs) == list(range(run["start_count"])) and run["starts_done"] == len(rs)
        total = collections.Counter()
        for r in rs:
            assert sum(r.get(k, 0) for k in VERDICTS) == r["laid"] and set(r) - set(VERDICTS) == {
                "run", "start", "laid", "sat_limit", "seconds"}, (name, r["start"])
            total.update({k: r.get(k, 0) for k in VERDICTS})
            total["laid"] += r["laid"]
        assert all(total[k] == run[k] for k in VERDICTS + ("laid",)), name
        assert run["sat_limit"] == dict(sorted(collections.Counter(str(r["sat_limit"]) for r in rs).items())), name


def test_every_laid_main_path_lays_at_its_runs_length():
    """lay_each.py writes every main path laid that works or stays open (the dead ones only in the counts)."""
    runs = SUMMARY["runs"]
    sat_limit = {(r["run"], r["start"]): r["sat_limit"] for r in PER}
    count = collections.Counter()
    for r in LAID:
        run = runs[r["run"]]
        assert lay(r["route"], 7).score == value(run["length"]) and r["M"] == M_of(r["route"]), r["run"]
        assert r["rows"] == len(parse(r["route"])) and r["sat_limit"] == sat_limit[(r["run"], r["start"])]
        if r["settle"] == "works":
            assert r["sat"] is None and r["retry"] is None
            count[(r["run"], "works")] += 1
        else:
            # the SAT finisher reads the clock after each 50,000 conflicts, so a case can run past its limit (seconds
            # of wall time, on a busy machine), and one left open has always reached it
            assert r["settle"] == "open" and r["sat"] in ("works", "open")
            assert r["sat"] == "works" or r["sat_seconds"] >= r["sat_limit"] - 0.05
            count[(r["run"], "sat_" + r["sat"])] += 1
            assert r["retry"] is None or (r["sat"] == "open" and r["retry"] in ("works", "dead", "open"))
            assert (r["retry"] is None) == (r["retry_limit"] is None) and r["retry_limit"] in (None, 60, 1800)
            assert r["retry"] != "open" or r["retry_seconds"] >= r["retry_limit"] - 0.05
    assert len({(r["run"], r["start"], r["route"]) for r in LAID}) == len(LAID)
    for name, run in runs.items():
        assert all(count[(name, k)] == run[k] for k in ("works", "sat_works", "sat_open")), name
        retried = [r for r in LAID if r["run"] == name and r["retry"] is not None]
        assert run["retried"] == len(retried)
        assert run["retry"] == dict(sorted(collections.Counter(f"{r['retry']} at {r['retry_limit']} s"
                                                               for r in retried).items())), name


def test_the_working_main_paths_are_those_of_the_runs():
    runs = SUMMARY["runs"]
    got = collections.defaultdict(set)
    for r in LAID:
        if r["settle"] == "works" or r["sat"] == "works" or r["retry"] == "works":
            got[(runs[r["run"]]["length"], extend.ident(r["route"]))].add(r["run"])
    have = {(p["L"], extend.ident(p["route"])): set(p["runs"]) for p in PATHS}
    assert got == have and len(have) == len(PATHS)
    for p in PATHS:
        assert lay(p["route"], 7).score == value(p["L"]) and p["M"] == M_of(p["route"])
        assert p["rows"] == len(parse(p["route"])) and p["joins_4"] == p["route"].count("[4321]")
    for name, run in runs.items():
        mine = [p for p in PATHS if name in p["runs"]]
        assert run["working_main_paths"] == len(mine), name
        assert run["lowest_working_M"] == min((p["M"] for p in mine), default=None), name
    # a working main path can be the main path of a stored start (laid again from another start): the packer's
    # route scan finds it written in the other data files (data/corpus/index.jsonl lists the main path of each string)
    starts = {extend.ident(r["route"]) for r in STARTS if r["from_run"] is None}
    assert all("stored_in" in p for p in PATHS if extend.ident(p["route"]) in starts)


def test_the_sat_finds_hold_for_a_sample():
    works = sorted((r for r in LAID if r["sat"] == "works"), key=lambda r: (r["M"], r["route"]))
    for r in works[:2] + works[-2:]:
        f = finish(r["route"], "full", 60, "cadical195")
        assert f["result"] == "works", r["route"]
        s = build_string(r["route"], f["loops"])
        assert len(s) == SUMMARY["runs"][r["run"]]["length"] and N.is_superpermutation(s, 7)


def test_every_finish_builds_its_string():
    seen = set()
    lists = collections.defaultdict(collections.Counter)
    for p in PATHS:
        assert p["every"] in ("complete", "cap") and (p["finishes"] or "found" in p), p["route"]
        assert ("found" not in p) or p["every"] == "cap"
        lists[str(p["L"])][p["every"]] += 1
        for f in p["finishes"]:
            c = N.canon(build_string(p["route"], f["loops"]))
            assert N.is_superpermutation(c, 7) and len(c) == p["L"]
            if f["new"] is not None:
                assert NEW[f["new"]] == c
                seen.add(f["new"])
        for f in p.get("found", []):    # the strings of finishes the runs found that a capped list does not hold
            if f["new"] is not None:
                assert len(NEW[f["new"]]) == p["L"] and N.is_superpermutation(NEW[f["new"]], 7)
                seen.add(f["new"])
    assert seen == set(range(len(NEW))) and len(NEW) == len(NEW_M) == SUMMARY["new_strings"]
    for L, s in SUMMARY["lengths"].items():
        assert s["lists"] == dict(sorted(lists[L].items())), L
        assert s["new_strings"] == sum(len(c) == int(L) for c in NEW), L
        assert s["found_added"] == sum(len(p.get("found", [])) for p in PATHS if str(p["L"]) == L), L
    assert all(N.canon(c) == c for c in NEW) and len(set(NEW)) == len(NEW)


def test_the_new_strings_are_in_no_other_data_file():
    for L in sorted({len(c) for c in NEW}):
        assert not ({c for c in NEW if len(c) == L} & stored(L)), L
    for p in PATHS:
        assert all(f["held"] == (f["new"] is None) for f in p.get("found", []))


def test_the_census_of_the_new_strings():
    """new_census_M.json: the census M of each new string (the lower of the two directions); the ones at an M where
    every stored string is longer (new_below_frontier) are read again, and a sample of the others."""
    by = collections.Counter(zip(map(len, NEW), NEW_M))
    for L, m, n in SUMMARY["new_below_frontier"]:
        assert by[(L, m)] == n and L < SUMMARY["frontier_before"][str(m)]
    for L, s in SUMMARY["lengths"].items():
        assert s["new_by_M"] == {str(m): n for (l2, m), n in sorted(by.items()) if str(l2) == L}, L
    below = {(L, m) for L, m, n in SUMMARY["new_below_frontier"]}
    pick = [j for j, (c, m) in enumerate(zip(NEW, NEW_M)) if (len(c), m) in below]
    pick += list(range(0, len(NEW), max(1, len(NEW) // 40)))
    for j in sorted(set(pick)):
        assert census(NEW[j])[0] == NEW_M[j], j


def test_the_working_main_paths_stored_elsewhere_are_marked():
    """A working main path written in another data file (the packer read every route of every data file) carries
    the files in stored_in; checked again in the files of main paths of the other issues when the data was packed
    (later notes may find some of these main paths again)."""
    scan = SUMMARY["route_scan"]
    assert scan["stored"] == sum("stored_in" in p for p in PATHS) and scan["read"] <= scan["routes"]
    for p in PATHS:
        if "stored_in" in p:
            assert all((ROOT / f).is_file() for f in p["stored_in"]), p["route"]
    mine = {extend.ident(p["route"]): p.get("stored_in", []) for p in PATHS}
    ms = {M_of(p["route"]) for p in PATHS}
    seen = 0
    files = [ROOT / f for f in SUMMARY["route_scan"]["main_path_files"]]
    assert files and all(f.is_file() and DATA not in f.parents for f in files)
    for f in files:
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
                assert k not in mine or str(f.relative_to(ROOT)) in mine[k], f
    assert seen
