"""The data of issues 309 and 317 (data/glue_5905): two glue runs at the values of 5,905 and 5,904.  pantone: the
Pantone side's 1,455 stored main paths of 5,906 glued with each other; known: the 91 spellings of the 28 known main
paths of 5,905 glued with 5,175 of the record side's other main paths of 5,906 and 5,907.  settle on every main path,
the SAT finisher on the open ones; only the 28 known main paths of 5,905 work."""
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
DATA = ROOT / "data" / "glue_5905"
REC = ROOT / "data" / "record_glue"
sys.path.insert(0, str(ROOT))
for d in ("between_ends", "region_walk", "sat_finish", "gather_corpus", "glue"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import extend  # noqa: E402
import gather as G  # noqa: E402
import glue as GL  # noqa: E402
import glue_parts as GP  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from satfin import finish  # noqa: E402
from superperm.routes import lay, mirror, parse, unparse  # noqa: E402

# Put between_ends last again: it has a walk.py of its own, and tests/test_symbol_reinsert.py imports
# experiments/symbol_reinsert/walk.py by name.
BETWEEN = str(ROOT / "experiments" / "between_ends")
while BETWEEN in sys.path:
    sys.path.remove(BETWEEN)
sys.path.append(BETWEEN)

SUMMARY = json.loads((DATA / "glue_5905_summary.json").read_text())
PARTS = json.loads((DATA / "parts.json").read_text())
WORDS = [json.loads(x) for x in lzma.open(DATA / "pantone_words.jsonl.xz", "rt")]
POINTERS = json.loads((DATA / "known_last_words.json").read_text())
PATHS = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
TOKEN = re.compile(r"\d|\[\d+\]")
RUNS = ("pantone", "known")
KNOWN = extend.known_routes(5905)
KNOWN_IDENTS = {extend.ident(r) for r in KNOWN}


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
    f, n, k = at
    return N.canon(words_of(f, n)[k])


@functools.lru_cache(maxsize=None)
def record_side():
    """The record side's main paths in the order of the known run's last words, each with its source: issue 305's
    words of 5,906 and of 5,907, then the working main paths of its part 1 and of its part 2."""
    w6 = [json.loads(x)["route"] for x in lzma.open(REC / "words.jsonl.xz", "rt")]
    w7 = [json.loads(x)["route"] for x in lzma.open(REC / "part2_words5907.jsonl.xz", "rt")]
    p1 = [json.loads(x) for x in lzma.open(REC / "main_paths.jsonl.xz", "rt")]
    p2 = [json.loads(x) for x in lzma.open(REC / "part2_main_paths.jsonl.xz", "rt")]
    out = [("w6", k, r) for k, r in enumerate(w6)] + [("w7", k, r) for k, r in enumerate(w7)]
    out += [("glue1", p["path"], p["route"]) for p in p1 if works(p)]
    out += [("glue2", p["path"], p["route"]) for p in p2 if works(p)]
    return tuple(out)


@functools.lru_cache(maxsize=None)
def last_words():
    at = {(name, k): r for name, k, r in record_side()}
    return tuple(at[tuple(p)] for p in POINTERS)


def first_words(run):
    return [w["route"] for w in WORDS] if run == "pantone" else list(KNOWN)


def second_words(run):
    return [w["route"] for w in WORDS] if run == "pantone" else list(last_words())


def glued(p):
    """The route of a glued main path from its glue fields: the first i rows of first word a (read backwards if ra),
    the join, the rows of last word b (backwards if rb) from row j on."""
    ta, tb = first_words(p["run"])[p["a"]], second_words(p["run"])[p["b"]]
    ra = parse(mirror(ta) if p["ra"] else ta)[: p["i"]]
    rb = parse(mirror(tb) if p["rb"] else tb)[p["j"]:]
    ra[-1] = (ra[-1][0], p["join"])
    return unparse(ra + rb)


@functools.lru_cache(maxsize=None)
def profiles():
    return tuple(GP.profile(p["route"]) for p in PATHS)


def of(run):
    return [p for p in PATHS if p["run"] == run]


def test_the_pantone_words_are_the_stored_main_paths_of_5906_of_the_pantone_side():
    """One word per stored class of 5,906 with census M of 600 or more in main f19b7ae (the notes merged since store
    none), by M and route: the census reading of the class, held where held_at says; each lays at 10."""
    assert len(WORDS) == SUMMARY["pantone_words"] == 1455 and [w["i"] for w in WORDS] == list(range(len(WORDS)))
    assert [(w["M"], w["route"]) for w in WORDS] == sorted((w["M"], w["route"]) for w in WORDS)
    assert len({extend.ident(w["route"]) for w in WORDS}) == len(WORDS)
    assert SUMMARY["pantone_word_M"] == {str(m): c for m, c in sorted(collections.Counter(w["M"]
                                                                                       for w in WORDS).items())}
    for w in WORDS:
        k = lay(w["route"], 7)
        assert k.score == 10 and len(k.cycles) == w["M"] and 600 <= w["M"] <= 720
        assert w["classes"] == len(w["class_at"]) == 1 and w["held_at"] == w["class_at"][0]
        assert not w["held_at"][0].startswith("data/corpus/") and w["held_at"][0] in w["held_in"]
        assert all((ROOT / f).is_file() for f in w["held_in"])
    assert SUMMARY["pantone_word_folders"] == sorted({"/".join(f.split("/")[:2]) for w in WORDS for f in w["held_in"]})
    for w in WORDS[:: len(WORDS) // 40] + WORDS[-1:]:
        c = class_of(w["held_at"])
        assert len(c) == 5906 and N.is_superpermutation(c, 7)
        assert census(c) == (w["M"], w["route"]), w["i"]


def test_no_stored_main_path_of_5906_of_the_pantone_side_is_left_out():
    """A sample of the stored classes of 5,906 in the folders that hold the words' classes: each with census M of 600
    or more reads as a word's main path."""
    folders = SUMMARY["pantone_word_folders"]
    assert folders and not any(f.startswith("data/corpus") for f in folders)
    idents = {extend.ident(w["route"]) for w in WORDS}
    pat = re.compile(r"(?<![0-9])[1-7]{5906}(?![0-9])")
    seen = 0
    for f in folders:
        for p in sorted((ROOT / f).rglob("*")):
            if not p.is_file():
                continue
            cs = sorted({N.canon(w) for t in SS.texts(p, DATA) for w in pat.findall(t) if len(set(w)) == 7}, key=sha)
            for c in cs[:: max(1, len(cs) // 4)]:
                got = census(c)
                if got and got[0] >= 600:
                    assert extend.ident(got[1]) in idents, (p, got[0])
                    seen += 1
    assert seen


def test_the_known_run_glues_the_known_main_paths_with_the_record_side():
    """First words: the 91 spellings of the 28 known main paths of 5,905.  Last words: each main path of the record
    side's (by `extend.ident`) once, at its first place in: issue 305's 856 words of 5,906, its 2,368 words of 5,907,
    the working main paths of its part 1, the working main paths of its part 2."""
    assert len(KNOWN) == 91 and len(KNOWN_IDENTS) == SUMMARY["known_first_idents"] == 28
    want, seen = [], set()
    for name, k, r in record_side():
        i = extend.ident(r)
        if i not in seen:
            seen.add(i)
            want.append([name, k])
    assert POINTERS == want
    assert SUMMARY["known_last_sources"] == dict(collections.Counter(p[0] for p in POINTERS))
    assert SUMMARY["runs"]["known"]["last_words"] == len(POINTERS) == 5175
    for r in last_words()[:: 50]:
        assert lay(r, 7).score in (5, 10, 17)


def test_every_main_path_is_glued_from_its_words():
    """Each line is a different profile of its run (value, 1-cycles in order, allowed pure loops:
    `glue_parts.profile`), glued from its two words as its fields say, at least 8 rows from each, worth 15 or 20,
    kept in the part that met it first."""
    assert [p["path"] for p in PATHS] == list(range(len(PATHS)))
    assert [p["run"] for p in PATHS] == sorted((p["run"] for p in PATHS), key=RUNS.index)
    joins = set(GL.code_list("all3"))
    for run in RUNS:
        g, rows = SUMMARY["runs"][run], of(run)
        keys = [profiles()[p["path"]] for p in rows]
        assert (g["codes"], g["values"], g["least"]) == ("all3", [15, 20], 8)
        assert g["first_words"] == len(first_words(run)) and g["last_words"] == len(second_words(run))
        assert g["parts"] == (g["first_words"] + g["size"] - 1) // g["size"]
        assert g["main_paths"] == len(rows) == len(set(keys)) and g["orders"] == len({k[:2] for k in keys})
        assert [p["part"] for p in rows] == sorted(p["part"] for p in rows)
        assert all(p["part"] == p["a"] // g["size"] for p in rows)
        assert g["parts_with_main_paths"] == sorted({p["part"] for p in rows})
        for p in rows:
            assert p["route"] == glued(p) and p["join"] in joins
            assert p["i"] >= g["least"] and len(parse(second_words(run)[p["b"]])) - p["j"] >= g["least"]
            kk = lay(p["route"], 7)
            assert kk.score == p["value"] in (15, 20) and len(kk.cycles) == p["M"] == M_of(p["route"])
            assert p["rows"] == len(parse(p["route"]))
            assert p["known"] == (extend.ident(p["route"]) in KNOWN_IDENTS)
        assert g["by_value"] == {str(v): c for v, c in sorted(collections.Counter(p["value"] for p in rows).items())}
        assert g["M_range"] == [min(p["M"] for p in rows), max(p["M"] for p in rows)]
        assert g["rows_range"] == [min(p["rows"] for p in rows), max(p["rows"] for p in rows)]


def test_the_per_part_counts():
    """parts.json: the summary line of every part of each run: words, gluings (every first word's reading, cut and
    join with every last word's reading and cut that lays within the values, at least 8 rows from each, before any
    main path is taken once), different routes, new orders of 1-cycles and new profiles."""
    assert set(PARTS) == set(RUNS)
    for run in RUNS:
        g, ps = SUMMARY["runs"][run], PARTS[run]
        n, size = g["first_words"], g["size"]
        assert [s["part"] for s in ps] == list(range(g["parts"]))
        assert [s["words"] for s in ps] == [min(size, n - size * P) for P in range(len(ps))]
        assert all(s["summary"] is True and s["new_orders"] <= s["new_paths"] <= s["routes"] <= s["glued"]
                   for s in ps)
        assert g["glued"] == sum(s["glued"] for s in ps) and g["routes"] == sum(s["routes"] for s in ps)
        count = collections.Counter(p["part"] for p in of(run))
        assert [s["new_paths"] for s in ps] == [count[P] for P in range(len(ps))]
    assert (SUMMARY["runs"]["pantone"]["glued"], SUMMARY["runs"]["known"]["glued"]) == (3361050, 36420370)


@pytest.mark.parametrize("run,P", [("pantone", 0), ("known", 18)])
def test_a_part_glued_again_gives_the_same_counts(run, P):
    """A part glued again (`glue.glue`): the same gluings and routes, and its main paths are the profiles of values 15
    to 20 that no earlier part met.  Part 0 of the Pantone run met all its 26 main paths; the known run's last part (one
    first word) meets none that earlier parts did not."""
    g, s = SUMMARY["runs"][run], PARTS[run][P]
    A = first_words(run)[P * g["size"]:(P + 1) * g["size"]]
    routes, glued_ = {}, 0
    for r in GL.glue(A, second_words(run), g["codes"], 15, g["least"], 20):
        glued_ += 1
        routes.setdefault(r["route"], r)
    assert (glued_, len(routes)) == (s["glued"], s["routes"])
    before = {k for k, p in zip(profiles(), PATHS) if p["run"] == run and p["part"] < P}
    first = {}
    for route in routes:
        k = GP.profile(route)
        if k not in before:
            first.setdefault(k, route)
    mine = [p["route"] for p in of(run) if p["part"] == P]
    assert len(first) == len(mine) == s["new_paths"] and set(first.values()) == set(mine)


# the first words of the known run that begin a main path of it: the first and the last of them
OWN = sorted({p["a"] for p in of("known")})


@pytest.mark.parametrize("a", [OWN[0], OWN[-1]])
def test_gluing_a_known_first_word_again_gives_no_main_path_left_out(a):
    """A first word of the known run glued again with every last word (`glue.glue`, both readings of each): the
    profile of every main path worth 15 to 20 with at least 8 rows from each word is in the run, and each main path
    the run has from that word comes out again."""
    g = SUMMARY["runs"]["known"]
    have = {k for k, p in zip(profiles(), PATHS) if p["run"] == "known"}
    got = set()
    for r in GL.glue([KNOWN[a]], list(last_words()), g["codes"], 15, g["least"], 20):
        if r["route"] not in got:
            assert GP.profile(r["route"]) in have, (a, r)
            got.add(r["route"])
    mine = [p["route"] for p in of("known") if p["a"] == a]
    assert mine and set(mine) <= got


def test_the_verdicts():
    """settle on every main path (10,000 nodes in the Pantone run, 100,000 in the known one) gives the stored result
    and node count; the SAT finisher (60 s) proves the open ones dead."""
    for run in RUNS:
        g, rows = SUMMARY["runs"][run], of(run)
        assert {k: v for k, v in g["settle"].items() if k != "cap"} == dict(collections.Counter(p["settle"]
                                                                                              for p in rows))
        assert all(("sat" in p) == (p["settle"] == "open") for p in rows)
        if "sat" in g:
            assert {k: v for k, v in g["sat"].items() if k != "limit"} == dict(collections.Counter(
                p["sat"] for p in rows if "sat" in p))
        assert g["dead_at_root"] == sum(1 for p in rows if p["settle"] == "dead" and p["nodes"] == 0)
        for p in rows:
            r, _, nodes = extend.settle(p["route"], 7, 0, g["settle"]["cap"])
            assert (r, int(nodes)) == (p["settle"], p["nodes"]), p["path"]
    opens = [p for p in PATHS if p["settle"] == "open"]
    assert len(opens) == 5 and all(p["run"] == "known" and p["sat"] == "dead" for p in opens)
    for p in opens:
        assert finish(p["route"], "full", 60.0, "cadical195")["result"] == "dead", p["path"]


def test_only_the_known_main_paths_of_5905_work():
    """No new main path of 5,905 or 5,904: in the Pantone run none works, in the known run the 28 that work are the 28
    known main paths of 5,905, each met once; none worth 20 works."""
    for run in RUNS:
        g, rows = SUMMARY["runs"][run], of(run)
        assert g["working"] == sum(map(works, rows)) and g["known"] == sum(p["known"] for p in rows)
        assert all(works(p) == p["known"] for p in rows)
        assert g["known_idents_met"] == len({extend.ident(p["route"]) for p in rows if p["known"]})
    assert SUMMARY["runs"]["pantone"]["working"] == 0
    k = of("known")
    assert {extend.ident(p["route"]) for p in k if works(p)} == KNOWN_IDENTS and sum(map(works, k)) == 28
    assert not any(works(p) for p in PATHS if p["value"] == 20)
