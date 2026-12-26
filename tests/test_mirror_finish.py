"""Mirror finish (issue 70): main paths that are their own mirror image, finished in mirror pairs with barred symbols."""
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("numba")
pytest.importorskip("ortools")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))

from superperm.corpus import canonical, decode  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import _perm, lay  # noqa: E402

DATA = ROOT / "data" / "mirror_finish"
EGAN_PATHS = {
    "666466646646664666": 52,
    "666646664466646666": 9,
    "56664666466466646665": 2,
    "6664664666446664664666": 9,
    "666366466646646664663666": 1,
    "666646646636636646646666": 8,
    "66466466466644666466466466": 2,
}


def egan_strings():
    return [line.split()[0] for line in open(ROOT / "data/known/egan_7_5906_all83.txt") if line.strip()]


def test_every_published_5906_is_its_own_mirror_image():
    from finish import renamed
    from mirror import kept_symbols, pair_problem, setup

    t = tables(7)
    lo = min(int(name[0]) for name in t.tc_names)
    strings = egan_strings()
    assert len(strings) == 83
    assert all(renamed(s) == renamed(s[::-1]) for s in strings)
    count, with_still = {}, 0
    for s in strings:
        text, loops = decode(s, 7)
        count[text] = count.get(text, 0) + 1
        D, why = setup(text)
        assert D is not None, why
        assert sorted(int(D["sq"][q]) for q in loops) == sorted(loops)            # the loops come in mirror pairs
        hm, use, on = pair_problem(D)
        assert set(loops) <= {int(q) for q in use} | {int(D["sq"][q]) for q in use}  # and all lie in the half-size problem
        never = set(range(7)) - {int(t.tc_names[q][0]) - lo for q in loops}
        assert never <= set(kept_symbols(D))                                        # a symbol that never hops is one the renaming keeps
        with_still += bool(never)
    assert count == EGAN_PATHS
    assert with_still == 44


def test_no_mirror_finish_when_a_1_cycle_is_kept_in_place():
    from mirror import kept_symbols, setup

    # centre join 312 or 231, or a middle row with an odd number of 1-cycles: refused
    for text in ("4[312]4", "64[312]46", "22[231]22", "636", "66366", "5"):
        assert setup(text) == (None, "keeps a 1-cycle in place"), text
    # centre join 321, a four-letter join, or the middle of an even row: fine
    for text, kept in (("6666", 3), ("66466", 3), ("66266", 3), ("666[4321]666", 5), ("666[4312]666", 3)):
        D, why = setup(text)
        assert D is not None, (text, why)
        assert len(kept_symbols(D)) == kept, text
    # the count behind the lemma: a renaming that swaps three pairs keeps 48 1-cycles; the loops that are their own
    # mirror image are the 24 in which the kept symbol hops through a kept order, and each holds exactly two of the 48
    t = tables(7)
    perms, place, index = _perm(7)
    lo = int(perms.min())
    p = np.arange(7 + lo)
    for a, b in ((0, 1), (2, 3), (4, 5)):
        p[lo + a], p[lo + b] = lo + b, lo + a
    ph = index[p[perms[:, ::-1]] @ place]
    sr = np.zeros(t.n_cycles, np.int64)
    sr[t.cyc] = t.cyc[ph]
    kept = set(np.flatnonzero(sr == np.arange(t.n_cycles)).tolist())
    assert len(kept) == 48
    own = [row for row in t.tc_cycles if sorted(int(sr[c]) for c in row) == sorted(int(c) for c in row)]
    with_kept = [row for row in own if kept & {int(c) for c in row}]
    assert len(with_kept) == 24 and all(len(kept & {int(c) for c in row}) == 2 for row in with_kept)
    assert sorted(c for row in with_kept for c in kept & {int(c) for c in row}) == sorted(kept)  # each kept 1-cycle in exactly one


def test_barred_symbol_refinds_a_published_5906():
    from finish import finish

    (rec,) = finish("666646646636636646646666", 6_000_000, 0, [(4,)])
    assert rec["result"] == "works" and rec["length"] == 5906 and rec["mirror"]
    assert canonical(rec["string"]) in {canonical(s) for s in egan_strings()}
    # with the wrong symbol barred the same main path is proved to have no such finish
    (rec,) = finish("666646646636636646646666", 1_000_000, 0, [(6,)])
    assert rec["result"] == "dead"


def test_two_barred_symbols_finish_a_new_5907_main_path():
    from finish import finish

    (rec,) = finish("66666[4321]66666", 2_000_000, 0, [(0, 4)])
    assert rec["result"] == "works" and rec["length"] == 5907 and rec["mirror"]
    assert is_superpermutation(rec["string"], 7)


def test_lister_finds_the_published_main_paths():
    from list_paths import THREE, grow, unique

    found = {}
    grow(11, 10, THREE, [6, 5, 4, 3], lambda text, total: found.__setitem__(text, total))
    paths = {text for text, L in unique(sorted(found, key=lambda s: (len(s), s)))}
    assert len(paths) == 15
    assert {p for p in EGAN_PATHS if len(lay(p, 7, 0).rows) <= 22} <= paths


def test_stored_strings():
    from finish import renamed

    rows = [json.loads(line) for line in open(DATA / "strings_mirror.jsonl")]
    assert len({canonical(r["string"]) for r in rows}) == len(rows)
    for r in rows:
        s = r["string"]
        assert len(s) == r["length"] == 5908 - r["value"] // 5
        assert is_superpermutation(s, 7)
        assert renamed(s) == renamed(s[::-1]) and r["mirror"]
        L = lay(r["route"], 7, 0)
        assert (len(L.rows), int(L.score)) == (r["rows"], r["value"])
    new = [r for r in rows if not r["known_before"]]
    assert sum(r["length"] == 5906 for r in new) >= 4 and sum(r["length"] == 5907 for r in new) >= 22
    assert len({r["route"] for r in new if r["length"] == 5906}) >= 2
    assert len({r["route"] for r in new if r["length"] == 5907}) >= 9


def test_stored_lists_are_mirror_symmetric():
    from mirror import setup

    for name in ("paths_value10_to_35_rows.jsonl.gz", "paths_value5_to_23_rows.jsonl.gz"):
        rows = [json.loads(line) for line in gzip.open(DATA / name, "rt")]
        for r in rows[::97]:
            D, why = setup(r["route"])
            assert D is not None, (r["route"], why)
            assert (int(D["L"].score), len(D["L"].rows)) == (r["V"], r["rows"])


def test_relatives_measure():
    from relatives import loop_maps, nearest, published

    maps = loop_maps()
    assert maps.shape == (10080, 840)
    pub = published(5906)
    assert len(pub) == 83
    B = np.zeros((len(pub), 840), np.float32)
    for i, (_, loops) in enumerate(pub):
        B[i, loops] = 1
    rows = [json.loads(line) for line in open(DATA / "strings_mirror.jsonl")]
    best = {}
    for r in rows:
        if r["length"] == 5906 and r["route"] not in best:
            best[r["route"]] = (nearest(r["loops"], maps, B)[0], len(r["loops"]))
    assert best["666646646636636646646666"] == (118, 118)                    # a published string is its own nearest
    assert best["6646646646663[213]66[132]3666466466466"] == (114, 114)      # a near relative of a published string
    assert best["66664664663[312]66[312]36646646666"] == (58, 118)           # a finish of its own


def test_bar_on_either_mirror_partner():
    from finish import solve
    from mirror import setup

    # This path swaps symbols 2 and 4. Removing both leaves an uncovered pair.
    D, why = setup("666646646636636646646666")
    assert D is not None, why
    assert D["relabel"][1] == "4"
    for barred in ((1, 3), (1,), (3,)):
        assert solve(D, barred, cap=10) == ("dead", None, 0)


def test_two_barred_symbols_on_remaining_four_letter_paths():
    from finish import finish

    # The first two-bar archive covered 584 of 588 value-10 paths through 30 rows.
    paths = [json.loads(line) for line in open(DATA / "paths_value10_four_letter_joins.jsonl")]
    paths = [r["route"] for r in paths if r["V"] == 10 and r["rows"] <= 30]
    assert len(paths) == 4
    for text in paths:
        results = finish(text, cap=2_000, bars=2)
        assert len(results) == 5
        assert all(r["result"] == "dead" for r in results)


def test_resume_keeps_decisions_and_highest_open_limit():
    from run_list import previous_runs

    records = [(1, "open", 10), (1, "open", 20), (1, "open", 15),
               (5, "open", 10), (5, "dead", 15), (5, "open", 20)]
    lines = [json.dumps(dict(route="r", still=[z], result=result, cap=cap)) for z, result, cap in records]
    assert previous_runs(lines, 1) == {"r": {(1,): ("open", 20), (5,): ("dead", 15)}}
    assert previous_runs(lines, 2) == {}


def test_resume_preserves_setup_refusals_across_families():
    from finish import finish
    from run_list import previous_runs

    refusal, = finish("636", bars=1)
    assert refusal["result"] == "keeps a 1-cycle in place"
    plain = dict(route="6666", result="open", still=[], cap=10)
    lines = [json.dumps(refusal), json.dumps(plain)]
    for bars in (0, 1, 2):
        runs = previous_runs(lines, bars)
        assert runs["636"] == {(): (refusal["result"], 0)}
        assert ("6666" in runs) == (bars == 0)
