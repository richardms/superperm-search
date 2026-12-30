"""The data of issue 305 (data/record_glue): the record side's own stored main paths of 5,906 glued with each other
(the first rows of one, a join of three letters, the last rows of another), each different main path settled once,
the ones settle left open given the SAT finisher, every finish of every working main path listed; and the same words
glued at the values of 5,905 and 5,904."""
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

SUMMARY = json.loads((DATA / "record_glue_summary.json").read_text())
WORDS = [json.loads(x) for x in lzma.open(DATA / "words.jsonl.xz", "rt")]
PATHS = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
FINS = [json.loads(x) for x in lzma.open(DATA / "finishes.jsonl.xz", "rt")]
HIGHER = [json.loads(x) for x in lzma.open(DATA / "higher_main_paths.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
NEW_M = json.loads((DATA / "new_census_M.json").read_text())
TOKEN = re.compile(r"\d|\[\d+\]")
L = 5906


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
def stored():
    """The classes of 5,906 letters in every other file of data/ (`SS.texts(p, DATA)`: lines of data/corpus gathered
    from data/record_glue do not count)."""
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
    """The route of a glued main path from its glue fields: the first i rows of word a (read backwards if ra), the
    join, the rows of word b (backwards if rb) from row j on."""
    ta, tb = WORDS[p["a"]]["route"], WORDS[p["b"]]["route"]
    ra = parse(mirror(ta) if p["ra"] else ta)[: p["i"]]
    rb = parse(mirror(tb) if p["rb"] else tb)[p["j"]:]
    ra[-1] = (ra[-1][0], p["join"])
    return unparse(ra + rb)


def test_the_words_are_the_stored_main_paths_of_the_record_side():
    """One word per main path (`extend.ident`) of the stored classes of 5,906 with census M from 300 to 599 (the
    record's side), by M and route: the census reading of the main path's first class by sha256, held where held_at
    says; every class of the main path is where class_at says and reads as the main path."""
    assert len(WORDS) == SUMMARY["words"] and [w["i"] for w in WORDS] == list(range(len(WORDS)))
    assert [(w["M"], w["route"]) for w in WORDS] == sorted((w["M"], w["route"]) for w in WORDS)
    assert len({extend.ident(w["route"]) for w in WORDS}) == len(WORDS)
    assert SUMMARY["word_M"] == {str(m): c for m, c in sorted(collections.Counter(w["M"] for w in WORDS).items())}
    for w in WORDS:
        k = lay(w["route"], 7)
        assert k.score == 10 and len(k.cycles) == w["M"] and 300 <= w["M"] < 600
        assert w["held_at"] == w["class_at"][0] and len(w["class_at"]) == w["classes"]
        assert not any(at[0].startswith("data/corpus/") for at in w["class_at"])
        assert w["held_at"][0] in w["held_in"] and all((ROOT / f).is_file() for f in w["held_in"])
    for w in WORDS[:: len(WORDS) // 25]:
        cs = [class_of(at) for at in w["class_at"]]
        assert len(set(cs)) == len(cs) and [sha(c) for c in cs] == sorted(sha(c) for c in cs)
        assert census(cs[0]) == (w["M"], w["route"])
        for c in cs:
            assert any(g and extend.ident(g[0]) == extend.ident(w["route"])
                       for g in (G.main_path_of(c), G.main_path_of(c[::-1])))


def test_no_stored_main_path_of_the_record_side_is_left_out():
    """A sample of the stored classes of 5,906 in the folders that held the words' classes when the data was packed
    (later notes write folders of their own): each with census M from 300 to 599 reads as a word's main path."""
    folders = SUMMARY["word_folders"]
    assert folders and not any(f.startswith("data/corpus") for f in folders)
    idents = {extend.ident(w["route"]) for w in WORDS}
    pat = re.compile(r"(?<![0-9])[1-7]{%d}(?![0-9])" % L)
    seen = 0
    for f in folders:
        for p in sorted((ROOT / f).rglob("*")):
            if not p.is_file():
                continue
            cs = sorted({N.canon(w) for t in SS.texts(p, DATA) for w in pat.findall(t) if len(set(w)) == 7}, key=sha)
            for c in cs[:: max(1, len(cs) // 6)]:
                got = census(c)
                if got and 300 <= got[0] < 600:
                    assert extend.ident(got[1]) in idents, (p, got[0])
                    seen += 1
    assert seen


@functools.lru_cache(maxsize=None)
def profiles():
    return tuple(GP.profile(p["route"]) for p in PATHS)


def test_every_main_path_is_glued_from_its_words():
    """Each line is a different profile (value, 1-cycles in order, allowed pure loops: `glue_parts.profile`), glued
    from two words as its fields say, at least 8 rows from each, worth 10 (a string of 5,906 once loops finish it)."""
    g = SUMMARY["glue"]
    assert (g["codes"], g["value"], g["least"]) == ("all3", 10, 8) and g["main_paths"] == len(PATHS)
    assert [p["path"] for p in PATHS] == list(range(len(PATHS)))
    assert len(set(profiles())) == len(PATHS)
    assert g["orders"] == len({k[:2] for k in profiles()})
    joins = set(GL.code_list("all3"))
    for p in PATHS:
        assert p["route"] == glued(p) and p["join"] in joins
        assert p["i"] >= g["least"] and len(parse(WORDS[p["b"]]["route"])) - p["j"] >= g["least"]
        k = lay(p["route"], 7)
        assert k.score == p["value"] == 10 and len(k.cycles) == p["M"] == M_of(p["route"])
        assert p["rows"] == len(parse(p["route"]))
    # the parts: words a of part P are P*size .. (P+1)*size-1, and a main path is kept in the first part that met it
    size = g["size"]
    assert g["parts"] == (len(WORDS) + size - 1) // size
    assert [p["a"] // size for p in PATHS] == sorted(p["a"] // size for p in PATHS)


# words whose first rows begin a main path of the data (a word met later often adds none: both readings of every
# word are glued, so its gluings were met before): the first, the middle and the last of them
OWN = sorted({p["a"] for p in PATHS})


@pytest.mark.parametrize("a", [OWN[0], OWN[len(OWN) // 2], OWN[-1]])
def test_gluing_a_word_again_gives_no_main_path_left_out(a):
    """Word a glued again with every word (glue.glue, both readings of each): the profile of every main path worth 10
    with at least 8 rows from each word is in the data, and each main path the data has from word a comes out
    again."""
    g = SUMMARY["glue"]
    have = set(profiles())
    got = set()
    for r in GL.glue([WORDS[a]["route"]], [w["route"] for w in WORDS], g["codes"], g["value"], g["least"],
                     g["value"]):
        if r["route"] not in got:
            assert GP.profile(r["route"]) in have, (a, r)
            got.add(r["route"])
    mine = [p["route"] for p in PATHS if p["a"] == a]
    assert mine and set(mine) <= got


def test_the_verdicts():
    """settle with 10,000 nodes on every main path; the SAT finisher on the ones it left open."""
    s = SUMMARY["settle"]
    assert s["cap"] == 10000
    count = collections.Counter(p["settle"] for p in PATHS)
    assert {k: v for k, v in s.items() if k != "cap"} == dict(count)
    sat = collections.Counter(p["sat"] for p in PATHS if "sat" in p)
    assert all(("sat" in p) == (p["settle"] == "open") for p in PATHS)
    assert {k: v for k, v in SUMMARY["sat"].items() if k != "limit"} == dict(sat)
    again = collections.Counter(p["retry"] for p in PATHS if "retry" in p)
    assert all(("retry" in p) == (p.get("sat") == "open") for p in PATHS)
    assert {k: v for k, v in SUMMARY["retry"].items() if k != "limit"} == dict(again)
    # the SAT finisher reads the clock after each 50,000 conflicts, so a case can run past its limit (seconds of wall
    # time, on a busy machine), and one left open has always reached it
    assert all(p["sat_seconds"] >= SUMMARY["sat"]["limit"] - 0.05 for p in PATHS if p.get("sat") == "open")
    assert all(p["retry_seconds"] >= SUMMARY["retry"]["limit"] - 0.05 for p in PATHS if p.get("retry") == "open")
    assert SUMMARY["working_main_paths"] == sum(map(works, PATHS))
    assert SUMMARY["working_by_M"] == {str(m): c for m, c in sorted(collections.Counter(
        p["M"] for p in PATHS if works(p)).items())}
    assert SUMMARY["main_paths_by_M"] == {str(m): c for m, c in sorted(collections.Counter(
        p["M"] for p in PATHS).items())}
    for p in PATHS[:: len(PATHS) // 30]:
        r, _, nodes = extend.settle(p["route"], 7, 0, s["cap"])
        assert (r, int(nodes)) == (p["settle"], p["nodes"]), p["path"]
    quick = sorted((p for p in PATHS if p.get("sat") == "dead"), key=lambda p: p["sat_seconds"])[:2]
    for p in quick:
        assert finish(p["route"], "full", 60.0, "cadical195")["result"] == "dead", p["path"]


def test_every_working_main_path_is_finished_every_way():
    """finishes.jsonl.xz: each working main path once, with the number of its finishes (every.py; complete: the list
    is proved whole) and the loops of each finish that gives a new string."""
    assert [f["path"] for f in FINS] == [p["path"] for p in PATHS if works(p)]
    assert len(FINS) == SUMMARY["working_main_paths"]
    assert SUMMARY["every"] == dict(collections.Counter(f["every"] for f in FINS))
    for f in FINS:
        assert f["route"] == PATHS[f["path"]]["route"] and f["finishes"] >= 1 and f["every"] == "complete"
    for f in FINS[:: max(1, len(FINS) // 12)]:
        e = EV.every(f["route"], cap=50_000_000, most=100_000)
        assert e["result"] == f["every"] and len(e["finishes"]) == f["finishes"], f["path"]
        mine = {N.canon(build_string(f["route"], q)) for q in e["finishes"]}
        assert {NEW[x["k"]] for x in f["new"]} == mine - stored(), f["path"]
    assert SUMMARY["strings"] == sum(f["finishes"] for f in FINS)
    assert SUMMARY["main_paths_with_a_new_string"] == sum(1 for f in FINS if f["new"])


def test_every_new_string_is_built_and_new():
    seen = set()
    for f in FINS:
        for x in f["new"]:
            c = N.canon(build_string(f["route"], x["loops"]))
            assert c == NEW[x["k"]] and len(c) == L
            seen.add(x["k"])
    assert seen == set(range(len(NEW))) and len(NEW) == len(NEW_M) == SUMMARY["new_strings"]
    assert all(N.canon(c) == c and N.is_superpermutation(c, 7) for c in NEW)
    assert NEW == sorted(set(NEW)) and not (set(NEW) & stored())


def test_the_census_of_the_new_strings():
    """new_census_M.json: the census M of each new string (the lower of the two directions); those at an M where every
    stored string is longer (new_below_frontier) or as short (new_as_short_as_frontier) are read again, and a sample of
    the others."""
    by = collections.Counter(NEW_M)
    assert SUMMARY["new_by_census_M"] == {str(m): c for m, c in sorted(by.items())}
    front = {int(m): n for m, n in SUMMARY["frontier_before"].items()}
    assert SUMMARY["new_below_frontier"] == sorted([m, c] for m, c in by.items() if L < front.get(m, 99999))
    assert SUMMARY["new_as_short_as_frontier"] == sorted([m, c] for m, c in by.items() if L == front.get(m))
    edge = {m for m, c in SUMMARY["new_below_frontier"] + SUMMARY["new_as_short_as_frontier"]}
    pick = [j for j, m in enumerate(NEW_M) if m in edge][:: 9]
    pick += list(range(0, len(NEW), max(1, len(NEW) // 40)))
    for j in sorted(set(pick)):
        assert census(NEW[j])[0] == NEW_M[j], j


def test_at_the_values_of_5905_and_5904_only_the_known_main_paths_work():
    """The same words glued at values 15 and 20 (5,905 and 5,904 letters), settle with 100,000 nodes: the main paths
    that work are the known main paths of 5,905 (`extend.known_routes(5905)`), and every finish of each is a stored
    string; not one main path is worth 20."""
    h = SUMMARY["higher"]
    assert h["values"] == [15, 20] and h["main_paths"] == len(HIGHER) and h["by_value"] == {"15": len(HIGHER)}
    assert [p["path"] for p in HIGHER] == list(range(len(HIGHER)))
    keys = [GP.profile(p["route"]) for p in HIGHER]
    assert len(set(keys)) == len(HIGHER) and h["orders"] == len({k[:2] for k in keys})
    known = {extend.ident(r) for r in extend.known_routes(5905)}
    for p in HIGHER:
        assert p["route"] == glued(p) and p["i"] >= h["least"]
        assert len(parse(WORDS[p["b"]]["route"])) - p["j"] >= h["least"]
        k = lay(p["route"], 7)
        assert k.score == p["value"] and len(k.cycles) == p["M"] == M_of(p["route"]) and p["rows"] == len(parse(
            p["route"]))
        assert p["known"] == (extend.ident(p["route"]) in known)
        assert (p["settle"] == "works") == p["known"], p["path"]
    assert {k: v for k, v in h["settle"].items() if k != "cap"} == dict(collections.Counter(p["settle"]
                                                                                           for p in HIGHER))
    assert h["working_known"] == sum(p["known"] for p in HIGHER) == h["settle"]["works"]
    for p in HIGHER[:: len(HIGHER) // 20]:
        r, _, nodes = extend.settle(p["route"], 7, 0, h["settle"]["cap"])
        assert (r, int(nodes)) == (p["settle"], p["nodes"]), p["path"]
    stored5 = set(SS.stored(5905, 7, ROOT))
    got = set()
    for p in HIGHER:
        if p["settle"] == "works":
            e = EV.every(p["route"], cap=50_000_000, most=100_000)
            cs = {N.canon(build_string(p["route"], q)) for q in e["finishes"]}
            assert e["result"] == p["every"] and len(e["finishes"]) == p["finishes"] and p["stored"] == p["finishes"]
            assert cs <= stored5
            got |= cs
    assert len(got) == h["strings"] == h["strings_stored"]
