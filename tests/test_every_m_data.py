"""Data of issue 330 (docs/every_m.md): a string at every M.  Before this note no superpermutation was stored at
twelve values of M; sweeps from the shortest strings beside them asked for one loop more or one fewer with two
letters to spare, and two walks went down into the gap below M 280.

`sweeps.jsonl.xz` holds every sweep (`loop_wall.py sweep`), one line each: its start by place in the data (or by
number in `new_strings.txt.xz`), the settings, and every region with its answer and the string found.
`walks.jsonl.xz` holds the walks (`loop_wall.py shed`) the same way and `every_m_summary.json` the counts and the
shortest string at every M before and after.  M is read by pure loops: a 2-cycle that takes all six of its
two-letter steps, in the order of first visits, is a pure loop, and M = 720 - 5 x pure loops.  A string whose
reversal reads another M counts at both.
"""
from __future__ import annotations

import collections
import functools
import hashlib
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
DATA = ROOT / "data" / "every_m"
for sub in ("price_walk", "region_walk", "region_control"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import lagrange_sweep as LS  # noqa: E402
import loop_wall as LW  # noqa: E402
import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402

SUMMARY = json.loads((DATA / "every_m_summary.json").read_text())
# what data/ held beside this note's folder when the note was packed; later notes write folders of their own, and their
# strings may be shorter
EARLIER = """
SOURCE.md band band_walk between_ends carry_finish chain_parts corpus cross_finish crossed_loops descent
edge_assembly egan_150 egan_7_5906.txt egan_7_5906_kernel_666646664466646666_all9.txt egan_gap empty_middle
every_hop every_path far_descent fold_map forced_hop gap_lengths gap_move_codex gap_moves gap_up gap_walk glue
glue_5905 group_finish known letter_segments lift_from_six long_palindromes long_paths long_rings loop_counts
loop_first low_m_loops menu message_passing mid_lengths mirror_finish mixed_finish
n7_5905_rebuilt_from_teodorescu_kernel.txt near_5904 near_mirror near_palindromes never_hop open_pairs oscillation
other_spelling pantone_glue pantone_menu path_pieces path_relink plateau_walk powers price_walk price_walk_harvest
record_glue record_lengths record_range region_control region_walk ridge right_of_gap route_net route_training_set
rows_of_two rule_finish sat_finish segments set_walk sideways sideways_5905 soft_loops structure_census sym_chains
symbol_reinsert third_hop tokens tsp_chain two_regions walk_down wall wider_make wider_wall window_control
works_or_dead
""".split()
SWEEPS = [json.loads(x) for x in lzma.open(DATA / "sweeps.jsonl.xz", "rt")]
WALKS = [json.loads(x) for x in lzma.open(DATA / "walks.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
NEW_SET = frozenset(NEW)
NB = R.neighbours(7)
CYCLES = sorted(NB)
RUN = re.compile(r"(?<![0-9])[1-7]{5905,6500}(?![0-9])")
BY_NAME = {w["walk"]: w for w in WALKS}
POW = 8 ** np.arange(7, dtype=np.int64)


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


@functools.lru_cache(maxsize=None)
def settled(s):
    """The settled route of a string, which must give the string back (the tools take settled strings only)."""
    route = PW.settle(s)
    assert R.string_of(route) == s
    return route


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


def test_the_pure_loop_count_agrees_with_the_slow_one():
    for w in NEW[:12] + [string_of(sw["start"]) for sw in SWEEPS[:6]]:
        assert reading(w) == (5040, pure_loops(w)) and reading(w[::-1])[1] == pure_loops(w[::-1])


def test_the_new_strings_are_new_superpermutations():
    assert NEW == sorted(set(NEW)) and len(NEW) == SUMMARY["new"]
    for w in NEW:
        assert N.canon(w) == w and N.is_superpermutation(w, 7)
    _, like = stored()
    for w, p in like:
        assert N.canon(w) not in NEW_SET, p
    assert len(like) < 100


def test_the_new_strings_by_length_and_M():
    got = collections.Counter(f"{len(w)}:{mtext(ms_of(w))}" for w in NEW)
    assert dict(got) == SUMMARY["new_by_length_and_M"]
    assert dict(collections.Counter(len(w) for w in NEW)) == {int(k): v for k, v in SUMMARY["new_by_length"].items()}
    assert sum(1 for w in NEW if len(ms_of(w)) == 2) == SUMMARY["two_readings"]


def test_the_shortest_string_at_every_M_before_and_after():
    """Before: no superpermutation was stored at the M of `empty_before`; after: one is stored at every M from 5 to
    720 (M 0 would need a main path with no 1-cycle)."""
    before, _ = stored()
    assert {str(m): v for m, v in sorted(before.items())} == SUMMARY["shortest_before"]
    after = dict(before)
    for w in NEW:
        for m in ms_of(w):
            after[m] = min(after.get(m, 10 ** 9), len(w))
    assert {str(m): v for m, v in sorted(after.items())} == SUMMARY["shortest_after"]
    assert [m for m in range(5, 725, 5) if m not in before] == SUMMARY["empty_before"]
    assert SUMMARY["empty_before"] and SUMMARY["empty_after"] == [] and sorted(after) == list(range(5, 725, 5))


def test_every_sweep_asks_the_regions_it_says():
    """Each sweep asks the regions grown from every `every`-th 1-cycle in order, for a string of at most two letters
    more than its start with one loop more or one fewer by the walk's count, or (a sweep down) one letter fewer with
    the same loops."""
    for sw in SWEEPS:
        s0 = string_of(sw["start"])
        c0 = PW.counts(settled(s0))
        assert (c0["L"], c0["X"]) == (sw["start_L"], sw["start_X"]), sw["sweep"]
        lo, hi = sw["fewest_loops"], sw["loops"]
        up = (sw["target"] == c0["L"] + 2 and (lo, hi) in ((None, c0["X"] - 1), (c0["X"] + 1, None)))
        down = sw["target"] == c0["L"] - 1 and lo == hi == c0["X"]
        assert up or down, sw["sweep"]
        assert [r[0] for r in sw["regions"]] == CYCLES[::sw["every"]], sw["sweep"]
        assert (sw["size"], sw["seconds"], sw["seed"], sw["card"]) == (40, 120.0, 1, "kmtotalizer")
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


@pytest.mark.parametrize("name", [w["walk"] for w in WALKS])
def test_each_walk_steps_as_loop_wall_does(name):
    """Replays the walk's order of regions from its seed and checks every string it took."""
    w = BY_NAME[name]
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
    assert w["stopped"] or step == w["steps_asked"], name


def test_every_new_string_was_met_and_every_ref_points_where_it_says():
    used = set()
    refs = [sw["start"] for sw in SWEEPS + WALKS]
    refs += [r[7] for sw in SWEEPS for r in sw["regions"] if r[7] is not None]
    refs += [r[10] for w in WALKS for r in w["regions"] if r[10] is not None]
    for ref in refs:
        s = string_of(ref)
        if "new" in ref:
            used.add(ref["new"])
        else:
            assert N.canon(s) not in NEW_SET and len(s) == ref["class_at"][1]
    assert used == set(range(len(NEW)))


def test_the_summary_counts_the_runs():
    status = collections.Counter(r[1] for sw in SWEEPS for r in sw["regions"])
    assert dict(sorted(status.items())) == SUMMARY["sweep_status"]
    assert (SUMMARY["sweeps"], SUMMARY["sweep_regions"]) == (len(SWEEPS), sum(len(s["regions"]) for s in SWEEPS))
    ws = {}
    for w in WALKS:
        st = dict(sorted(collections.Counter(r[4] for r in w["regions"]).items()))
        ws[w["walk"]] = dict(regions=len(w["regions"]), status=st,
                             taken=sum(1 for r in w["regions"] if r[10] is not None),
                             steps=max((r[0] for r in w["regions"]), default=0), stopped=w["stopped"])
    assert ws == SUMMARY["walk_summary"]
    assert (SUMMARY["walks"], SUMMARY["walk_regions"]) == (len(WALKS), sum(len(w["regions"]) for w in WALKS))
    refs = [sw["start"] for sw in SWEEPS + WALKS]
    refs += [r[7] for sw in SWEEPS for r in sw["regions"] if r[7] is not None]
    refs += [r[10] for w in WALKS for r in w["regions"] if r[10] is not None]
    assert len({N.canon(string_of(ref)) for ref in refs}) == SUMMARY["distinct_strings"]


def test_two_regions_of_a_sweep_hold_no_such_string():
    """Two of the quickest "none" regions asked again (300 s each)."""
    rows = sorted((r[2], i, j) for i, sw in enumerate(SWEEPS) for j, r in enumerate(sw["regions"]) if r[1] == "none")
    for _, i, j in rows[:2]:
        sw = SWEEPS[i]
        route = settled(string_of(sw["start"]))
        free = LS.region_of(sw["regions"][j][0], sw["size"], NB, sw["seed"])
        status, _, _ = LW.one(route, free, sw["target"], 300.0, sw["fewest_loops"], sw["loops"], sw["card"])
        assert status == "none", (sw["sweep"], j)
