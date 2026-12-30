"""The data of issue 303 (data/band_walk): the walk up into the band of M 420 to 600 from the record's side.  Round 1
lays the ends of stored main paths at the band's edge anew with a floor on M (`lay_up.py`), round 3 walks up one
level of M at a time from the working ones (`band_walk.py`), every finish of every working main path is listed, and
round 2 re-solved regions of the stored 5,906 at the edge (`loop_wall.py sweep`)."""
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
DATA = ROOT / "data" / "band_walk"
sys.path.insert(0, str(ROOT))
for d in ("between_ends", "sym_chains", "region_walk", "gather_corpus", "cross_finish", "region_control"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import every as EV  # noqa: E402
import extend  # noqa: E402
import gather as G  # noqa: E402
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

SUMMARY = json.loads((DATA / "band_walk_summary.json").read_text())
RUNS = json.loads((DATA / "runs.json").read_text())
STARTS = [json.loads(x) for x in lzma.open(DATA / "starts.jsonl.xz", "rt")]
PATHS = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
FINS = [json.loads(x) for x in lzma.open(DATA / "finishes.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
NEW_M = json.loads((DATA / "new_census_M.json").read_text())
SWEEPS = [json.loads(x) for x in lzma.open(DATA / "sweeps.jsonl.xz", "rt")]
TOKEN = re.compile(r"\d|\[\d+\]")
EDGE = {"s5_edge": (5905, 400, 410), "s6_edge": (5906, 410, 415), "s6_edge2": (5906, 405, 415),
        "s7_edge": (5907, 400, 420)}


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


def length(route):
    return built()[route]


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
def stored_all():
    """The classes of 5,905 to 5,916 letters in every other file of data/, by length (`SS.texts(p, DATA)`: lines of
    data/corpus gathered from data/band_walk do not count)."""
    pat = re.compile(r"(?<![0-9])[1-7]{5905,5916}(?![0-9])")
    out = set()
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and DATA not in p.parents:
            for t in SS.texts(p, DATA):
                for w in set(pat.findall(t)):
                    if len(set(w)) == 7:
                        out.add(w)
    by = collections.defaultdict(set)
    for w in out:
        if N.is_superpermutation(w, 7):
            by[len(w)].add(N.canon(w))
    return {n: frozenset(cs) for n, cs in by.items()}


def stored(n):
    return stored_all().get(n, frozenset())


def starts_of(name):
    return [s for s in STARTS if s["set"] == name]


def test_the_starts_at_the_edge_are_stored_main_paths():
    """Each start of the edge sets is one main path (`extend.ident`) of stored classes of its length whose census M (the
    lower of the two directions) lies in the set's range; each of its classes is where class_at says (outside
    data/corpus), and a sample reads as the main path."""
    for name, (n, lo, hi) in EDGE.items():
        rows = starts_of(name)
        assert [s["i"] for s in rows] == list(range(len(rows))) and len(rows) == SUMMARY["starts"][name]
        assert len({extend.ident(s["route"]) for s in rows}) == len(rows)
        for s in rows:
            assert s["L"] == n and lo <= s["M"] <= hi and len(lay(s["route"], 7).cycles) == s["M"]
            assert len(s["class_at"]) == s["classes"] >= 1
            assert not any(at[0].startswith("data/corpus/") for at in s["class_at"])
            assert all((ROOT / f).is_file() for f in s["held_in"]) and s["class_at"][0][0] in s["held_in"]
        for s in rows[:: max(1, len(rows) // 6)] + [s for s in rows if s["M"] % 5]:
            cs = [class_of(at) for at in s["class_at"]]
            assert len(set(cs)) == len(cs) and [sha(c) for c in cs] == sorted(sha(c) for c in cs)
            for c in cs[:3]:
                got = census(c)
                assert len(c) == n and got[0] == s["M"] and extend.ident(got[1]) == extend.ident(s["route"])


def test_no_stored_main_path_at_the_edge_is_left_out():
    """A sample of the stored classes in the folders that held the starts' classes when the data was packed (later
    notes write folders of their own): each of a set's length with census M in its range reads as one of its starts."""
    folders = SUMMARY["start_folders"]
    assert folders == sorted({"/".join(f.split("/")[:2]) for name in EDGE for s in starts_of(name)
                              for f in s["held_in"]})
    assert folders and not any(f.startswith("data/corpus") for f in folders)
    seen = 0
    for n in (5905, 5906, 5907):
        sets = [(name, lo, hi) for name, (m, lo, hi) in EDGE.items() if m == n]
        idents = {name: {extend.ident(s["route"]) for s in starts_of(name)} for name, _, _ in sets}
        pat = re.compile(r"(?<![0-9])[1-7]{%d}(?![0-9])" % n)
        for f in folders:
            for p in sorted((ROOT / f).rglob("*")):
                if not p.is_file():
                    continue
                cs = sorted({N.canon(w) for t in SS.texts(p, DATA) for w in pat.findall(t) if len(set(w)) == 7},
                            key=sha)
                for c in cs[:: max(1, len(cs) // 4)]:
                    got = census(c)
                    for name, lo, hi in sets:
                        if got and lo <= got[0] <= hi:
                            assert extend.ident(got[1]) in idents[name], (p, name, got[0])
                            seen += 1
    assert seen


def test_round_one_summaries_add_up():
    """One summary a start: every main path laid is below the floor or decided; those that work are in main_paths.
    Each run lays a whole start set but the starts it names as not laid (r1_7s4: the 21 of 5,907 at M 400 to 407)."""
    for r in RUNS["round1"]:
        assert [s["start"] for s in r["summaries"]] == list(range(r["first"], r["last"]))
        assert sorted(list(range(r["first"], r["last"])) + r["not_laid"]) == list(range(len(starts_of(r["starts"]))))
        assert all(starts_of(r["starts"])[i]["M"] < min(starts_of(r["starts"])[j]["M"]
                                                        for j in range(r["first"], r["last"])) for i in r["not_laid"])
        mine = [p for p in PATHS if p["run"] == r["run"]]
        for s in r["summaries"]:
            v = s["summary"]
            assert s["extensions"] == s["below"] + sum(v.values()) == s["below"] + sum(s["decided_by_M"].values())
            assert all(int(m) >= r["min_M"] for m in s["decided_by_M"])
            w = [p for p in mine if p["start"] == s["start"]]
            assert len(w) == v.get("works", 0) + v.get("sat_works", 0) and set(v) <= {"dead", "works", "sat_dead",
                                                                                        "sat_works"}
        got = SUMMARY["round1"][r["run"]]
        assert got["laid"] == sum(s["extensions"] for s in r["summaries"]) and got["working"] == len(mine)
        assert all(p["M"] >= r["min_M"] and length(p["route"]) == r["length"] for p in mine)


def quiet_starts():
    """Round 1 starts decided by settle alone (no SAT case, so no clock in the verdicts), the quickest few."""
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
    rows, summ = LU.lay_start(route, r["L"], r["delta"], join_codes(r["joins"]), r["strip"], r["cap"],
                              r["seconds"], r["min_M"], start)
    assert {k: v for k, v in summ.items() if k != "seconds"} == {k: v for k, v in s.items() if k != "seconds"}
    assert [x["route"] for x in rows] == [p["route"] for p in PATHS if p["run"] == run and p.get("start") == start]


def test_round_three_tries_add_up():
    """Each try lays one main path anew one step up (its DELTA from its length to the target T); only M in [lo, hi]
    is decided; the working ones are in main_paths and are of length T."""
    tries = RUNS["tries"]
    assert [t["try"] for t in tries] == list(range(len(tries)))
    for t in tries:
        assert t["delta"] == -5 * (t["T"] - t["length"]) and t["length"] == length(t["route"])  # a working one
        assert t["from_M"] == len(lay(t["route"], 7).cycles)
        v = t["summary"]
        assert t["extensions"] == t["outside"] + sum(v.values()) == t["outside"] + sum(t["decided_by_M"].values())
        assert all(t["lo"] <= int(m) and (t["hi"] is None or int(m) <= t["hi"]) for m in t["decided_by_M"])
        w = [p for p in PATHS if p.get("try") == t["try"]]
        assert len(w) == v.get("works", 0) + v.get("sat_works", 0)
        assert all(length(p["route"]) == t["T"] and t["lo"] <= p["M"] for p in w)
    for r in RUNS["round3"]:
        assert r["tries"] == sum(1 for t in tries if t["run"] == r["run"])


def test_a_try_is_counted_again():
    """The quickest try of the walk at 5,908: the main paths laid again (`lay_up.candidates`, no verdicts), counted
    in and outside its window of M."""
    t = min((t for t in RUNS["tries"] if t["T"] == 5908), key=lambda t: t["extensions"])
    count = {"extensions": 0}
    by = collections.Counter(len(lay(e, 7).cycles) for e in LU.candidates([t["route"]], t["L"], t["delta"],
                                                                          join_codes("all3"), t["strip"], count))
    assert count["extensions"] == t["extensions"]
    inside = {m: c for m, c in by.items() if t["lo"] <= m and (t["hi"] is None or m <= t["hi"])}
    assert {str(m): c for m, c in sorted(inside.items())} == t["decided_by_M"]


def test_every_working_main_path_works():
    """The finish each line gives (its loops) builds a superpermutation of the main path's length; M and rows as
    written; each working main path of round 3 settles again."""
    want = {r["run"]: r["length"] for r in RUNS["round1"]}
    T = {t["try"]: t["T"] for t in RUNS["tries"]}
    for p in PATHS:
        k = lay(p["route"], 7)
        assert len(k.cycles) == p["M"] and len(parse(p["route"])) == p["rows"]
        s = build_string(p["route"], p["loops"])
        assert s is not None and N.is_superpermutation(s, 7)
        assert len(s) == (want[p["run"]] if "start" in p else T[p["try"]])
        assert p["settle"] == "works" or p["sat"] == "works"
    for p in PATHS:
        if "try" in p and p["settle"] == "works":
            assert extend.settle(p["route"], 7, 0, 10000)[0] == "works"


def test_every_working_route_is_finished_every_way():
    """finishes.jsonl.xz: every different working route once (each spelling: another spelling can allow other
    loops), with every finish (every.py; complete: the list is proved whole); a sample listed again."""
    routes = list(dict.fromkeys(p["route"] for p in PATHS))
    assert [f["route"] for f in FINS] == routes and SUMMARY["routes"] == len(routes)
    assert all(f["every"] == "complete" and f["finishes"] == len(f["strings"]) >= 1 for f in FINS)
    for f in FINS[:: max(1, len(FINS) // 10)] + [f for f in FINS if f["M"] >= 440]:
        e = EV.every(f["route"], cap=50_000_000, most=100_000)
        assert e["result"] == f["every"] and sorted(map(sorted, e["finishes"])) == sorted(
            sorted(s["loops"]) for s in f["strings"]), f["route"][:40]
    assert SUMMARY["strings"] == sum(f["finishes"] for f in FINS)


def test_distinct_finish_count():
    """Finishes from other spellings can give the same canonical string."""
    canonical = {N.canon(build_string(f["route"], x["loops"])) for f in FINS for x in f["strings"]}
    assert None not in canonical
    assert SUMMARY["strings_distinct"] == len(canonical)


def test_every_new_string_is_built_and_new():
    seen = set()
    for f in FINS:
        for x in f["strings"]:
            c = N.canon(build_string(f["route"], x["loops"]))
            assert len(c) == x["L"] == length(f["route"])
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


def test_the_census_of_the_new_strings():
    """new_census_M.json: the census M of each new string (the lower of the two directions); the ones of 5,908 and
    longer, the highest of each length and a sample of the rest read again.  Before this note no stored string of
    5,905 to 5,916 letters had census M from 421 to 604 (the band)."""
    assert SUMMARY["new_by_census_M"] == {str(m): c for m, c in sorted(collections.Counter(NEW_M).items())}
    assert SUMMARY["stored_in_band_before"] == []
    top = {}
    for j, c in enumerate(NEW):
        if NEW_M[j] > top.get(len(c), (0, 0))[0]:
            top[len(c)] = (NEW_M[j], j)
    pick = {j for j, c in enumerate(NEW) if len(c) >= 5908} | {j for m, j in top.values()}
    pick |= set(range(0, len(NEW), max(1, len(NEW) // 12)))
    for j in sorted(pick):
        assert census(NEW[j])[0] == NEW_M[j], j


def first_M(s):
    """M as issue 257 (docs/band.md) reads it: from the order of first occurrences, M = 720 - 5 X, X the visits to
    1-cycles beyond one each."""
    route = RG.route_of(s, 7)
    w = [RG.weight(p, q) for p, q in zip(route, route[1:])]
    return 720 - 5 * (1 + sum(1 for k in w if k >= 2) - 720)


def test_issue_257s_strings_and_the_new_ones_by_first_occurrences():
    """Issue 257's strings of 5,905 to 5,916 letters (data/band) read by the census and by first occurrences both ways,
    as the summary says; none is in the band by the census.  A sample of the new strings reads by first occurrences at
    its census M both ways."""
    pat = re.compile(r"(?<![0-9])[1-7]{5905,5916}(?![0-9])")
    b257 = {N.canon(w) for t in SS.texts(ROOT / "data" / "band" / "new_strings.txt.xz") for w in pat.findall(t)
            if len(set(w)) == 7 and N.is_superpermutation(w, 7)}
    got = SUMMARY["issue257"]
    cen = [census(c) for c in sorted(b257, key=sha)]
    assert got["strings"] == len(b257) and got["no_census_reading"] == sum(1 for x in cen if x is None)
    assert got["census_M"] == sorted(x[0] for x in cen if x is not None) and got["census_in_band"] == 0
    assert not any(421 <= x[0] <= 604 for x in cen if x is not None)
    short = {}
    for c in b257:
        for m in {first_M(c), first_M(c[::-1])}:
            short[m] = min(short.get(m, 99999), len(c))
    assert got["shortest_by_first_M"] == {str(m): n for m, n in sorted(short.items())}
    for j in range(0, len(NEW), max(1, len(NEW) // 12)):
        assert first_M(NEW[j]) == first_M(NEW[j][::-1]) == NEW_M[j], j


def test_the_region_re_solves():
    """Round 2: every region of every start (the stored 5,906 at the edge, each read from data/) asked for a string of
    at most 5,906 letters with at most 60 loops; each answer is "none"."""
    assert len(SWEEPS) == SUMMARY["sweeps"]["regions"]
    by = collections.Counter((r["start_set"], r["start_i"]) for r in SWEEPS)
    assert len(by) == SUMMARY["sweeps"]["starts"] and set(by.values()) == {72}
    assert SUMMARY["sweeps"]["status"] == dict(collections.Counter(r["status"] for r in SWEEPS))
    firsts = {}
    for r in SWEEPS:
        assert (r["target"], r["size"], r["every"], r["loops"], r["card"]) == (5906, 80, 10, 60, "kmtotalizer")
        assert r["L"] == 5906 and r["X"] == 61 and r["by"] == "sat"
        firsts.setdefault((r["start_set"], r["start_i"]), r["start"])
    for k, at in firsts.items():
        c = class_of(at)
        assert len(c) == 5906 and c in stored(5906)
