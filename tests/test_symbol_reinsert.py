"""Issue 182 (docs/symbol_reinsert.md): a symbol taken out of a superpermutation and put back in the fewest places
(exact, SAT), two symbols put back inside windows, and what is left when a symbol is taken out."""
from __future__ import annotations

import itertools
import math
import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "symbol_reinsert"))

import control  # noqa: E402
import pairs  # noqa: E402
import reinsert  # noqa: E402
import skeleton  # noqa: E402
import uphill  # noqa: E402
from superperm.constructions import recursive_superperm  # noqa: E402

RECORD = "".join((ROOT / "data" / "n7_5905_rebuilt_from_teodorescu_kernel.txt").read_text().split())


def test_every_symbol_of_the_standard_strings_sits_in_its_fewest_places():
    for n in (4, 5, 6):
        s = recursive_superperm(n)
        for z in sorted(set(s)):
            r = reinsert.fewest(s, z, 60)
            assert r["result"] == "optimal" and r["own"] == s.count(z)


def test_a_spare_copy_is_found_and_dropped():
    s = recursive_superperm(5)
    r = reinsert.fewest(s + "5", "5", 60)
    assert r["result"] == "shorter" and r["new_length"] == len(s)
    assert reinsert.count_permutations(r["string"], 5) == 120


def test_others_lists_every_other_placement():
    s = recursive_superperm(4)
    for z in "1234":
        out, status, _ = reinsert.others(s, z, 10, 60)
        assert (out, status) == ([], "complete")
    out, status, _ = reinsert.others(s + "4", "4", 100, 60)
    assert status == "complete" and len(out) == len(set(out)) == 8 and s in out
    assert {len(t) for t in out} == {33, 34} and all(reinsert.count_permutations(t, 4) == 24 for t in out)


@pytest.mark.parametrize("s,z", [("1123121321", "1"), ("1231221321", "2"),
                                  ("1321331231", "3"), ("111111123121321", "1")])
def test_adjacent_copies_use_the_actual_length_bound(s, z):
    # Exhaust the normalized gap assignments independently at n=3, including
    # a bound larger than the entire Boolean domain.
    W, own = reinsert.without(s, z)
    want = {"".join(p) for p in itertools.permutations("123")}
    assert want <= {s[i:i + 3] for i in range(len(s) - 2)}
    valid = []
    for mask in itertools.product((False, True), repeat=len(W) + 1):
        gaps = {i for i, b in enumerate(mask) if b}
        t = reinsert.build(W, gaps, z)
        if want <= {t[i:i + 3] for i in range(len(t) - 2)}:
            valid.append((t, gaps))
    result = reinsert.fewest(s, z, 30)
    assert result["own"] == s.count(z)
    assert result["result"] == "shorter"
    assert result["new_length"] < len(s)
    assert result["string"] in {t for t, _ in valid}
    found, status, info = reinsert.others(s, z, 1000, 30)
    assert status == "complete" and info["own"] == s.count(z)
    assert set(found) == {t for t, _ in valid if len(t) <= len(s) and t != s}
    found, status, _ = uphill.moves(s, z, 1000, 30)
    assert status == "complete"
    assert {t for t, _, _ in found} == {t for t, g in valid if own - g and len(t) == len(s) + 1}


def test_collapsing_adjacent_copies_must_not_hide_an_invalid_input():
    s = "1223121321"  # loses 123; collapsing the adjacent 2s restores it
    assert reinsert.count_permutations(s, 3) == 5
    for solve in (reinsert.fewest, reinsert.others, uphill.moves):
        with pytest.raises(AssertionError, match="own placement rejected"):
            solve(s, "2")


def test_the_input_must_be_a_superpermutation():
    s = recursive_superperm(4)
    with pytest.raises(AssertionError, match="own placement rejected"):
        reinsert.fewest(s[:-1], "1", 10)


def test_two_symbols_in_windows():
    s = recursive_superperm(5)
    W, words = pairs.split(s, "4", "5")
    assert pairs.build(W, words) == s and max(len(w) for w in words) <= 2
    res = pairs.sweep(s, "4", "5", width=20, step=10, seconds=20)
    assert res[0]["lo"] == 0 and res[-1]["hi"] == len(W)
    assert all(r["status"] == "complete" and not r["strings"] for r in res)
    again = pairs.sweep(s, "4", "5", width=20, step=10, seconds=20, los=[res[3]["lo"], res[1]["lo"]])
    assert [(r["lo"], r["hi"], r["own_inside"], r["status"]) for r in again] == [
        (r["lo"], r["hi"], r["own_inside"], r["status"]) for r in (res[3], res[1])]


def test_two_symbols_use_seven_gap_words():
    s = recursive_superperm(4)
    W, words = pairs.split(s, "1", "2")
    assert "121" in words                      # a gap word of three letters (Codex, #184)
    (r,) = pairs.sweep(s, "1", "2", width=len(W), step=len(W), seconds=20)
    assert r["status"] == "complete" and r["lengths"] == [33] and r["strings"][0] != s
    with pytest.raises(AssertionError, match="none of the seven"):
        pairs.model(s.replace("121", "1211", 1), "1", "2")


def test_the_record_with_one_symbol_taken_out():
    rows = {z: skeleton.skeleton(RECORD, z) for z in "1234567"}
    for z, d in rows.items():
        assert d["arrangements"] == 720 and d["fewest"] == 6
        assert 5 + d["windows"] + d["waste"] + d["copies"] == len(RECORD) == 5905
    tight = [z for z, d in rows.items() if d["most"] == 6]
    assert tight == ["5"]
    assert (rows["5"]["windows"], rows["5"]["waste"], rows["5"]["copies"], rows["5"]["W"]) == (4320, 714, 866, 5039)


def test_uphill_moves_of_the_standard_strings():
    moves = {4: {"3": 2, "4": 6}, 5: {"4": 6, "5": 22}}
    for n in (4, 5):
        s = recursive_superperm(n)
        for z in sorted(set(s)):
            found, status, _ = uphill.moves(s, z, 1000, 60)
            assert status == "complete" and len(found) == moves[n].get(z, 0)
            W, own = reinsert.without(s, z)
            for t, removed, added in found:
                assert len(t) == len(s) + 1 and reinsert.count_permutations(t, n) == math.factorial(n)
                Wt, gaps = reinsert.without(t, z)
                assert Wt == W and removed and set(removed) <= own and len(added) == len(removed) + 1
                assert gaps == (own - set(removed)) | set(added)
                # the second step: every other symbol already sits in its fewest places
                assert all(r["result"] == "optimal" for r in uphill.second(t, z, 60).values())
            assert len({t for t, _, _ in found}) == len(found)


def test_uphill_moves_of_the_six_symbol_string_of_873():
    s = recursive_superperm(6)
    found, status, _ = uphill.moves(s, "5", 1000, 60)
    assert len(s) == 873 and status == "complete" and len(found) == 22
    found, status, _ = uphill.moves(s, "5", 5, 60)
    assert status == "count" and len(found) == 5


def test_the_walk_from_the_standard_string_of_153():
    pytest.importorskip("ortools")
    import walk
    rounds = list(walk.walk(recursive_superperm(5), 155, 2))
    assert [len(new) for _, new in rounds] == [14, 141]
    lengths = [len(t) for _, new in rounds for t, _, _ in new]
    assert min(lengths) == 154 and max(lengths) == 155          # no other string of 153 within two rounds
    assert all(reinsert.count_permutations(t, 5) == 120 for _, new in rounds for t, _, _ in new)


def test_the_control_ends_in_a_local_optimum():
    rng = random.Random(1)
    for n in (4, 5):
        s = control.greedy(n, rng)
        assert reinsert.count_permutations(s, n) == math.factorial(n)
        d = control.one(n, 1, 0, s, 60)
        assert d["proved"] and d["start"] == len(s) and d["end"] == len(d["end_string"])
        assert d["start"] - d["end"] == d["moves"] >= 0
        assert reinsert.count_permutations(d["end_string"], n) == math.factorial(n)
        assert all(reinsert.fewest(d["end_string"], z, 60)["result"] == "optimal" for z in sorted(set(s)))
