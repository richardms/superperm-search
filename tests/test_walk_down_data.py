"""The data of issue 308 (data/walk_down): the walk down into the band of M 420 to 600 from the Pantone side.  Round 1
lays the ends of the stored main paths at the Pantone side's low edge anew with a ceiling on M (`lay_down.py`), round
2 walks down one level of M at a time from the working ones (`walk_down.py`), deeper tries lay the lowest ones with
more rows cut, and every finish of every working main path is listed."""
import collections
import functools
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
DATA = ROOT / "data" / "walk_down"
sys.path.insert(0, str(ROOT))
for d in ("between_ends", "sym_chains", "region_walk", "gather_corpus", "cross_finish", "region_control"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import every as EV  # noqa: E402
import extend  # noqa: E402
import gather as G  # noqa: E402
import lay_down as LD  # noqa: E402
import lay_up as LU  # noqa: E402
import region as RG  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from chains import join_codes  # noqa: E402
from superperm.routes import build_string, lay, parse  # noqa: E402

# Put between_ends last again: it has a walk.py of its own, and tests/test_symbol_reinsert.py imports
# experiments/symbol_reinsert/walk.py by name.
BETWEEN = str(ROOT / "experiments" / "between_ends")
while BETWEEN in sys.path:
    sys.path.remove(BETWEEN)
sys.path.append(BETWEEN)

SUMMARY = json.loads((DATA / "walk_down_summary.json").read_text())
RUNS = json.loads((DATA / "runs.json").read_text())
STARTS = [json.loads(x) for x in lzma.open(DATA / "starts.jsonl.xz", "rt")]
PATHS = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
FINS = [json.loads(x) for x in lzma.open(DATA / "finishes.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
NEW_M = json.loads((DATA / "new_census_M.json").read_text())
TOKEN = re.compile(r"\d|\[\d+\]")
EDGE = {"p6_edge": (5906, 635, 645), "p7_edge": (5907, 620, 630), "p8_edge": (5908, 605, 615)}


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
def built():
    """route -> the length of the string its finish in main_paths builds."""
    out = {}
    for p in PATHS:
        s = build_string(p["route"], p["loops"])
        assert s is not None and N.is_superpermutation(s, 7), p["route"][:40]
        out.setdefault(p["route"], len(s))
    return out


@functools.lru_cache(maxsize=None)
def words_of(f, n):
    """The words of n letters 1 to 7 in the texts of a data file, in order."""
    pat = re.compile(r"(?<![0-9])[1-7]{%d}(?![0-9])" % n)
    return tuple(w for t in SS.texts(ROOT / f) for w in pat.findall(t))


def class_of(at):
    """A stored class (its canonical form): the K-th word of n letters in the file, as [file, n, K]."""
    f, n, k = at
    return N.canon(words_of(f, n)[k])


@functools.lru_cache(maxsize=None)
def stored(n):
    """The classes of n letters in every other file of data/ (`SS.texts(p, DATA)`: lines of data/corpus gathered from
    data/walk_down do not count)."""
    pat = re.compile(r"(?<![0-9])[1-7]{%d}(?![0-9])" % n)
    out = set()
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and DATA not in p.parents:
            for t in SS.texts(p, DATA):
                out.update(w for w in pat.findall(t) if len(set(w)) == 7)
    return frozenset(N.canon(w) for w in out if N.is_superpermutation(w, 7))


def starts_of(name):
    return [s for s in STARTS if s["set"] == name]


def test_the_starts_at_the_edge_are_stored_main_paths():
    """Each start is one main path (`extend.ident`) of stored classes of its length whose census M (the lower of the
    two directions) lies in its set's range; each of its classes is where class_at says (outside data/corpus), and a
    sample reads as the main path."""
    for name, (n, lo, hi) in EDGE.items():
        rows = starts_of(name)
        assert [s["i"] for s in rows] == list(range(len(rows))) and len(rows) == SUMMARY["starts"][name]
        assert len({extend.ident(s["route"]) for s in rows}) == len(rows)
        for s in rows:
            assert s["L"] == n and lo <= s["M"] <= hi and len(lay(s["route"], 7).cycles) == s["M"]
            assert lay(s["route"], 7).score == 5 * (5908 - n)
            assert len(s["class_at"]) == s["classes"] >= 1
            assert not any(at[0].startswith("data/corpus/") for at in s["class_at"])
            assert all((ROOT / f).is_file() for f in s["held_in"]) and s["class_at"][0][0] in s["held_in"]
        for s in rows[:: max(1, len(rows) // 6)]:
            cs = [class_of(at) for at in s["class_at"]]
            assert len(set(cs)) == len(cs) and [sha(c) for c in cs] == sorted(sha(c) for c in cs)
            for c in cs[:2]:
                got = census(c)
                assert len(c) == n and got[0] == s["M"] and extend.ident(got[1]) == extend.ident(s["route"])


def test_no_stored_main_path_at_the_edge_is_left_out():
    """A sample of the stored classes in the folders that held the starts' classes when the data was packed (later
    notes write folders of their own): each of a set's length with census M in its range reads as one of its starts."""
    folders = SUMMARY["start_folders"]
    assert folders == sorted({"/".join(f.split("/")[:2]) for s in STARTS for f in s["held_in"]})
    assert folders and not any(f.startswith("data/corpus") for f in folders)
    seen = 0
    for name, (n, lo, hi) in EDGE.items():
        idents = {extend.ident(s["route"]) for s in starts_of(name)}
        pat = re.compile(r"(?<![0-9])[1-7]{%d}(?![0-9])" % n)
        for f in folders:
            for p in sorted((ROOT / f).rglob("*")):
                if not p.is_file():
                    continue
                cs = sorted({N.canon(w) for t in SS.texts(p, DATA) for w in pat.findall(t) if len(set(w)) == 7},
                            key=sha)
                for c in cs[:: max(1, len(cs) // 3)]:
                    got = census(c)
                    if got and lo <= got[0] <= hi:
                        assert extend.ident(got[1]) in idents, (p, name, got[0])
                        seen += 1
    assert seen


def test_round_one_summaries_add_up():
    """One summary a start, every start of its set: each main path laid is above the ceiling or decided; those that
    work are in main_paths, of the run's length and at most the ceiling."""
    for r in RUNS["round1"]:
        assert r["first"] == 0 and r["last"] == len(starts_of(r["starts"]))
        assert [s["start"] for s in r["summaries"]] == list(range(r["first"], r["last"]))
        assert r["length"] == EDGE[r["starts"]][0] - r["delta"] // 5
        mine = [p for p in PATHS if p["run"] == r["run"]]
        for s in r["summaries"]:
            v = s["summary"]
            assert s["extensions"] == s["above"] + sum(v.values()) == s["above"] + sum(s["decided_by_M"].values())
            assert all(int(m) <= r["max_M"] for m in s["decided_by_M"])
            w = [p for p in mine if p["start"] == s["start"]]
            assert len(w) == v.get("works", 0) + v.get("sat_works", 0) and set(v) <= {"dead", "works", "sat_dead",
                                                                                        "sat_works"}
        got = SUMMARY["round1"][r["run"]]
        assert got["laid"] == sum(s["extensions"] for s in r["summaries"]) and got["working"] == len(mine)
        assert all(p["M"] <= r["max_M"] and built()[p["route"]] == r["length"] for p in mine)
    # only d7_8 (5,907 laid one letter longer) works, at M 605 to 615; none below 605
    assert {r: v["working"] > 0 for r, v in SUMMARY["round1"].items()} == {
        "d8_8": False, "d8_9": False, "d7_8": True, "d7_7": False, "d6_7": False, "d6_6": False}
    assert min(p["M"] for p in PATHS) == 605


def quiet_starts():
    """Round 1 starts decided by settle alone (no SAT case, so no clock in the verdicts), the quickest of each run."""
    out = []
    for r in RUNS["round1"]:
        q = [s for s in r["summaries"] if set(s["summary"]) <= {"dead", "works"} and s["seconds"] < 2]
        out += [(r["run"], s["start"]) for s in sorted(q, key=lambda s: s["seconds"])[:1]]
    return out


@pytest.mark.parametrize("run,start", quiet_starts())
def test_a_start_laid_again_gives_the_same(run, start):
    r = next(x for x in RUNS["round1"] if x["run"] == run)
    s = next(x for x in r["summaries"] if x["start"] == start)
    route = starts_of(r["starts"])[start]["route"]
    rows, summ = LD.lay_start(route, r["L"], r["delta"], join_codes(r["joins"]), r["strip"], r["cap"],
                              r["seconds"], r["max_M"], start)
    assert {k: v for k, v in summ.items() if k != "seconds"} == {k: v for k, v in s.items() if k != "seconds"}
    assert [x["route"] for x in rows] == [p["route"] for p in PATHS if p["run"] == run and p["start"] == start]


def test_round_two_tries_add_up():
    """Each walk tries every working main path of round 1 once (one route of each), laid to its target length with M
    590 to 600 decided: every main path decided is dead."""
    d78 = {extend.ident(p["route"]) for p in PATHS if p["run"] == "d7_8"}
    for r in RUNS["round2"]:
        tries = r["tries"]
        assert {extend.ident(t["route"]) for t in tries} == d78 and len(tries) == len(d78)
        for t in tries:
            assert t["length"] == 5908 == built()[t["route"]] and t["delta"] == -5 * (r["T"] - 5908)
            assert t["from_M"] == len(lay(t["route"], 7).cycles) and (t["lo"], t["hi"]) == (590, 600)
            v = t["summary"]
            assert t["extensions"] == t["outside"] + sum(v.values()) == t["outside"] + sum(t["decided_by_M"].values())
            assert set(v) <= {"dead", "sat_dead"} and all(590 <= int(m) <= 600 for m in t["decided_by_M"])
        got = SUMMARY["round2"][r["run"]]
        assert got["tries"] == len(tries) and got["working"] == 0
        assert got["decided"] == sum(sum(t["summary"].values()) for t in tries)


def counted(route, L, delta, strip, lo, hi):
    count = {"extensions": 0}
    by = collections.Counter(len(lay(e, 7).cycles) for e in LU.candidates([route], L, delta, join_codes("all3"),
                                                                          strip, count))
    return count["extensions"], {str(m): c for m, c in sorted(by.items()) if lo <= m <= hi}


def test_a_try_is_counted_again():
    """The quickest try of each walk and of each deeper run: the main paths laid again (`lay_up.candidates`, no
    verdicts), counted in and outside its window of M."""
    for r in RUNS["round2"]:
        t = min(r["tries"], key=lambda t: t["extensions"])
        assert counted(t["route"], r["L"], t["delta"], r["strip"], t["lo"], t["hi"]) == (t["extensions"],
                                                                                           t["decided_by_M"])
    for r in RUNS["deeper"]:
        t = min(r["routes"], key=lambda t: t["extensions"])
        assert counted(t["route"], r["L"], r["delta"], r["strip"], r["lo"], r["hi"]) == (t["extensions"],
                                                                                           t["decided_by_M"])


def test_the_deeper_tries():
    """The 8 working routes of 5,908 at M 605 (4 main paths), each laid with more rows cut: every main path decided is
    dead."""
    low = sorted({p["route"] for p in PATHS if p["M"] == 605})
    assert len(low) == 8 and len({extend.ident(r) for r in low}) == 4
    for r in RUNS["deeper"]:
        assert [t["route"] for t in r["routes"]] == low and r["length"] == 5908 - r["delta"] // 5
        for t in r["routes"]:
            v = t["summary"]
            assert t["extensions"] == t["outside"] + sum(v.values()) == t["outside"] + sum(t["decided_by_M"].values())
            assert set(v) <= {"dead", "sat_dead"} and t["works"] == 0
            assert all(r["lo"] <= int(m) <= r["hi"] for m in t["decided_by_M"])
        assert SUMMARY["deeper"][r["run"]]["decided"] == sum(sum(t["summary"].values()) for t in r["routes"])


def test_every_working_main_path_works():
    """The finish each line gives (its loops) builds a superpermutation of the run's length; M and rows as written;
    a sample settles again."""
    want = {r["run"]: r["length"] for r in RUNS["round1"]}
    for p in PATHS:
        k = lay(p["route"], 7)
        assert len(k.cycles) == p["M"] and len(parse(p["route"])) == p["rows"]
        assert built()[p["route"]] == want[p["run"]] and (p["settle"] == "works" or p["sat"] == "works")
    for p in PATHS[:: max(1, len(PATHS) // 20)]:
        if p["settle"] == "works":
            assert extend.settle(p["route"], 7, 0, 10000)[0] == "works"


def test_every_working_route_is_finished_every_way():
    """finishes.jsonl.xz: every different working route once (each spelling: another spelling can allow other
    loops), with every finish (every.py; complete: the list is proved whole); a sample listed again."""
    routes = list(dict.fromkeys(p["route"] for p in PATHS))
    assert [f["route"] for f in FINS] == routes and SUMMARY["routes"] == len(routes)
    assert all(f["every"] == "complete" and f["finishes"] == len(f["strings"]) >= 1 for f in FINS)
    for f in FINS[:: max(1, len(FINS) // 8)] + [f for f in FINS if f["M"] == 605]:
        e = EV.every(f["route"], cap=50_000_000, most=100_000)
        assert e["result"] == f["every"] and sorted(map(sorted, e["finishes"])) == sorted(
            sorted(s["loops"]) for s in f["strings"]), f["route"][:40]
    assert SUMMARY["strings"] == sum(f["finishes"] for f in FINS)


def test_every_new_string_is_built_and_new():
    seen = set()
    for f in FINS:
        for x in f["strings"]:
            c = N.canon(build_string(f["route"], x["loops"]))
            assert len(c) == x["L"] == built()[f["route"]]
            if x["new"]:
                assert c == NEW[x["k"]]
                seen.add(x["k"])
            else:
                assert c in stored(len(c))
    assert seen == set(range(len(NEW))) and len(NEW) == len(NEW_M) == SUMMARY["new_strings"]
    assert all(N.canon(c) == c and N.is_superpermutation(c, 7) for c in NEW)
    assert NEW == sorted(set(NEW))
    for n in {len(c) for c in NEW}:
        assert not ({c for c in NEW if len(c) == n} & stored(n))


def first_M(s):
    """M as issue 257 (docs/band.md) reads it: from the order of first occurrences, M = 720 - 5 X, X the visits to
    1-cycles beyond one each."""
    route = RG.route_of(s, 7)
    w = [RG.weight(p, q) for p, q in zip(route, route[1:])]
    return 720 - 5 * (1 + sum(1 for k in w if k >= 2) - 720)


def test_the_census_of_the_new_strings():
    """new_census_M.json: the census M of each new string (the lower of the two directions), as the finishes say; the
    lowest and a sample read again, also by first occurrences both ways (issue 257's reading), which gives the same M.
    Before this note the only stored strings of 5,905 to 5,916 letters with census M from 421 to 604 were issue 303's
    (data/band_walk, M 425 to 450)."""
    assert SUMMARY["new_by_census_M"] == {str(m): c for m, c in sorted(collections.Counter(NEW_M).items())}
    assert SUMMARY["stored_in_band_folders"] == ["data/band_walk"]
    assert max(m for m, k in SUMMARY["stored_in_band"]) == 450
    assert SUMMARY["first_occurrences_read_as_census"] and min(NEW_M) == 605
    for f in FINS:
        for x in f["strings"]:
            assert x["first_M"] == [x["census_M"]] and (not x["new"] or NEW_M[x["k"]] == x["census_M"])
    pick = {j for j, m in enumerate(NEW_M) if m == min(NEW_M)} | set(range(0, len(NEW), max(1, len(NEW) // 12)))
    for j in sorted(pick):
        assert census(NEW[j])[0] == NEW_M[j] == first_M(NEW[j]) == first_M(NEW[j][::-1]), j
