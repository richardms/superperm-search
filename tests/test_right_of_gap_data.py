"""The data of issue 299 (data/right_of_gap): the stored strings of 5,907 and 5,908 just right of the gap in M laid
anew one letter shorter, also in every other spelling their stored classes read as; every working main path finished
in every way."""
import collections
import functools
import gzip
import hashlib
import json
import lzma
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "right_of_gap"
sys.path.insert(0, str(ROOT))
for d in ("between_ends", "sym_chains", "region_walk", "sat_finish", "gather_corpus", "price_walk", "region_control"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import extend  # noqa: E402
import gather as G  # noqa: E402
import lay_spellings as LS  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from superperm.routes import build_string, lay, parse  # noqa: E402

# Put between_ends last again: it has a walk.py of its own, and tests/test_symbol_reinsert.py imports
# experiments/symbol_reinsert/walk.py by name.
BETWEEN = str(ROOT / "experiments" / "between_ends")
while BETWEEN in sys.path:
    sys.path.remove(BETWEEN)
sys.path.append(BETWEEN)

SUMMARY = json.loads((DATA / "right_of_gap_summary.json").read_text())
STARTS = [json.loads(x) for x in lzma.open(DATA / "starts.jsonl.xz", "rt")]
PER = [json.loads(x) for x in lzma.open(DATA / "start_runs.jsonl.xz", "rt")]
LAID = [json.loads(x) for x in lzma.open(DATA / "laid.jsonl.xz", "rt")]
PATHS = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
NEW_M = json.loads((DATA / "new_census_M.json").read_text())
VERDICTS = ("works", "dead", "sat_works", "sat_dead", "sat_open")
TOKEN = re.compile(r"\d|\[\d+\]")
RUNS = SUMMARY["runs"]
# the stored starts: length, census M from, to, the first n laid (None: all)
STORED = {"u7_6": (5907, 300, 349, 509), "a7_6": (5907, 300, 349, 509), "u8_7": (5908, 300, 399, None),
          "a8_7": (5908, 300, 399, None)}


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


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


@functools.lru_cache(maxsize=None)
def words_of(f, L):
    """The words of L letters 1 to 7 in the texts of a data file, in order."""
    pat = SS.Runs(L)
    return tuple(w for t in SS.texts(ROOT / f) for w in pat.findall(t))


def class_of(at):
    """A stored class (its canonical form): the K-th word of L letters in the file, as [file, L, K]."""
    f, L, k = at
    return N.canon(words_of(f, L)[k])


@functools.lru_cache(maxsize=None)
def words():
    """The words of 5,905 to 5,916 letters in every other file of data/, read once (`SS.texts(p, DATA)`: lines of
    data/corpus gathered from data/right_of_gap do not count)."""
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


def starts_of(run):
    rs = [r for r in STARTS if r["run"] == run]
    assert [r["i"] for r in rs] == list(range(len(rs))), run
    return rs


def test_the_starts_are_the_stored_main_paths_right_of_the_gap():
    """u7_6 and a7_6: one main path each (`extend.ident`) of the stored classes of 5,907 with census M from 300 to
    349, the first 509 by M and route; u8_7 and a8_7: those of 5,908 with M from 300 to 399.  The route is the census
    reading of the main path's first class by sha256, held where held_at says; every class of the main path is where
    class_at says, reads as the main path, and gives the spellings listed."""
    for a, b in (("u7_6", "a7_6"), ("u8_7", "a8_7")):
        assert [(r["M"], r["route"]) for r in starts_of(a)] == [(r["M"], r["route"]) for r in starts_of(b)]
        rs = starts_of(b)
        L, lo, hi, first = STORED[b]
        assert [(r["M"], r["route"]) for r in rs] == sorted((r["M"], r["route"]) for r in rs)
        assert len({extend.ident(r["route"]) for r in rs}) == len(rs) == RUNS[b]["starts_laid"]
        assert RUNS[b]["start_main_paths"] == len(rs) if first is None else first == len(rs)
        assert all(lo <= r["M"] <= hi and r["L"] == L for r in rs)
        for r in rs[:: max(1, len(rs) // 25)]:
            cs = [class_of(at) for at in r["class_at"]]
            assert len(set(cs)) == len(cs) == r["classes"] and class_of(r["held_at"]) == cs[0]
            assert [sha(c) for c in cs] == sorted(sha(c) for c in cs) and census(cs[0]) == (r["M"], r["route"])
            for c in cs:
                assert any(g and extend.ident(g[0]) == extend.ident(r["route"])
                           for g in (G.main_path_of(c), G.main_path_of(c[::-1])))
            assert LS.spellings(r["route"], cs) == r["spellings"]
            assert not r["held_at"][0].startswith("data/corpus/") and r["held_at"][1] == L
            assert all((ROOT / f).is_file() for f in r["held_in"]) and r["held_at"][0] in r["held_in"]
    for r in STARTS:
        k = lay(r["route"], 7)
        assert k.score == value(r["L"]) and len(k.cycles) == r["M"] and r["rows"] == len(parse(r["route"])), r
        assert r["joins_4"] == r["route"].count("[4321]")
    # 5,907: all those with M up to 315 and some at 320 were laid
    m7 = [r["M"] for r in starts_of("u7_6")]
    assert max(m7) == 320 and SUMMARY["starts"]["u7_6"]["M"] == {str(m): m7.count(m) for m in sorted(set(m7))}


def test_no_stored_main_path_in_the_range_is_left_out():
    """A sample of the stored classes of 5,907 and 5,908 in the folders that held the starts' classes when the data
    was packed (the packer read every file of data/; later notes write folders of their own): each with census M in
    the range of the starts laid reads as a start's main path."""
    folders = SUMMARY["start_folders"]
    assert folders and not any(f.startswith("data/corpus") for f in folders)
    idents = {L: {extend.ident(r["route"]) for r in STARTS if r["run"] in STORED and r["L"] == L} for L in (5907, 5908)}
    top = {5907: 315, 5908: 399}     # 5,907: every main path up to M 315 laid, some at 320
    pat = SS.Runs(5907, 5908)
    seen = collections.Counter()
    for f in folders:
        for p in sorted((ROOT / f).rglob("*")):
            if not p.is_file():
                continue
            cs = sorted({N.canon(w) for t in SS.texts(p, DATA) for w in pat.findall(t) if len(set(w)) == 7},
                        key=sha)
            for c in cs[:: max(1, len(cs) // 40)]:
                got = census(c)
                if got and 300 <= got[0] <= top[len(c)]:
                    assert extend.ident(got[1]) in idents[len(c)], (p, got[0])
                    seen[len(c)] += 1
    assert seen[5907] and seen[5908]


def test_the_later_starts_are_the_working_main_paths_of_5907():
    """v7_6: every working main path of 5,907 that u8_7 and a8_7 found, once, by M and route."""
    mine = starts_of("v7_6")
    want = {extend.ident(p["route"]) for p in PATHS if p["L"] == 5907 and {"u8_7", "a8_7"} & set(p["runs"])}
    assert {extend.ident(r["route"]) for r in mine} == want and len(mine) == len(want)
    assert [(r["M"], r["route"]) for r in mine] == sorted((r["M"], r["route"]) for r in mine)
    assert all(r["L"] == 5907 and r["from_runs"] == ["u8_7", "a8_7"] for r in mine)


def test_every_start_has_one_line_of_verdicts():
    per = collections.defaultdict(list)
    for r in PER:
        per[r["run"]].append(r)
    for name, run in RUNS.items():
        rs = per[name]
        cut = [r["i"] for r in starts_of(name) if r["cut"]]
        assert sorted([r["start"] for r in rs] + cut) == list(range(run["starts_laid"]))
        assert run["starts_done"] == len(rs) and run["starts_cut"] == len(cut)
        total = collections.Counter()
        keys = {"run", "start", "laid", "sat_limit", "seconds"}
        if run["tool"] == "lay_spellings":
            keys |= {"spellings", "by_loops"}
        for r in rs:
            assert sum(r.get(k, 0) for k in VERDICTS) == r["laid"] and set(r) - set(VERDICTS) == keys, (name, r)
            assert r["sat_limit"] == run["sat_limit"]
            if run["tool"] == "lay_spellings":
                assert 0 <= r["by_loops"] <= r["laid"] and (r["laid"] == 0 or r["spellings"])
                assert r["spellings"] == len(starts_of(name)[r["start"]]["spellings"])
                total["by_loops"] += r["by_loops"]
                total["with_spellings"] += r["spellings"] > 0
            total.update({k: r.get(k, 0) for k in VERDICTS})
            total["laid"] += r["laid"]
        assert all(total[k] == run[k] for k in VERDICTS + ("laid",)), name
        if run["tool"] == "lay_spellings":
            assert total["by_loops"] == run["by_loops"] and total["with_spellings"] == run["with_spellings"], name


def test_every_laid_main_path_lays_at_its_runs_length():
    """The runs write every main path laid that works or stays open (the dead ones only in the counts)."""
    count = collections.Counter()
    for r in LAID:
        run = RUNS[r["run"]]
        assert lay(r["route"], 7).score == value(run["length"]) and r["M"] == M_of(r["route"]), r["run"]
        assert r["rows"] == len(parse(r["route"])) and r["sat_limit"] == run["sat_limit"]
        assert ("why" in r) == (run["tool"] == "lay_spellings") and r.get("why") in (None, "key", "loops")
        assert r.get("start_cut", False) == starts_of(r["run"])[r["start"]]["cut"]
        if r["settle"] == "works":
            assert r["sat"] is None and r["retry"] is None
            key = "works"
        else:
            # the SAT finisher reads the clock after each 50,000 conflicts, so a case can run past its limit (seconds
            # of wall time, on a busy machine), and one left open has always reached it
            assert r["settle"] == "open" and r["sat"] in ("works", "open")
            assert r["sat"] == "works" or r["sat_seconds"] >= r["sat_limit"] - 0.05
            key = "sat_" + r["sat"]
            assert r["retry"] is None or (r["sat"] == "open" and r["retry"] in ("works", "dead", "open"))
            assert (r["retry"] is None) == (r["retry_limit"] is None) == ("tries" not in r)
            assert r["retry"] != "open" or r["retry_seconds"] >= r["retry_limit"] - 0.05
            if "tries" in r:    # 60 s first; a longer try only where the one before left it open
                t = r["tries"]
                assert t[0]["limit"] == 60 and [x["limit"] for x in t] == sorted({x["limit"] for x in t})
                assert all(x["result"] == "open" for x in t[:-1])
                assert (t[-1]["result"], t[-1]["seconds"], t[-1]["limit"]) == (
                    r["retry"], r["retry_seconds"], r["retry_limit"])
        if not r.get("start_cut"):
            count[(r["run"], key)] += 1
    assert len({(r["run"], r["start"], r["route"]) for r in LAID}) == len(LAID)
    for name, run in RUNS.items():
        assert all(count[(name, k)] == run[k] for k in ("works", "sat_works", "sat_open")), name
        assert run["rows_of_cut_starts"] == sum(1 for r in LAID if r["run"] == name and r.get("start_cut"))
        retried = [r for r in LAID if r["run"] == name and r["retry"] is not None]
        assert run["retried"] == len(retried)
        assert run["retry"] == dict(sorted(collections.Counter(f"{r['retry']} at {r['retry_limit']:g} s"
                                                               for r in retried).items())), name


def test_the_working_main_paths_are_those_of_the_runs():
    got = collections.defaultdict(set)
    for r in LAID:
        if r["settle"] == "works" or r["sat"] == "works" or r["retry"] == "works":
            got[(RUNS[r["run"]]["length"], extend.ident(r["route"]))].add(r["run"])
    have = {(p["L"], extend.ident(p["route"])): set(p["runs"]) for p in PATHS}
    assert got == have and len(have) == len(PATHS)
    for p in PATHS:
        assert lay(p["route"], 7).score == value(p["L"]) and p["M"] == M_of(p["route"])
        assert p["rows"] == len(parse(p["route"])) and p["joins_4"] == p["route"].count("[4321]")
    for name, run in RUNS.items():
        mine = {extend.ident(r["route"]): r["M"] for r in LAID if r["run"] == name and (
            r["settle"] == "works" or r["sat"] == "works" or r["retry"] == "works")}
        assert run["working_main_paths"] == len(mine), name
        assert run["working_M"] == {str(m): c for m, c in sorted(collections.Counter(mine.values()).items())}, name


def test_every_finish_builds_its_string():
    seen = set()
    lists = collections.defaultdict(collections.Counter)
    for p in PATHS:
        assert p["every"] == "complete" and p["finishes"], p["route"]
        lists[str(p["L"])][p["every"]] += 1
        for f in p["finishes"]:
            c = N.canon(build_string(p["route"], f["loops"]))
            assert N.is_superpermutation(c, 7) and len(c) == p["L"]
            if f["new"] is not None:
                assert NEW[f["new"]] == c
                seen.add(f["new"])
    assert seen == set(range(len(NEW))) and len(NEW) == len(NEW_M) == SUMMARY["new_strings"]
    for L, s in SUMMARY["lengths"].items():
        assert s["lists"] == dict(sorted(lists[L].items())), L
        assert s["new_strings"] == sum(len(c) == int(L) for c in NEW), L
        assert s["strings"] == sum(len(p["finishes"]) for p in PATHS if str(p["L"]) == L), L
    assert all(N.canon(c) == c for c in NEW) and len(set(NEW)) == len(NEW)
    assert NEW == sorted(NEW, key=lambda c: (len(c), sha(c)))


def test_the_new_strings_are_in_no_other_data_file():
    for L in sorted({len(c) for c in NEW}):
        assert not ({c for c in NEW if len(c) == L} & stored(L)), L
    for p in PATHS:     # a finish that is not new is stored
        for f in p["finishes"]:
            if f["new"] is None:
                assert N.canon(build_string(p["route"], f["loops"])) in stored(p["L"]), p["route"]


def test_the_census_of_the_new_strings():
    """new_census_M.json: the census M of each new string (the lower of the two directions); those at an M where
    every stored string is longer (new_below_frontier) or as short (new_as_short_as_frontier) are read again, and a
    sample of the others."""
    by = collections.Counter(zip(map(len, NEW), NEW_M))
    front = {int(m): L for m, L in SUMMARY["frontier_before"].items()}
    assert SUMMARY["new_below_frontier"] == sorted([L, m, c] for (L, m), c in by.items() if L < front.get(m, 99999))
    assert SUMMARY["new_as_short_as_frontier"] == sorted([L, m, c] for (L, m), c in by.items() if L == front.get(m))
    for L, s in SUMMARY["lengths"].items():
        assert s["new_by_M"] == {str(m): n for (l2, m), n in sorted(by.items()) if str(l2) == L}, L
    edge = {(L, m) for L, m, c in SUMMARY["new_below_frontier"] + SUMMARY["new_as_short_as_frontier"]}
    pick = [j for j, (c, m) in enumerate(zip(NEW, NEW_M)) if (len(c), m) in edge][:: 7]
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
    files = [ROOT / f for f in scan["main_path_files"]]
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
