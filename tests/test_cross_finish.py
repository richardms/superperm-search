"""Crossing finishes, complete lists of finishes, and re-solved regions (docs/cross_finish.md, issue 73)."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("ortools")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "cross_finish"))
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))
sys.path.insert(0, str(ROOT))

from cross import MainPath, close, loops_of, read, run  # noqa: E402
from every import every  # noqa: E402
from flips import all_flips, close_flips, flips_of  # noqa: E402
from hops import read as hops_read  # noqa: E402
from regions import neighbours  # noqa: E402
from superperm.corpus import canonical, relabel_from_start  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import build_string  # noqa: E402

EGAN = str(ROOT / "data" / "known" / "egan_7_5906_all83.txt")
PATH = "666646646636636646646666"            # one of Egan's main paths, eight published finishes


def own_mirror(w):
    return relabel_from_start(w) == relabel_from_start(w[::-1])


def test_loops_are_read_off_the_string():
    fins = read(EGAN)[PATH]
    w = build_string(PATH, fins[0], 7, 0)
    assert loops_of(w) == sorted(fins[0])


def test_swapping_every_part_gives_the_other_finish_and_one_part_a_new_one():
    fins = read(EGAN)[PATH]
    P = MainPath(PATH)
    trees = [P.tree(f) for f in fins]
    assert all(t is not None for t in trees)
    best = max(((i, j) for i in range(len(fins)) for j in range(len(fins)) if i != j),
               key=lambda ij: len(P.parts(trees[ij[0]], trees[ij[1]])))
    i, j = best
    parts = P.parts(trees[i], trees[j])
    assert len(parts) >= 2
    f = set(fins[i])
    for k1, k2 in parts:
        assert {c for q, h in k1 for c in P.brings(q, h)} == {c for q, h in k2 for c in P.brings(q, h)}
        f = (f - {q for q, _ in k1}) | {q for q, _ in k2}
    assert f == set(fins[j])
    k1, k2 = parts[0]
    g = (set(fins[i]) - {q for q, _ in k1}) | {q for q, _ in k2}
    w = P.string(g)
    assert w and len(w) == 5906 and is_superpermutation(w, 7)
    assert all(own_mirror(P.string(x)) for x in fins)            # Egan's are their own mirror image


def test_closing_under_swaps_gives_new_strings_that_are_not_mirror_images():
    fins = read(EGAN)[PATH]
    r = run(PATH, fins)
    assert (r["given"], r["finishes"], len(r["new"])) == (8, 32, 12)
    for x in r["new"]:
        assert x["length"] == 5906 and is_superpermutation(x["string"], 7) and not own_mirror(x["string"])
    assert len({canonical(x["string"]) for x in r["new"]}) == 12


def sha(w):
    return hashlib.sha256(canonical(w).encode()).hexdigest()[:16]


def test_every_finish_of_a_known_main_path_of_5905():
    row = json.loads(open(ROOT / "data" / "cross_finish" / "every_finish_5905.jsonl").readline())
    a = every(row["route"])
    assert a["result"] == "complete" and a["finishes"] == row["finishes"] and len(a["finishes"]) == 4
    for f, h in zip(a["finishes"], row["strings"]):
        w = build_string(row["route"], f, 7, 0)
        assert len(w) == 5905 and is_superpermutation(w, 7) and sha(w) == h


def test_the_complete_lists_of_all_91_main_paths_give_the_published_strings_and_no_other():
    rows = [json.loads(x) for x in open(ROOT / "data" / "cross_finish" / "every_finish_5905.jsonl")]
    assert len(rows) == 91 and all(len(r["finishes"]) == 4 for r in rows)
    reached = set(open(ROOT / "data" / "cross_finish" / "strings_5905_reached.txt").read().split())
    assert len(reached) == 98 and {h for r in rows for h in r["strings"]} == reached
    different = {frozenset(r["strings"]) for r in rows}             # spellings of one path share their strings
    assert len(different) == 28 and sorted(len(d) for d in different) == [2] * 7 + [4] * 21
    assert sum(len(d) for d in different) == 98
    stored = {s for f in (ROOT / "data" / "known" / "5905").iterdir() for s in hops_read(str(f), 7)}
    assert len(stored) >= 80 and all(sha(s) in reached for s in stored)


def test_the_flip_table():
    index = all_flips(7)
    pairs = {(a, b) for v in index.values() for a, b in v}
    assert len(pairs) == 5040 and all((b, a) in pairs for a, b in pairs)
    P = MainPath("5")
    for a, b in sorted(pairs, key=lambda ab: sorted(ab[0]))[::97]:
        one, two = ({c for q, h in k for c in P.brings(q, h)} for k in (a, b))
        assert one == two and len(one) == 20 and len({q for q, _ in a} | {q for q, _ in b}) == 8


def test_flips_need_no_second_finish():
    fins = read(EGAN)[PATH]
    P = MainPath(PATH)
    given = {frozenset(f) for f in fins}
    trees = close_flips(P, fins[:1])
    assert len(trees) > 1
    for f in trees:
        w = P.string(f)
        assert w and len(w) == 5906
    both, lib = close(P, fins, 20000, 3, extra=flips_of)
    assert given <= set(both) and len(both) >= 32


def test_a_freed_region_is_completed_in_every_way():
    fins = read(EGAN)[PATH]
    F = sorted(fins[0])
    a = every(PATH, keep=F[20:])
    assert a["result"] == "complete" and F in a["finishes"]
    for f in a["finishes"]:
        assert set(F[20:]) <= set(f) and build_string(PATH, f, 7, 0)
    new, stats = neighbours(PATH, fins, 40, 40)
    assert stats["complete"] == stats["regions"] == 40
    for f in new:
        w = build_string(PATH, sorted(f), 7, 0)
        assert w and len(w) == 5906


def test_stored_new_strings():
    rows = [json.loads(x) for x in gzip.open(ROOT / "data" / "cross_finish" / "strings_new.jsonl.gz", "rt")]
    assert len(rows) == 313
    egan = {canonical(x.split()[0]) for x in open(EGAN) if x.strip()}
    seen = set()
    for r in rows:
        w = r["string"]
        assert len(w) == r["length"] and is_superpermutation(w, 7)
        assert r["own_mirror"] == own_mirror(w)
        c = canonical(w)
        assert c not in egan and c not in seen
        seen.add(c)
    for r in rows[::25]:
        assert build_string(r["route"], r["loops"], 7, 0) == r["string"]
    assert sum(r["length"] == 5906 for r in rows) == 238 and sum(r["length"] == 5907 for r in rows) == 75


def test_enumeration_with_no_additions_or_one_remaining_loop():
    row = json.loads((ROOT / "data/cross_finish/every_finish_5905.jsonl").read_text().splitlines()[0])
    text, f = row["route"], row["finishes"][0]
    for keep, expected in (([], []), (f[:-1], []), (f, [f])):
        r = every(text, keep=keep, allowed=[])
        assert (r["result"], r["finishes"], r["nodes"]) == ("complete", expected, 0)
    r = every(text, keep=f[:-1], allowed=[f[-1]], most=1)
    assert (r["result"], r["finishes"]) == ("full", [f])
    r = every(text, keep=f[:-1], allowed=[f[-1]], cap=0)
    assert (r["result"], r["finishes"]) == ("cap", [])


def test_enumeration_rejects_barred_kept_loops_and_invalid_limits():
    from unittest import TestCase

    row = json.loads((ROOT / "data/cross_finish/every_finish_5905.jsonl").read_text().splitlines()[0])
    text, f = row["route"], row["finishes"][0]
    names = tables(7).tc_names
    z = int(names[f[0]][0]) - min(int(x[0]) for x in names)
    with TestCase().assertRaisesRegex(ValueError, "barred"):
        every(text, keep=f[:-1], barred=[z])
    with TestCase().assertRaisesRegex(ValueError, "most"):
        every(text, most=0)
