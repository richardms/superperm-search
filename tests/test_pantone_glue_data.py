"""The data of issue 309 (data/pantone_glue): the Pantone side's 1,455 stored main paths of 5,906 glued with each other
at value 10 (the first 15 parts of first words), and the climb: the highest working main paths glued with each other
again, three times, up to census M 715.  settle on every main path, the SAT finisher on every open one, every
finish of every working main path, the new strings of 5,906, their census and the 2-cycles they walk."""
import collections
import functools
import hashlib
import json
import lzma
import re
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "pantone_glue"
WORDS_FILE = ROOT / "data" / "glue_5905" / "pantone_words.jsonl.xz"
sys.path.insert(0, str(ROOT))
for d in ("between_ends", "region_walk", "sat_finish", "gather_corpus", "glue", "structure_census"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import extend  # noqa: E402
import gather as G  # noqa: E402
import glue as GL  # noqa: E402
import glue_parts as GP  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from satfin import finish  # noqa: E402
from structure import maps, walked  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import build_string, lay, mirror, parse, unparse  # noqa: E402

# Put between_ends last again: it has a walk.py of its own, and tests/test_symbol_reinsert.py imports
# experiments/symbol_reinsert/walk.py by name.
BETWEEN = str(ROOT / "experiments" / "between_ends")
while BETWEEN in sys.path:
    sys.path.remove(BETWEEN)
sys.path.append(BETWEEN)

SUMMARY = json.loads((DATA / "pantone_glue_summary.json").read_text())
RUNS_JSON = json.loads((DATA / "runs.json").read_text())
SEEDS = json.loads((DATA / "seeds.json").read_text())
WORDS = [json.loads(x)["route"] for x in lzma.open(WORDS_FILE, "rt")]
PATHS = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
FINS = [json.loads(x) for x in lzma.open(DATA / "finishes.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
NEW_M = json.loads((DATA / "new_census_M.json").read_text())
TOKEN = re.compile(r"\d|\[\d+\]")
RUNS = ("pantone", "climb1", "climb2", "climb3")
CAP = 10_000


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
    return p["settle"] == "works" or p.get("sat") == "works"


def of(run):
    return [p for p in PATHS if p["run"] == run]


def first_words(run):
    if run == "pantone":
        return WORDS[:150]
    return [PATHS[k]["route"] for k in SEEDS[run]]


def last_words(run):
    return WORDS if run == "pantone" else first_words(run)


def glued(p):
    """The route of a glued main path from its glue fields: the first i rows of first word a (read backwards if ra),
    the join, the rows of last word b (backwards if rb) from row j on."""
    ta, tb = first_words(p["run"])[p["a"]], last_words(p["run"])[p["b"]]
    ra = parse(mirror(ta) if p["ra"] else ta)[: p["i"]]
    rb = parse(mirror(tb) if p["rb"] else tb)[p["j"]:]
    ra[-1] = (ra[-1][0], p["join"])
    return unparse(ra + rb)


@functools.lru_cache(maxsize=None)
def profiles():
    return tuple(GP.profile(p["route"]) for p in PATHS)


@functools.lru_cache(maxsize=None)
def stored(length):
    """Every stored class of that length outside this note's folder."""
    pat = re.compile(r"(?<![0-9])[1-7]{%d}(?![0-9])" % length)
    out = set()
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and DATA not in p.parents:
            for t in SS.texts(p, DATA):
                out.update(N.canon(w) for w in pat.findall(t) if len(set(w)) == 7)
    return frozenset(out)


@functools.lru_cache(maxsize=None)
def words_of(f, n):
    pat = re.compile(r"(?<![0-9])[1-7]{%d}(?![0-9])" % n)
    return tuple(w for t in SS.texts(ROOT / f, DATA) for w in pat.findall(t))


def test_the_runs_and_their_words():
    """pantone: the 1,455 words of data/glue_5905 (the Pantone side's stored main paths of 5,906 by M and route), the
    first 150 as first words (parts 0 to 14 of 146), all as last words.  The climb's words are working main paths of
    the runs before, as path numbers: climb1 the pantone run's with M 675 and more (all its highest), climb2 climb1's
    of its parts 0 to 13 with M 695 and more, climb3 climb2's with M 705 and more, higher those of climb1's parts 0 to
    13, climb2 and climb3 with M 705 and more, each route once."""
    assert len(WORDS) == SUMMARY["pantone_words"] == 1455
    assert len({extend.ident(w) for w in WORDS}) == 1455
    assert set(SEEDS) == {"climb1", "climb2", "climb3", "higher"}
    assert sorted(SEEDS["climb1"]) == [p["path"] for p in of("pantone") if works(p) and p["M"] >= 675]
    assert sorted(SEEDS["climb2"]) == [p["path"] for p in of("climb1") if p["part"] < 14 and works(p)
                                       and p["M"] >= 695]
    assert sorted(SEEDS["climb3"]) == [p["path"] for p in of("climb2") if works(p) and p["M"] >= 705]
    hi = [p for p in PATHS if p["run"] in ("climb1", "climb2", "climb3") and works(p) and p["M"] >= 705
          and (p["run"] != "climb1" or p["part"] < 14)]
    assert sorted({PATHS[k]["route"] for k in SEEDS["higher"]}) == sorted({p["route"] for p in hi})
    assert len({PATHS[k]["route"] for k in SEEDS["higher"]}) == len(SEEDS["higher"])
    for run, (lo, hi_) in (("climb1", (675, 680)), ("climb2", (695, 705)), ("climb3", (705, 715)),
                           ("higher", (705, 715))):
        ms = [PATHS[k]["M"] for k in SEEDS[run]]
        assert (min(ms), max(ms)) == (lo, hi_) and len(ms) == SUMMARY["runs"][run]["first_words"]
    assert [len(SEEDS[r]) for r in ("climb1", "climb2", "climb3", "higher")] == [458, 144, 128, 264]


def test_every_main_path_is_glued_from_its_words():
    """Each line is a different profile of its run (value, 1-cycles in order, allowed pure loops:
    `glue_parts.profile`), glued from its two words as its fields say, at least 8 rows from each, worth 10, kept in
    the part that met it first."""
    assert [p["path"] for p in PATHS] == list(range(len(PATHS)))
    assert [p["run"] for p in PATHS] == sorted((p["run"] for p in PATHS), key=RUNS.index)
    joins = set(GL.code_list("all3"))
    for run in RUNS:
        g, rows = SUMMARY["runs"][run], of(run)
        keys = [profiles()[p["path"]] for p in rows]
        assert g["values"] == [10] and g["main_paths"] == len(rows) == len(set(keys))
        assert g["orders"] == len({k[:2] for k in keys})
        assert g["first_words"] == len(first_words(run)) and g["last_words"] == len(last_words(run))
        assert [p["part"] for p in rows] == sorted(p["part"] for p in rows)
        assert all(p["part"] == p["a"] // SUMMARY["size"] for p in rows)
        for p in rows:
            assert p["route"] == glued(p) and p["join"] in joins
            assert p["i"] >= SUMMARY["least"] and len(parse(last_words(run)[p["b"]])) - p["j"] >= SUMMARY["least"]
            kk = lay(p["route"], 7)
            assert kk.score == p["value"] == 10 and len(kk.cycles) == p["M"] == M_of(p["route"])
            assert p["rows"] == len(parse(p["route"]))
        assert g["M_range"] == [min(p["M"] for p in rows), max(p["M"] for p in rows)]
    assert (SUMMARY["codes"], SUMMARY["least"], SUMMARY["size"]) == ("all3", 8, 10)


def test_the_per_part_counts():
    """runs.json: the summary line of every part of each run: words, gluings (every reading, cut and join of a first
    word with every reading and cut of a last word that lays at the value, before any main path is taken once),
    different routes, new orders of 1-cycles and new profiles.  The pantone run's parts 0 to 14 only; higher (values
    15 and 20) lays nothing."""
    assert set(RUNS_JSON) == set(RUNS) | {"higher"}
    for run in RUNS + ("higher",):
        g, ps = SUMMARY["runs"][run], RUNS_JSON[run]
        n = 1455 if run == "pantone" else g["first_words"]
        assert [s["part"] for s in ps] == list(range(g["parts"]))
        assert [s["words"] for s in ps] == [min(10, n - 10 * P) for P in range(len(ps))]
        assert all(s["summary"] is True and s["new_orders"] <= s["new_paths"] <= s["routes"] <= s["glued"]
                   for s in ps)
        assert g["glued"] == sum(s["glued"] for s in ps) and g["routes"] == sum(s["routes"] for s in ps)
        count = collections.Counter(p["part"] for p in of(run))
        assert [s["new_paths"] for s in ps] == [count[P] for P in range(len(ps))]
    assert SUMMARY["runs"]["pantone"]["parts"] == 15 and SUMMARY["runs"]["higher"]["glued"] == 0
    assert SUMMARY["runs"]["higher"]["values"] == [15, 20] and SUMMARY["runs"]["higher"]["main_paths"] == 0
    assert SUMMARY["runs"]["higher"]["parts"] == (264 + 9) // 10
    # Codex's replay on issue 309: the same 66,006,825 gluings (and 19,622 different routes over the 15 parts; here
    # each part's different routes are added up)
    assert (SUMMARY["runs"]["pantone"]["glued"], SUMMARY["runs"]["pantone"]["routes"]) == (66006825, 76459)


@pytest.mark.parametrize("run,P", [("climb3", 12), ("climb2", 14)])
def test_a_part_glued_again_gives_the_same_counts(run, P):
    """A part glued again (`glue.glue`): the same gluings and routes, and its main paths are the profiles that no
    earlier part of the run met."""
    s = RUNS_JSON[run][P]
    A = first_words(run)[P * 10:(P + 1) * 10]
    routes, n = {}, 0
    for r in GL.glue(A, last_words(run), "all3", 10, SUMMARY["least"], 10):
        n += 1
        routes.setdefault(r["route"], r)
    assert (n, len(routes)) == (s["glued"], s["routes"])
    before = {k for k, p in zip(profiles(), PATHS) if p["run"] == run and p["part"] < P}
    first = {}
    for route in routes:
        k = GP.profile(route)
        if k not in before:
            first.setdefault(k, route)
    mine = {profiles()[p["path"]] for p in of(run) if p["part"] == P}
    assert set(first) == mine and len(mine) == s["new_paths"]


def test_the_verdicts():
    """settle with 10,000 nodes on every main path: 'open' exactly where it ran out of nodes; a sample settled again
    gives the same verdict.  The SAT finisher (120 s) on every open main path; a sample of its dead ones proved
    again."""
    for run in RUNS:
        g, rows = SUMMARY["runs"][run], of(run)
        assert g["settle"] == dict(collections.Counter(p["settle"] for p in rows))
        assert g["working"] == sum(works(p) for p in rows)
        for p in rows:
            assert (p["settle"] == "open") == (p["nodes"] > CAP)
            assert ("sat" in p) == (p["settle"] == "open")
        assert g["working_M"] == {str(m): c for m, c in sorted(collections.Counter(p["M"] for p in rows
                                                                                  if works(p)).items())}
        bad = [p["M"] for p in rows if not works(p)]
        assert g["not_working_M_range"] == ([min(bad), max(bad)] if bad else None)
    for p in PATHS[:: 997] + [p for p in PATHS if p["settle"] == "dead"][:: 151]:
        r, _, nodes = settle(p["route"], 7, 0, CAP)
        assert (r, int(nodes)) == (p["settle"], p["nodes"]), p["path"]
    sat = [p for p in PATHS if "sat" in p]
    routes = {p["route"]: p["sat"] for p in sat}
    assert len(routes) == SUMMARY["sat"]["main_paths"] and SUMMARY["sat"]["seconds"] == 120
    assert SUMMARY["sat"]["results"] == dict(collections.Counter(routes.values()))
    for run in RUNS:
        assert SUMMARY["runs"][run]["sat"] == dict(collections.Counter(p["sat"] for p in of(run) if "sat" in p))
    assert all(len({p["sat"] for p in sat if p["route"] == r}) == 1 for r in routes)
    dead = sorted((p for p in sat if p["sat"] == "dead"), key=lambda p: p["sat_seconds"])[:3]
    for p in dead:
        assert finish(p["route"], "full", 60.0, "cadical195")["result"] == "dead", p["path"]


def test_every_finish_of_every_working_main_path():
    """finishes.jsonl.xz: one line for each working main path with every finish (finish_band: all of them) as its
    loops and `k`, the number of its class in new_strings.txt.xz, or null for a class stored elsewhere; a sample built
    again."""
    assert [f["path"] for f in FINS] == [p["path"] for p in PATHS if works(p)]
    seen = set()
    for f in FINS:
        assert f["finishes"]
        seen.update(x["k"] for x in f["finishes"] if x["k"] is not None)
    assert seen == set(range(len(NEW)))
    old = stored(5906)
    for f in FINS[:: 211] + FINS[-3:]:
        for x in f["finishes"]:
            s = build_string(PATHS[f["path"]]["route"], x["loops"])
            assert s is not None and len(s) == 5906
            c = N.canon(s)
            assert c == NEW[x["k"]] if x["k"] is not None else c in old
    for run in RUNS:
        assert SUMMARY["runs"][run]["strings"] == sum(len(f["finishes"]) for f in FINS
                                                      if PATHS[f["path"]]["run"] == run)


def test_the_new_strings_are_new():
    """new_strings.txt.xz: the classes of the finishes stored nowhere else in data/ (sorted, each a superpermutation
    of 5,906 letters), each counted for the first run (in run order) that finished it."""
    assert NEW == sorted(set(NEW)) and len(NEW) == len(NEW_M) == SUMMARY["new_strings"]
    assert all(len(c) == 5906 and N.canon(c) == c for c in NEW)
    for c in NEW[:: 97]:
        assert N.is_superpermutation(c, 7)
    assert not set(NEW) & stored(5906)
    first = {}
    for f in FINS:
        for x in f["finishes"]:
            if x["k"] is not None:
                first.setdefault(x["k"], PATHS[f["path"]]["run"])
    for run in RUNS:
        mine = [k for k, r in first.items() if r == run]
        assert SUMMARY["runs"][run]["new"] == len(mine)
        assert SUMMARY["runs"][run]["new_census_M"] == {str(m): c for m, c in sorted(collections.Counter(
            NEW_M[k] for k in mine).items())}
    assert sum(SUMMARY["runs"][run]["new"] for run in RUNS) == len(NEW)


def test_the_census_of_the_new_strings():
    """new_census_M.json: the census M of each new string (gather.main_path_of of the string and of its reverse, the
    lower M); the highest and a sample read again."""
    assert SUMMARY["new_census_M"] == {str(m): c for m, c in sorted(collections.Counter(NEW_M).items())}
    top = max(NEW_M)
    pick = {j for j, m in enumerate(NEW_M) if m == top} | set(range(0, len(NEW), max(1, len(NEW) // 25)))
    for j in sorted(pick):
        assert census(NEW[j])[0] == NEW_M[j], j


def test_the_frontier_before():
    """frontier_before: the shortest stored length at each census M of 600 and more before this note (from the census
    of every stored class when packed); for each a witness `[file, length, k]` (the k-th word of that many letters 1
    to 7 in the file's texts) whose census M is that M.  No new string is shorter than 5,906, so the new ones at an M
    where the frontier was longer are the shortest there now."""
    fb, wit = SUMMARY["frontier_before"], SUMMARY["frontier_witness"]
    assert set(fb) == set(wit) and all(int(m) % 5 == 0 and 600 <= int(m) <= 720 for m in fb)
    for m, (f, n, k) in wit.items():
        assert n == fb[m] and DATA not in (ROOT / f).parents
        c = N.canon(words_of(f, n)[k])
        assert census(c)[0] == int(m), m
    beyond = sorted(int(m) for m in SUMMARY["new_census_M"] if fb.get(m, 10 ** 9) > 5906)
    assert beyond and min(beyond) >= 675


def test_the_2_cycles_they_walk():
    """walked_as_a_word: the new strings that walk the 2-cycles of one of the words' classes, up to renaming and
    direction (issue 77's measure: structure.walked under all 10,080 maps), which is all of them; word_walked_sets: the
    words walk one such set.  Checked on every 29th word and every 499th new string (0.1 s each)."""
    m = maps()

    def canon(x):
        a = np.zeros(m.shape, np.bool_)
        np.put_along_axis(a, m, np.broadcast_to(x, m.shape), axis=1)
        p = np.packbits(a, axis=1)
        return p[np.lexsort(p.T[::-1])[0]].tobytes()

    held = [json.loads(x)["held_at"] for x in lzma.open(WORDS_FILE, "rt")]
    words = {canon(walked(words_of(f, n)[k])) for f, n, k in held[:: 29]}
    new = {canon(walked(c)) for c in NEW[:: 499]}
    assert SUMMARY["word_walked_sets"] == len(words) == 1
    assert new == words and SUMMARY["walked_as_a_word"] == len(NEW)


def test_the_summary_fields():
    """Every field of the summary is one of those the tests above check."""
    assert set(SUMMARY) == {"issue", "pantone_words", "cap", "codes", "least", "size", "runs", "sat", "new_strings",
                            "new_census_M", "frontier_before", "frontier_witness", "not_new_reason",
                            "walked_as_a_word", "word_walked_sets"}
    assert SUMMARY["issue"] == 309 and SUMMARY["cap"] == CAP
    for run in RUNS:
        assert set(SUMMARY["runs"][run]) == {"first_words", "last_words", "parts", "values", "glued", "routes",
                                             "main_paths", "orders", "settle", "working", "M_range", "working_M",
                                             "not_working_M_range", "strings", "new", "new_census_M", "sat"}
    assert set(SUMMARY["runs"]["higher"]) == {"first_words", "parts", "values", "glued", "routes", "main_paths"}
