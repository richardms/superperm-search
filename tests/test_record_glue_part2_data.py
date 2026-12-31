"""The data of issue 305, part 2 (data/record_glue/part2_*): the record side's stored main paths of 5,907 glued with
its 856 words of 5,906, and part 1's working main paths glued again with the words (a second generation, part 1's main
paths left out); settle, the SAT finisher on the open ones, every finish of every working main path; and the per-part
counts of every glue run of the issue, part 1's too."""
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
DATA = ROOT / "data" / "record_glue"
sys.path.insert(0, str(ROOT))
for d in ("between_ends", "sym_chains", "region_walk", "sat_finish", "gather_corpus", "cross_finish", "glue"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import every as EV  # noqa: E402
import extend  # noqa: E402
import gather as G  # noqa: E402
import glue as GL  # noqa: E402
import glue_parts as GP  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from satfin import finish  # noqa: E402
from superperm.routes import build_string, lay, mirror, parse, unparse  # noqa: E402

# Put between_ends last again: it has a walk.py of its own, and tests/test_symbol_reinsert.py imports
# experiments/symbol_reinsert/walk.py by name.
BETWEEN = str(ROOT / "experiments" / "between_ends")
while BETWEEN in sys.path:
    sys.path.remove(BETWEEN)
sys.path.append(BETWEEN)

SUMMARY = json.loads((DATA / "part2_summary.json").read_text())
SUMMARY1 = json.loads((DATA / "record_glue_summary.json").read_text())
PARTS = json.loads((DATA / "part2_parts.json").read_text())
WORDS7 = [json.loads(x) for x in lzma.open(DATA / "part2_words5907.jsonl.xz", "rt")]
WORDS6 = [json.loads(x) for x in lzma.open(DATA / "words.jsonl.xz", "rt")]
PATHS1 = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
HIGHER1 = [json.loads(x) for x in lzma.open(DATA / "higher_main_paths.jsonl.xz", "rt")]
NEW1 = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
PATHS = [json.loads(x) for x in lzma.open(DATA / "part2_main_paths.jsonl.xz", "rt")]
FINS = [json.loads(x) for x in lzma.open(DATA / "part2_finishes.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "part2_new_strings.txt.xz", "rt").read().split()
NEW_M = json.loads((DATA / "part2_new_census_M.json").read_text())
TOKEN = re.compile(r"\d|\[\d+\]")
L = 5906
RUNS = ("w5907", "second")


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


def works(p):
    return p["settle"] == "works" or p.get("sat") == "works" or p.get("retry") == "works"


def verdict(p):
    if works(p):
        return "works"
    return "dead" if "dead" in (p["settle"], p.get("sat"), p.get("retry")) else "open"


# the first words of the second generation: part 1's working main paths, in their order
GEN1 = [p["path"] for p in PATHS1 if works(p)]
GEN1_AT = {k: n for n, k in enumerate(GEN1)}


def first_words(run):
    return [w["route"] for w in WORDS7] if run == "w5907" else [PATHS1[k]["route"] for k in GEN1]


def place(p):
    """The line of a main path's first word in the run's list of first words."""
    return p["a"] if p["run"] == "w5907" else GEN1_AT[p["a"]]


@functools.lru_cache(maxsize=None)
def words_of(f, n):
    """The words of n letters 1 to 7 in the texts of a data file, in order."""
    pat = re.compile(r"(?<![0-9])[1-7]{%d}(?![0-9])" % n)
    return tuple(w for t in SS.texts(ROOT / f) for w in pat.findall(t))


def class_of(at):
    f, n, k = at
    return N.canon(words_of(f, n)[k])


@functools.lru_cache(maxsize=None)
def stored():
    """The classes of 5,906 letters in every file of data/ outside data/record_glue (`SS.texts(p, DATA)`: lines of
    data/corpus gathered from data/record_glue do not count)."""
    pat = re.compile(r"(?<![0-9])[1-7]{%d}(?![0-9])" % L)
    out = set()
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and DATA not in p.parents:
            for t in SS.texts(p, DATA):
                for w in set(pat.findall(t)):
                    if len(set(w)) == 7:
                        out.add(w)
    return frozenset(N.canon(w) for w in out if N.is_superpermutation(w, 7))


def glued(p):
    """The route of a glued main path from its glue fields: the first i rows of its first word (read backwards if
    ra), the join, the rows of word b of 5,906 (backwards if rb) from row j on."""
    ta = WORDS7[p["a"]]["route"] if p["run"] == "w5907" else PATHS1[p["a"]]["route"]
    tb = WORDS6[p["b"]]["route"]
    ra = parse(mirror(ta) if p["ra"] else ta)[: p["i"]]
    rb = parse(mirror(tb) if p["rb"] else tb)[p["j"]:]
    ra[-1] = (ra[-1][0], p["join"])
    return unparse(ra + rb)


@functools.lru_cache(maxsize=None)
def profiles():
    return tuple(GP.profile(p["route"]) for p in PATHS)


@functools.lru_cache(maxsize=None)
def profiles1():
    return {GP.profile(p["route"]): p["path"] for p in PATHS1}


def of(run):
    return [p for p in PATHS if p["run"] == run]


def test_the_5907_words_are_the_stored_main_paths_of_the_record_side():
    """One word per main path (`extend.ident`) of the stored classes of 5,907 with census M from 300 to 599 in main
    f19b7ae (before the notes of issues 299 and 303 stored more), by M and route: the census reading of the main path's
    first class by sha256, held where held_at says; every class of the main path is where class_at says and reads as
    the main path.  2,366 lay at 5 (a string of 5,907 once loops finish them); two, at M 402 and 407 (strings of
    data/tsp_chain), lay at 17, and their strings of 5,907 do not use the main path's whole value."""
    assert len(WORDS7) == SUMMARY["words5907"] and [w["i"] for w in WORDS7] == list(range(len(WORDS7)))
    assert [(w["M"], w["route"]) for w in WORDS7] == sorted((w["M"], w["route"]) for w in WORDS7)
    assert len({extend.ident(w["route"]) for w in WORDS7}) == len(WORDS7)
    assert SUMMARY["word5907_M"] == {str(m): c for m, c in sorted(collections.Counter(w["M"] for w in WORDS7).items())}
    assert SUMMARY["word5907_classes"] == sum(w["classes"] for w in WORDS7)
    values = collections.Counter()
    for w in WORDS7:
        k = lay(w["route"], 7)
        values[k.score] += 1
        assert len(k.cycles) == w["M"] and 300 <= w["M"] < 600
        assert k.score == 5 or (k.score == 17 and w["M"] in (402, 407))
        assert w["held_at"] == w["class_at"][0] and len(w["class_at"]) == w["classes"]
        assert not any(at[0].startswith("data/corpus/") for at in w["class_at"])
        assert w["held_at"][0] in w["held_in"] and all((ROOT / f).is_file() for f in w["held_in"])
    assert SUMMARY["word5907_values"] == {str(v): c for v, c in sorted(values.items())} == {"5": 2366, "17": 2}
    for w in WORDS7[:: len(WORDS7) // 25] + [w for w in WORDS7 if w["M"] % 5]:
        cs = [class_of(at) for at in w["class_at"]]
        assert len(set(cs)) == len(cs) and [sha(c) for c in cs] == sorted(sha(c) for c in cs)
        assert all(len(c) == 5907 for c in cs)
        assert census(cs[0]) == (w["M"], w["route"])
        for c in cs:
            assert any(g and extend.ident(g[0]) == extend.ident(w["route"])
                       for g in (G.main_path_of(c), G.main_path_of(c[::-1])))


def test_no_stored_main_path_of_5907_of_the_record_side_is_left_out():
    """A sample of the stored classes of 5,907 in the folders that held the words' classes (later notes write
    folders of their own): each with census M from 300 to 599 reads as a word's main path."""
    folders = SUMMARY["word5907_folders"]
    assert folders and not any(f.startswith("data/corpus") for f in folders)
    assert {"/".join(f.split("/")[:2]) for w in WORDS7 for f in w["held_in"]} == set(folders)
    idents = {extend.ident(w["route"]) for w in WORDS7}
    pat = re.compile(r"(?<![0-9])[1-7]{5907}(?![0-9])")
    seen = 0
    for f in folders:
        for p in sorted((ROOT / f).rglob("*")):
            if not p.is_file():
                continue
            cs = sorted({N.canon(w) for t in SS.texts(p, DATA) for w in pat.findall(t) if len(set(w)) == 7}, key=sha)
            for c in cs[:: max(1, len(cs) // 4)]:
                got = census(c)
                if got and 300 <= got[0] < 600:
                    assert extend.ident(got[1]) in idents, (p, got[0])
                    seen += 1
    assert seen


def test_every_main_path_is_glued_from_its_words():
    """Each line of a run is a different profile (value, 1-cycles in order, allowed pure loops:
    `glue_parts.profile`), glued from its two words as its fields say, at least 8 rows from each, worth 10 (a string
    of 5,906 once loops finish it), kept in the part that met it first; the second generation keeps no profile of part
    1's main paths, and `part1` points at part 1's main path of the same profile."""
    assert [p["path"] for p in PATHS] == list(range(len(PATHS)))
    assert [p["run"] for p in PATHS] == sorted((p["run"] for p in PATHS), key=RUNS.index)
    joins = set(GL.code_list("all3"))
    one = profiles1()
    for run in RUNS:
        g = SUMMARY["runs"][run]
        rows = of(run)
        keys = [profiles()[p["path"]] for p in rows]
        assert (g["codes"], g["value"], g["least"], g["size"]) == ("all3", 10, 8, 50)
        assert g["main_paths"] == len(rows) == len(set(keys)) and g["orders"] == len({k[:2] for k in keys})
        assert g["first_words"] == len(first_words(run)) and g["parts"] == (g["first_words"] + 49) // 50
        assert [p["part"] for p in rows] == sorted(p["part"] for p in rows)
        assert all(p["part"] == place(p) // g["size"] for p in rows)
        assert g["main_paths_of_part1"] == sum(1 for p in rows if p["part1"] is not None)
        for p, k in zip(rows, keys):
            assert p["route"] == glued(p) and p["join"] in joins
            assert p["i"] >= g["least"] and len(parse(WORDS6[p["b"]]["route"])) - p["j"] >= g["least"]
            kk = lay(p["route"], 7)
            assert kk.score == p["value"] == 10 and len(kk.cycles) == p["M"] == M_of(p["route"])
            assert p["rows"] == len(parse(p["route"]))
            assert p["part1"] == one.get(k)
        assert g["main_paths_by_M"] == {str(m): c for m, c in sorted(collections.Counter(p["M"]
                                                                                         for p in rows).items())}
    assert not any(p["part1"] is not None for p in of("second"))
    both = {k for k, p in zip(profiles(), PATHS) if p["run"] == "w5907"} & {
        k for k, p in zip(profiles(), PATHS) if p["run"] == "second"}
    assert SUMMARY["main_paths_in_both_runs"] == len(both)
    assert SUMMARY["main_paths"] == len(set(profiles()))
    assert SUMMARY["main_paths_not_of_part1"] == len(set(profiles()) - set(one))


def test_the_per_part_counts():
    """part2_parts.json: the summary line of every part of every glue run of the issue (part 1's runs at value 10 and at
    values 15 and 20 too): words, gluings (every first word's reading, cut and join with every second word's reading
    and cut that lays within the values, at least 8 rows from each, before any main path is taken once), different
    routes, new orders of 1-cycles and new profiles."""
    sizes = dict(part1=(len(WORDS6), 50), part1_higher=(len(WORDS6), 100), w5907=(len(WORDS7), 50),
                 second=(len(GEN1), 50))
    assert set(PARTS) == set(sizes)
    for name, (n, size) in sizes.items():
        ps = PARTS[name]
        assert [s["part"] for s in ps] == list(range((n + size - 1) // size))
        assert [s["words"] for s in ps] == [min(size, n - size * P) for P in range(len(ps))]
        assert all(s["summary"] is True and s["new_orders"] <= s["new_paths"] <= s["routes"] <= s["glued"]
                   for s in ps)
    for name in RUNS:
        g, ps = SUMMARY["runs"][name], PARTS[name]
        assert g["glued"] == sum(s["glued"] for s in ps) and g["routes"] == sum(s["routes"] for s in ps)
        count = collections.Counter(p["part"] for p in of(name))
        assert [s["new_paths"] for s in ps] == [count[P] for P in range(len(ps))]
    g1, h1 = SUMMARY1["glue"], SUMMARY1["higher"]
    assert g1["glued"] == sum(s["glued"] for s in PARTS["part1"]) and g1["routes"] == sum(s["routes"]
                                                                                         for s in PARTS["part1"])
    assert h1["glued"] == sum(s["glued"] for s in PARTS["part1_higher"])
    assert h1["routes"] == sum(s["routes"] for s in PARTS["part1_higher"])
    count = collections.Counter(p["a"] // 50 for p in PATHS1)
    assert [s["new_paths"] for s in PARTS["part1"]] == [count[P] for P in range(len(PARTS["part1"]))]
    count = collections.Counter(p["a"] // 100 for p in HIGHER1)
    assert [s["new_paths"] for s in PARTS["part1_higher"]] == [count[P] for P in range(len(PARTS["part1_higher"]))]


def test_the_last_part_glued_again_gives_the_same_counts():
    """The last part of the run with the words of 5,907 glued again (`glue.glue`): the same gluings and routes, and
    its main paths are the profiles that no earlier part met."""
    g, ps = SUMMARY["runs"]["w5907"], PARTS["w5907"]
    P = len(ps) - 1
    A = first_words("w5907")[P * g["size"]:]
    routes, glued_ = {}, 0
    for r in GL.glue(A, [w["route"] for w in WORDS6], g["codes"], g["value"], g["least"], g["value"]):
        glued_ += 1
        routes.setdefault(r["route"], r)
    assert (glued_, len(routes)) == (ps[P]["glued"], ps[P]["routes"])
    before = {k for k, p in zip(profiles(), PATHS) if p["run"] == "w5907" and p["part"] < P}
    first = {}
    for route in routes:
        k = GP.profile(route)
        if k not in before:
            first.setdefault(k, route)
    mine = [p["route"] for p in of("w5907") if p["part"] == P]
    assert len(first) == len(mine) and set(first.values()) == set(mine)


# first words that begin a main path of a run: the first, the middle and the last of them
OWN = {run: sorted({p["a"] for p in of(run)}) for run in RUNS}


@pytest.mark.parametrize("run,a", [(run, OWN[run][k]) for run in RUNS for k in (0, len(OWN[run]) // 2, -1)])
def test_gluing_a_first_word_again_gives_no_main_path_left_out(run, a):
    """A first word glued again with every word of 5,906 (`glue.glue`, both readings of each): the profile of every
    main path worth 10 with at least 8 rows from each word is in the run (or, for the second generation, is part 1's),
    and each main path the run has from that word comes out again."""
    g = SUMMARY["runs"][run]
    head = WORDS7[a]["route"] if run == "w5907" else PATHS1[a]["route"]
    have = {k for k, p in zip(profiles(), PATHS) if p["run"] == run}
    if run == "second":
        have |= set(profiles1())
    got = set()
    for r in GL.glue([head], [w["route"] for w in WORDS6], g["codes"], g["value"], g["least"], g["value"]):
        if r["route"] not in got:
            assert GP.profile(r["route"]) in have, (run, a, r)
            got.add(r["route"])
    mine = [p["route"] for p in of(run) if p["a"] == a]
    assert mine and set(mine) <= got


def test_the_verdicts():
    """settle with 10,000 nodes on every main path; the SAT finisher with 30 s on the ones it left open.  Where part
    1 and part 2 both have a profile, or both runs of part 2, no verdict says works where the other says dead."""
    for run in RUNS:
        g, rows = SUMMARY["runs"][run], of(run)
        assert g["settle"]["cap"] == 10000 and g["sat"]["limit"] == 30
        assert {k: v for k, v in g["settle"].items() if k != "cap"} == dict(collections.Counter(p["settle"]
                                                                                              for p in rows))
        assert all(("sat" in p) == (p["settle"] == "open") for p in rows)
        assert {k: v for k, v in g["sat"].items() if k != "limit"} == dict(collections.Counter(p["sat"] for p in rows
                                                                                              if "sat" in p))
        # the SAT finisher reads the clock after each 50,000 conflicts, so a case can run past its limit (seconds of
        # wall time, on a busy machine), and one left open has always reached it
        assert all(p["sat_seconds"] >= g["sat"]["limit"] - 0.05 for p in rows if p.get("sat") == "open")
        assert g["working_main_paths"] == sum(map(works, rows))
        assert g["working_by_M"] == {str(m): c for m, c in sorted(collections.Counter(
            p["M"] for p in rows if works(p)).items())}
        assert g["working_of_part1"] == sum(1 for p in rows if works(p) and p["part1"] is not None)
        assert g["working_of_part1_working"] == sum(1 for p in rows if works(p) and p["part1"] is not None
                                                    and works(PATHS1[p["part1"]]))
        for p in rows[:: len(rows) // 25]:
            r, _, nodes = extend.settle(p["route"], 7, 0, g["settle"]["cap"])
            assert (r, int(nodes)) == (p["settle"], p["nodes"]), p["path"]
        quick = sorted((p for p in rows if p.get("sat") == "dead"), key=lambda p: p["sat_seconds"])[:2]
        for p in quick:
            assert finish(p["route"], "full", 60.0, "cadical195")["result"] == "dead", p["path"]
    pairs = collections.Counter((verdict(PATHS1[p["part1"]]), verdict(p)) for p in PATHS if p["part1"] is not None)
    assert SUMMARY["runs"]["w5907"]["part1_verdicts"] == {f"{a} in part 1, {b} here": c
                                                          for (a, b), c in sorted(pairs.items())}
    assert not pairs[("works", "dead")] and not pairs[("dead", "works")]
    by = collections.defaultdict(set)
    for k, p in zip(profiles(), PATHS):
        by[k].add(verdict(p))
    assert not any({"works", "dead"} <= v for v in by.values())
    assert SUMMARY["working_main_paths"] == len({k for k, p in zip(profiles(), PATHS) if works(p)})
    assert SUMMARY["working_not_working_in_part1"] == len({k for k, p in zip(profiles(), PATHS) if works(p) and not (
        p["part1"] is not None and works(PATHS1[p["part1"]]))})


def test_every_working_main_path_is_finished_every_way():
    """part2_finishes.jsonl.xz: each working main path of each run once, with the number of its finishes (every.py;
    complete: the list is proved whole) and the loops of each finish that gives a new string (in no file of data/
    outside data/record_glue, and not one of part 1's)."""
    assert [(f["run"], f["path"]) for f in FINS] == [(p["run"], p["path"]) for p in PATHS if works(p)]
    for run in RUNS:
        g, fs = SUMMARY["runs"][run], [f for f in FINS if f["run"] == run]
        assert len(fs) == g["working_main_paths"] and g["every"] == dict(collections.Counter(f["every"] for f in fs))
        assert g["strings"] == sum(f["finishes"] for f in fs)
        assert g["main_paths_with_a_new_string"] == sum(1 for f in fs if f["new"])
        assert g["new_strings"] == len({x["k"] for f in fs for x in f["new"]})
    for f in FINS:
        assert f["route"] == PATHS[f["path"]]["route"] and f["finishes"] >= 1 and f["every"] == "complete"
    known = stored() | set(NEW1)
    for f in FINS[:: max(1, len(FINS) // 12)]:
        e = EV.every(f["route"], cap=50_000_000, most=100_000)
        assert e["result"] == f["every"] and len(e["finishes"]) == f["finishes"], f["path"]
        mine = {N.canon(build_string(f["route"], q)) for q in e["finishes"]}
        assert len(mine) == f["finishes"]
        assert {NEW[x["k"]] for x in f["new"]} == mine - known, f["path"]


def test_every_new_string_is_built_and_new():
    seen = collections.Counter()
    for f in FINS:
        for x in f["new"]:
            c = N.canon(build_string(f["route"], x["loops"]))
            assert c == NEW[x["k"]] and len(c) == L
            seen[x["k"]] += 1
    assert set(seen) == set(range(len(NEW))) and len(NEW) == len(NEW_M) == SUMMARY["new_strings"]
    by_run = {run: {x["k"] for f in FINS if f["run"] == run for x in f["new"]} for run in RUNS}
    assert SUMMARY["new_strings_in_both_runs"] == len(by_run["w5907"] & by_run["second"])
    assert all(N.canon(c) == c and N.is_superpermutation(c, 7) for c in NEW)
    assert NEW == sorted(set(NEW)) and not (set(NEW) & stored()) and not (set(NEW) & set(NEW1))


def test_the_census_of_the_new_strings():
    """part2_new_census_M.json: the census M of each new string (the lower of the two directions); those at an M where
    every stored string is longer (new_below_frontier) or as short (new_as_short_as_frontier) are read again, and a
    sample of the others."""
    by = collections.Counter(NEW_M)
    assert SUMMARY["new_by_census_M"] == {str(m): c for m, c in sorted(by.items())}
    front = {int(m): n for m, n in SUMMARY["frontier_before"].items()}
    assert SUMMARY["new_below_frontier"] == sorted([m, c] for m, c in by.items() if L < front.get(m, 99999))
    assert SUMMARY["new_as_short_as_frontier"] == sorted([m, c] for m, c in by.items() if L == front.get(m))
    edge = {m for m, c in SUMMARY["new_below_frontier"] + SUMMARY["new_as_short_as_frontier"]}
    pick = [j for j, m in enumerate(NEW_M) if m in edge][:: 15]
    pick += list(range(0, len(NEW), max(1, len(NEW) // 40)))
    for j in sorted(set(pick)):
        assert census(NEW[j])[0] == NEW_M[j], j
