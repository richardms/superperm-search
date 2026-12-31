"""Data of issues 333 and 334 (docs/band_pieces.md): main paths and strings inside the band of M 455 to 600.

`new_strings.txt.xz` holds every new string (canonical, sorted).  `main_paths.jsonl.xz` holds every main path given
to the exact search, one line per start or part (`part`) and route: its group (`groups` of
`band_pieces_summary.json`), the result, the value sum(d - 5) - 5 sum(len(join) - 3), and for a working one the string
`judge.py` built, by its number in `new_strings.txt.xz` or its first place in the data (`class_at`, `as`).
`high_value_dead.jsonl.xz` holds the main paths worth 15 or 20 that lay and are dead, `sweeps.jsonl.xz` and
`walks.jsonl.xz` the sweeps and walks, `pieces.json` the versions of the band's free pieces and `rows_table.json` the
route counts of issue 333.  M is read by pure loops: a 2-cycle that takes all six of its two-letter steps, in the order
of first visits, is a pure loop, and M = 720 - 5 x pure loops.  A string whose reversal reads another M counts at both.
"""
from __future__ import annotations

import collections
import functools
import hashlib
import itertools
import json
import lzma
import random
import re
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "band_pieces"
sys.path.insert(0, str(ROOT))
for sub in ("price_walk", "region_walk", "region_control", "gather_corpus"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import lagrange_sweep as LS  # noqa: E402
import loop_wall as LW  # noqa: E402
import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from gather import main_path_of  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import lay, mirror, parse  # noqa: E402

SUMMARY = json.loads((DATA / "band_pieces_summary.json").read_text())
# what data/ held beside this note's folder when the note was packed; later notes write folders of their own, and their
# strings may be shorter
EARLIER = """
SOURCE.md band band_walk between_ends carry_finish chain_parts corpus cross_finish crossed_loops descent
edge_assembly egan_150 egan_7_5906.txt egan_7_5906_kernel_666646664466646666_all9.txt egan_gap empty_middle
every_hop every_m every_path far_descent fold_map forced_hop gap_lengths gap_move_codex gap_moves gap_up gap_walk
glue glue_5905 group_finish known letter_segments lift_from_six long_palindromes long_paths long_rings loop_counts
loop_first low_m_loops menu message_passing mid_lengths mirror_finish mixed_finish
n7_5905_rebuilt_from_teodorescu_kernel.txt near_5904 near_mirror near_palindromes never_hop open_pairs oscillation
other_spelling pantone_glue pantone_menu path_pieces path_relink plateau_walk powers price_walk price_walk_harvest
record_glue record_lengths record_range region_control region_walk ridge right_of_gap route_net route_training_set
rows_of_two rule_finish sat_finish segments set_walk sideways sideways_5905 soft_loops structure_census sym_chains
symbol_reinsert third_hop tokens tsp_chain two_regions walk_down wall wider_make wider_wall window_control
works_or_dead
""".split()
GROUPS = SUMMARY["groups"]
MAIN = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
HIGH = [json.loads(x) for x in lzma.open(DATA / "high_value_dead.jsonl.xz", "rt")]
SWEEPS = [json.loads(x) for x in lzma.open(DATA / "sweeps.jsonl.xz", "rt")]
WALKS = [json.loads(x) for x in lzma.open(DATA / "walks.jsonl.xz", "rt")]
PIECES = json.loads((DATA / "pieces.json").read_text())
ROWS_TABLE = json.loads((DATA / "rows_table.json").read_text())
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
NEW_SET = frozenset(NEW)
NB = R.neighbours(7)
CYCLES = sorted(NB)
RUN = re.compile(r"(?<![0-9])[1-7]{5905,6500}(?![0-9])")
LOOP_WALKS = [w for w in WALKS if w["tool"] == "loop_wall.py shed"]
PRICE_WALKS = [w for w in WALKS if w["tool"] == "price_walk.py (sideways)"]
POW = 8 ** np.arange(7, dtype=np.int64)
B = "666646646666"


@functools.lru_cache(maxsize=None)
def words_of(f, n):
    """The words of exactly n digits 1 to 7 in the texts of a data file, in order."""
    pat = re.compile(r"(?<![0-9])[1-7]{%d}(?![0-9])" % n)
    return tuple(w for t in SS.texts(ROOT / f) for w in pat.findall(t))


def renamed(base, how):
    """The string `how` = [map, rev] makes of a word: reversed if rev, symbol c renamed map[c - 1]."""
    m, rev = how
    t = base[::-1] if rev else base
    return t.translate(str.maketrans("1234567", m))


@functools.lru_cache(maxsize=None)
def string_of_ref(ref_json):
    ref = json.loads(ref_json)
    if "new" in ref:
        return renamed(NEW[ref["new"]], ref["as"])
    f, n, k = ref["class_at"]
    assert not f.startswith("data/corpus/") and DATA not in (ROOT / f).parents
    return renamed(words_of(f, n)[k], ref["as"])


def string_of(ref):
    return string_of_ref(json.dumps(ref, sort_keys=True))


def canon_of(ref):
    """The canonical form of the string a reference names (a new one is stored canonical)."""
    if "new" in ref:
        return NEW[ref["new"]]
    return N.canon(string_of(ref))


@functools.lru_cache(maxsize=None)
def settled(s):
    """The settled route of a string, which must give the string back (the tools take settled strings only)."""
    route = PW.settle(s)
    assert R.string_of(route) == s
    return route


def value(text):
    rows = parse(text)
    return sum(d - 5 for d, j in rows) - 5 * sum(len(j) - 3 for d, j in rows[:-1] if j)


@functools.lru_cache(maxsize=None)
def ident(text):
    """The same for every way of writing one main path, and for its mirror image: the 1-cycles it visits in order."""
    a, b = lay(text), lay(mirror(text))
    assert a is not None and b is not None, text
    return min(tuple(a.cycles), tuple(b.cycles))


def reading(w):
    """(number of different permutations, pure loops) of one reading of a word: the windows of seven different
    letters in order of first visits, and the 2-cycles all six of whose two-letter steps are taken."""
    a = np.frombuffer(w.encode(), dtype=np.uint8).astype(np.int64) - 49
    win = np.lib.stride_tricks.sliding_window_view(a, 7)
    mask = np.zeros(len(win), dtype=np.int64)
    for i in range(7):
        mask |= 1 << win[:, i]
    pos = np.nonzero(mask == 127)[0]
    _, first = np.unique(win[pos] @ POW, return_index=True)
    fpos = pos[np.sort(first)]
    p = win[fpos]
    step = (np.diff(fpos) == 2) & (p[1:, 5] == p[:-1, 1]) & (p[1:, 6] == p[:-1, 0])
    p = p[np.nonzero(step)[0]]
    rest = p[:, 1:]
    k = np.argmin(rest, axis=1)
    rest = np.take_along_axis(rest, (k[:, None] + np.arange(6)[None, :]) % 6, axis=1)
    _, cnt = np.unique(p[:, 0] * 8 ** 6 + rest @ POW[:6], return_counts=True)
    return len(first), int((cnt == 6).sum())


def pure_loops(w):
    """The same count the slow way, to check `reading`."""
    first, seen = [], set()
    for i in range(len(w) - 6):
        p = w[i:i + 7]
        if len(set(p)) == 7 and p not in seen:
            seen.add(p)
            first.append((i, p))
    steps = collections.Counter()
    for (i, p), (j, q) in zip(first, first[1:]):
        if j - i == 2 and q[5] == p[1] and q[6] == p[0]:
            rest = p[1:]
            k = rest.index(min(rest))
            steps[p[0] + rest[k:] + rest[:k]] += 1
    return sum(1 for v in steps.values() if v == 6)


def ms_of(w):
    """The M of both readings of a superpermutation, or None if w is not one."""
    n, x = reading(w)
    if n != 5040:
        return None
    return tuple(sorted({720 - 5 * x, 720 - 5 * reading(w[::-1])[1]}))


def mtext(ms):
    return "/".join(map(str, ms))


def invariant(w):
    """A fingerprint that renaming and reversal keep: the gaps between the windows of seven different letters, in
    order (the smaller of the two readings)."""
    a = np.frombuffer(w.encode(), dtype=np.uint8).astype(np.int64) - 49
    win = np.lib.stride_tricks.sliding_window_view(a, 7)
    mask = np.zeros(len(win), dtype=np.int64)
    for i in range(7):
        mask |= 1 << win[:, i]
    g = np.diff(np.nonzero(mask == 127)[0]).astype(np.uint8).tobytes()
    return min(g, g[::-1])


def outside_kept(route: list, free: set, s: str) -> bool:
    """Every piece of the route outside the region is in the new string letter for letter."""
    return all(R.string_of(piece) in s for piece in R.pieces(route, free) if R.one_cycle(piece[0]) not in free)


@functools.lru_cache(maxsize=None)
def stored():
    """Every word of 5,905 to 6,500 digits 1 to 7 in the EARLIER data (data/corpus too): the shortest superpermutation
    at every M, and the words that read like a new string (length and gaps)."""
    want = {(len(w), invariant(w)) for w in NEW}
    lengths = {len(w) for w in NEW}
    best, like, seen = {}, [], set()
    for p in sorted(q for name in EARLIER for q in [ROOT / "data" / name, *(ROOT / "data" / name).rglob("*")]):
        if p.is_file():
            for t in SS.texts(p, DATA):
                for w in RUN.findall(t):
                    key = hashlib.blake2b(w.encode(), digest_size=16).digest()
                    if key in seen or len(set(w)) != 7:
                        continue
                    seen.add(key)
                    if len(w) in lengths and (len(w), invariant(w)) in want:
                        like.append((w, p))
                    ms = ms_of(w)
                    for m in ms or ():
                        best[m] = min(best.get(m, 10 ** 9), len(w))
    return best, like


@functools.lru_cache(maxsize=None)
def working_idents():
    """group -> the main paths (by `ident`) of its working lines."""
    out = collections.defaultdict(set)
    for line in MAIN:
        if line["result"] == "works":
            out[line["group"]].add(ident(line["route"]))
    return out


def test_the_pure_loop_count_agrees_with_the_slow_one():
    for w in NEW[:8] + NEW[-4:] + [string_of(sw["start"]) for sw in SWEEPS[:4]]:
        assert reading(w) == (5040, pure_loops(w)) and reading(w[::-1])[1] == pure_loops(w[::-1])


def test_the_new_strings_are_new_superpermutations():
    assert NEW == sorted(set(NEW)) and len(NEW) == SUMMARY["new"]
    for w in NEW:
        assert N.canon(w) == w and reading(w)[0] == 5040
    for w in NEW[:: len(NEW) // 25]:
        assert N.is_superpermutation(w, 7)
    _, like = stored()
    for w, p in like:
        assert N.canon(w) not in NEW_SET, p
    assert len(like) < 1000


def test_the_new_strings_by_length_and_M():
    got = collections.Counter(f"{len(w)}:{mtext(ms_of(w))}" for w in NEW)
    assert dict(got) == SUMMARY["new_by_length_and_M"]
    assert dict(collections.Counter(len(w) for w in NEW)) == {int(k): v for k, v in SUMMARY["new_by_length"].items()}
    assert sum(1 for w in NEW if len(ms_of(w)) == 2) == SUMMARY["two_readings"]


def test_the_shortest_string_at_every_M_before_and_after():
    """After this note the shortest stored string is shorter at every M from 460 to 600."""
    before, _ = stored()
    assert {str(m): v for m, v in sorted(before.items())} == SUMMARY["shortest_before"]
    after = dict(before)
    for w in NEW:
        for m in ms_of(w):
            after[m] = min(after.get(m, 10 ** 9), len(w))
    assert {str(m): v for m, v in sorted(after.items())} == SUMMARY["shortest_after"]
    shorter = [m for m in sorted(after) if after[m] < before.get(m, 10 ** 9)]
    assert shorter == SUMMARY["shorter_at"] == list(range(460, 605, 5))
    assert all(after[m] == 5908 for m in range(530, 605, 5)) and before[455] == after[455] == 5912


def test_every_main_path_line_has_its_value_and_its_string():
    """A main path worth v gives a string of 5,908 - v / 5 letters; the string named is a superpermutation."""
    assert len(MAIN) == SUMMARY["main_path_lines"]
    names = [g["group"] for g in GROUPS]
    assert {line["group"] for line in MAIN} <= set(names)
    for line in MAIN:
        assert value(line["route"]) == line["value"] and line["result"] in ("works", "dead"), line["route"]
        if line["result"] == "works":
            s = string_of(line["string"])
            assert len(s) == 5908 - line["value"] // 5 and line["value"] % 5 == 0
        else:
            assert line["string"] is None
    for line in random.Random(334).sample([x for x in MAIN if x["string"]], 60):
        assert reading(string_of(line["string"]))[0] == 5040


def test_a_sample_of_working_main_paths_is_read_back_from_its_string():
    rng = random.Random(1)
    works = [x for x in MAIN if x["result"] == "works"]
    for line in rng.sample(works, 150):
        got = main_path_of(string_of(line["string"]))
        assert got is not None and ident(got[0]) == ident(line["route"]), line["route"]


def test_the_groups_count_their_lines():
    seen_ids, seen_new = set(), set()
    by = collections.defaultdict(list)
    for line in MAIN:
        by[line["group"]].append(line)
    for g in GROUPS:
        lines = by[g["group"]]
        parts = collections.Counter(x["part"] for x in lines)
        assert len(parts) <= g["files"] <= g["starts"] and len(g["mapl_runs"]) <= g["starts"], g["group"]
        for r in g["mapl_runs"]:
            got = [c for p, c in parts.items() if p.endswith(f"_s{r['seed']}")]
            assert sum(got) == r["open_at_cap"] and r["edits"] == 20_000_000, (g["group"], r["seed"])
        res = collections.Counter(x["result"] for x in lines)
        ids = working_idents()[g["group"]]
        strs = {canon_of(x["string"]) for x in lines if x["string"]}
        new = {c for c in strs if c in NEW_SET}
        assert (g["candidates"], g["different_routes"], g["results"]) == (
            len(lines), len({x["route"] for x in lines}), dict(sorted(res.items()))), g["group"]
        assert (g["paths"], g["new_paths"], g["strings"], g["new_strings"]) == (
            len(ids), len(ids - seen_ids), len(strs), len(new - seen_new)), g["group"]
        seen_ids |= ids
        seen_new |= new


def test_a_sample_of_dead_main_paths_is_not_finished_by_settle():
    """`judge.py` ran `settle` to 30,000 steps, then the SAT finisher on what was left open: again, none works."""
    dead = [x for x in MAIN if x["result"] == "dead"]
    got = collections.Counter(settle(x["route"], 7, 0, 30_000)[0] for x in random.Random(7).sample(dead, 10))
    assert set(got) <= {"dead", "open"} and got["dead"] >= 1


def test_every_combination_of_the_free_pieces_works():
    """The skeleton end, B, B, X, B, B, Y, end joined by [4321]: the versions are those of the working main paths
    found before the transplants, each piece's versions are all worth the same, and every one of the 52,920
    combinations lays, is worth 0 and is a working main path of the data; they are 4,480 different main paths (the
    others are other spellings, joins 132 and 213)."""
    early = [g["group"] for g in GROUPS[:[g["group"] for g in GROUPS].index("product") + 1]]
    found = [set() for _ in range(8)]
    for line in MAIN:
        if line["group"] in early and line["result"] == "works":
            for z in (line["route"], mirror(line["route"])):
                p = z.split("[4321]")
                if len(p) == 8 and p[1] == p[2] == p[4] == p[5] == B:
                    for i in (0, 3, 6, 7):
                        found[i].add(p[i])
                    break
    versions = [PIECES["first_end"], PIECES["X"], PIECES["Y"], PIECES["last_end"]]
    assert [sorted(found[i]) for i in (0, 3, 6, 7)] == versions and list(map(len, versions)) == [10, 18, 14, 21]
    assert PIECES["values"] == dict(first_end=[7], X=[6], Y=[2], last_end=[-12], B=8) and value(B) == 8
    works = set().union(*(working_idents()[g] for g in early))
    ids = set()
    for a, x, y, b in itertools.product(*versions):
        t = "[4321]".join((a, B, B, x, B, B, y, b))
        assert value(t) == 0
        ids.add(ident(t))
    assert len(ids) == 4480 and ids <= works


def test_the_high_value_main_paths_lay_and_are_dead():
    """Swaps at a [4321] worth 15 (band with record, band with band) and transplants from M 455 worth 15 or 20:
    one line per main path, each dead; those decided by `settle` are dead again."""
    keys = set()
    for line in HIGH:
        assert value(line["route"]) == line["value"] in (15, 20) and line["result"] == "dead"
        k = (line["test"], ident(line["route"]))
        assert k not in keys
        keys.add(k)
        if line["by"] == "settle":
            assert settle(line["route"], 7, 0, 200_000)[0] == "dead", line["route"]
    got = collections.Counter(f'{x["test"]}:{x["value"]}:{x["by"]}' for x in HIGH)
    assert dict(sorted(got.items())) == SUMMARY["high_value_dead"]


def test_every_sweep_asks_the_regions_it_says():
    for sw in SWEEPS:
        c0 = PW.counts(settled(string_of(sw["start"])))
        assert (c0["L"], c0["X"]) == (sw["start_L"], sw["start_X"]), sw["sweep"]
        lo, hi = sw["fewest_loops"], sw["loops"]
        assert not (lo is not None and lo <= c0["X"] and (hi is None or c0["X"] <= hi)) or sw["target"] < c0["L"]
        asked = [r[0] for r in sw["regions"]]
        every = CYCLES[::sw["every"]]
        assert asked == every[:len(asked)] and (sw["stopped"] or len(asked) == len(every)), sw["sweep"]
        assert (sw["size"], sw["seconds"], sw["card"]) == (40, 120.0, "kmtotalizer")
        for r in sw["regions"]:
            assert r[1] in ("found", "none", "time") and (r[1] == "found") == (r[7] is not None)


def test_every_string_a_sweep_found_lies_in_its_region_and_window():
    for sw in SWEEPS:
        route = settled(string_of(sw["start"]))
        lo, hi = sw["fewest_loops"], sw["loops"]
        for r in sw["regions"]:
            if r[7] is None:
                continue
            s = string_of(r[7])
            c = PW.counts(settled(s))
            assert N.is_superpermutation(s, 7) and c["L"] <= sw["target"], (sw["sweep"], r[0])
            assert (lo is None or c["X"] >= lo) and (hi is None or c["X"] <= hi), (sw["sweep"], r[0])
            assert outside_kept(route, LS.region_of(r[0], sw["size"], NB, sw["seed"]), s), (sw["sweep"], r[0])


@pytest.mark.parametrize("name", [w["walk"] for w in LOOP_WALKS])
def test_each_walk_steps_as_loop_wall_does(name):
    """Replays the walk's order of regions from its seed and checks every string it took (all four were stopped by
    hand once their new loops were no longer pure)."""
    w = next(x for x in LOOP_WALKS if x["walk"] == name)
    cur = settled(string_of(w["start"]))
    assert {k: PW.counts(cur)[k] for k in w["start_counts"]} == w["start_counts"]
    rng = random.Random(w["seed"])
    rows = iter(w["regions"])
    nrows = len(w["regions"])
    used = 0
    step = 0
    while used < nrows:
        step += 1
        order = list(CYCLES[::w["every"]])
        rng.shuffle(order)
        c = PW.counts(cur)
        taken = None
        for s in range(w["slack"] + 1):
            for cyc in order:
                if used == nrows:
                    assert w["stopped"], name
                    return
                r = next(rows)
                used += 1
                assert r[:4] == [step, "shed", s, cyc], (name, used)
                if r[10] is not None:
                    taken = (r, s)
                    break
                assert r[4] in ("none", "time"), (name, used)
            if taken:
                break
        if taken is None:
            assert used == nrows, name
            return
        r, s = taken
        t = string_of(r[10])
        new = settled(t)
        cn = PW.counts(new)
        assert r[4] == "found" and N.is_superpermutation(t, 7) and cn["L"] <= c["L"] + s, (name, step)
        assert (cn["X"] >= c["X"] + 1) if w["gain"] else (cn["X"] <= c["X"] - 1), (name, step)
        assert outside_kept(cur, LS.region_of(r[3], w["size"], NB, w["seed"]), t), (name, step)
        cur = new
        if w["down"]:
            for cyc in order:
                if used == nrows:
                    assert w["stopped"], name
                    return
                r = next(rows)
                used += 1
                assert r[:4] == [step, "down", 0, cyc], (name, used)
                if r[10] is None:
                    assert r[4] in ("none", "time"), (name, used)
                    continue
                t = string_of(r[10])
                new = settled(t)
                c, cn = PW.counts(cur), PW.counts(new)
                assert r[4] == "found" and N.is_superpermutation(t, 7) and cn["L"] < c["L"], (name, step)
                assert (cn["X"] >= c["X"]) if w["gain"] else (cn["X"] <= c["X"]), (name, step)
                assert outside_kept(cur, LS.region_of(cyc, w["size"], NB, w["seed"]), t), (name, step)
                cur = new
    assert w["stopped"], name


def test_the_price_walks_keep_their_length_and_loops():
    """The price walks at the true length with the loops kept (sideways steps allowed): from the first band strings
    at M 580 and (issue 333) from the 5,927 at M 520; no region held anything shorter, and every sideways step is a
    superpermutation of the same length and loops."""
    for w in PRICE_WALKS:
        s0 = string_of(w["start"])
        c0 = PW.counts(settled(s0))
        assert {k: c0[k] for k in w["start_counts"]} == w["start_counts"], w["walk"]
        assert w["loops"] == w["fewest_loops"] == c0["X"] and w["sideways"], w["walk"]
        for r in w["regions"]:
            assert r[3] in ("none", "side", "time"), (w["walk"], r[:2])
            assert (r[3] == "side") == (r[8] is not None), (w["walk"], r[:2])
            if r[8] is not None:
                s = string_of(r[8])
                c = PW.counts(settled(s))
                assert N.is_superpermutation(s, 7) and (c["L"], c["X"]) == (c0["L"], c0["X"]), (w["walk"], r[:2])
    assert {w["walk"] for w in PRICE_WALKS} >= {"probe520_r80", "probe520_r160"}


def test_every_new_string_was_met_and_every_ref_points_where_it_says():
    used = set()
    refs = [x["string"] for x in MAIN if x["string"]]
    refs += [sw["start"] for sw in SWEEPS] + [w["start"] for w in WALKS]
    refs += [r[7] for sw in SWEEPS for r in sw["regions"] if r[7] is not None]
    refs += [r[10] for w in LOOP_WALKS for r in w["regions"] if r[10] is not None]
    refs += [r[8] for w in PRICE_WALKS for r in w["regions"] if r[8] is not None]
    for ref in refs:
        if "new" in ref:
            used.add(ref["new"])
        else:
            s = string_of(ref)
            assert N.canon(s) not in NEW_SET and len(s) == ref["class_at"][1]
    assert used == set(range(len(NEW)))


def test_the_summary_counts_the_runs():
    status = collections.Counter(r[1] for sw in SWEEPS for r in sw["regions"])
    assert dict(sorted(status.items())) == SUMMARY["sweep_status"]
    assert (SUMMARY["sweeps"], SUMMARY["sweep_regions"]) == (len(SWEEPS), sum(len(s["regions"]) for s in SWEEPS))
    assert (SUMMARY["walks"], SUMMARY["walk_regions"]) == (len(WALKS), sum(len(w["regions"]) for w in WALKS))
    refs = [x["string"] for x in MAIN if x["string"]]
    refs += [sw["start"] for sw in SWEEPS] + [w["start"] for w in WALKS]
    refs += [r[7] for sw in SWEEPS for r in sw["regions"] if r[7] is not None]
    refs += [r[10] for w in LOOP_WALKS for r in w["regions"] if r[10] is not None]
    refs += [r[8] for w in PRICE_WALKS for r in w["regions"] if r[8] is not None]
    assert len({canon_of(ref) for ref in refs}) == SUMMARY["distinct_strings"]


def test_two_regions_of_a_sweep_hold_no_such_string():
    """Two of the quickest "none" regions asked again (300 s each)."""
    rows = sorted((r[2], i, j) for i, sw in enumerate(SWEEPS) for j, r in enumerate(sw["regions"]) if r[1] == "none")
    for _, i, j in rows[:2]:
        sw = SWEEPS[i]
        route = settled(string_of(sw["start"]))
        free = LS.region_of(sw["regions"][j][0], sw["size"], NB, sw["seed"])
        status, _, _ = LW.one(route, free, sw["target"], 300.0, sw["fewest_loops"], sw["loops"], sw["card"])
        assert status == "none", (sw["sweep"], j)


def test_the_rows_table_of_issue_333():
    """For the shortest string at each M from 300 to 720 then stored: L = 5,765 + X + Y, rows = 1 + w3 + w4 +
    more, and the main path's 1-cycles (720 - 5 X) a row."""
    assert sorted(map(int, ROWS_TABLE)) == list(range(300, 725, 5))
    for m, r in ROWS_TABLE.items():
        assert r["L"] == 5765 + r["X"] + r["Y"] and r["rows"] == 1 + r["w3"] + r["w4"] + r["more"], m
        assert r["main"] == 720 - 5 * r["X"] and r["per_row"] == round(r["main"] / r["rows"], 2), m
        assert (ROOT / r["file"]).is_file(), m
