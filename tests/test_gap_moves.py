"""Tests for the tools of issue 287 (docs/gap_moves.md): every placement of a symbol with fewer copies
(experiments/symbol_reinsert/reinsert.py fewer), a window of rows in the middle of a main path laid anew
(experiments/between_ends/mid_relay.py) and the 55 starts (experiments/gap_moves/starts.py)."""
from __future__ import annotations

import collections
import importlib.util
import itertools
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "experiments" / "symbol_reinsert")):
    if p not in sys.path:
        sys.path.insert(0, p)
import reinsert  # noqa: E402
from superperm.constructions import recursive_superperm  # noqa: E402

BETWEEN = str(ROOT / "experiments" / "between_ends")
if BETWEEN not in sys.path:   # last: experiments/between_ends has its own walk.py (tests/test_symbol_reinsert.py)
    sys.path.append(BETWEEN)
import extend  # noqa: E402
import mid_relay  # noqa: E402
from chains import join_codes  # noqa: E402
from superperm.routes import lay  # noqa: E402

for d in ("region_walk", "region_control"):
    if str(ROOT / "experiments" / d) not in sys.path:
        sys.path.append(str(ROOT / "experiments" / d))
import family_relink as FR  # noqa: E402

_spec = importlib.util.spec_from_file_location("gap_moves_starts", ROOT / "experiments" / "gap_moves" / "starts.py")
starts = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(starts)

PERMS3 = {"".join(p) for p in itertools.permutations("123")}


def _all_placements(s, z):
    """Every normalized placement of z (at most one z in each gap of s without z) that gives every permutation
    of 123, by trying all of them."""
    W, _ = reinsert.without(s, z)
    out = set()
    for mask in itertools.product((False, True), repeat=len(W) + 1):
        t = reinsert.build(W, {i for i, b in enumerate(mask) if b}, z)
        if PERMS3 <= {t[i:i + 3] for i in range(len(t) - 2)}:
            out.add(t)
    return out


@pytest.mark.parametrize("s,z", [("1123121321", "1"), ("1231221321", "2"), ("1321331231", "3"),
                                  ("111111123121321", "1"), ("123121321", "1"), ("123121321", "2")])
def test_fewer_lists_every_placement_with_fewer_copies(s, z):
    valid = _all_placements(s, z)
    found, status, info = reinsert.fewer(s, z, 1000, 30)
    assert status == "complete" and info["own"] == s.count(z)
    assert len(found) == len(set(found))
    assert set(found) == {t for t in valid if len(t) < len(s)}
    assert info["two_fewer"] == ("yes" if any(len(t) <= len(s) - 2 for t in valid) else "no")


def test_fewer_stops_at_count():
    found, status, info = reinsert.fewer("111111123121321", "1", 1, 30)
    assert status == "count" and len(found) == 1 and found[0] in _all_placements("123121321", "1")


def test_fewer_and_others_agree_on_a_spare_copy():
    s = recursive_superperm(4)
    found, status, info = reinsert.fewer(s + "4", "4", 100, 60)
    assert status == "complete" and info["two_fewer"] == "no"
    assert s in found and {len(t) for t in found} == {len(s)}
    assert all(reinsert.count_permutations(t, 4) == 24 for t in found)
    other, status, _ = reinsert.others(s + "4", "4", 100, 60)
    assert status == "complete" and set(found) == {t for t in other if len(t) == len(s)}


def test_the_standard_strings_have_no_placement_with_fewer_copies():
    for n in (4, 5):
        s = recursive_superperm(n)
        for z in sorted(set(s)):
            found, status, info = reinsert.fewer(s, z, 5, 60)
            assert (found, status, info["two_fewer"]) == ([], "complete", "no")


def test_the_starts():
    rows = starts.numbered()
    assert len(rows) == 55 and len({r["string"] for r in rows}) == 55
    assert sorted(collections.Counter(r["M"] for r in rows).items()) == [(280, 1), (285, 3), (290, 14), (295, 37)]
    assert collections.Counter(r["source"] for r in rows) == {"gap_walk": 51, "gap_up": 4}
    for r in rows:
        assert len(r["string"]) == 5907 and reinsert.count_permutations(r["string"], 7) == 5040
        k = lay(r["route"], 7)
        assert k is not None and len(k.cycles) == r["M"]


def test_the_starts_are_numbered_in_the_walks_order(tmp_path):
    f = tmp_path / "starts.txt"
    f.write_text("".join(r["string"] + "\n" for r in starts.starts()))
    assert FR.family(f) == [r["string"] for r in starts.numbered()]


def test_a_window_laid_again_as_it_was_gives_the_main_path_back():
    route = starts.numbered()[0]["route"]
    found = mid_relay.relays(route, 1, 1, 0, join_codes("all3"))
    assert extend.ident(route) in found
    base = lay(route, 7).score
    assert all(lay(r, 7).score == base for r in found.values())
    d = mid_relay.decide(route, 10_000, 60)
    assert d["settle"] == "works" or d.get("sat") == "works"


def test_the_middle_relay_of_start_0():
    # data/gap_moves/mid_relay_runs.jsonl: start 0 (M 280) lays 9 main paths one letter shorter, all dead
    route = starts.numbered()[0]["route"]
    found = mid_relay.relays(route, 6, 8, 5, join_codes("all3"))
    base = lay(route, 7).score
    assert len(found) == 9 and all(lay(r, 7).score == base + 5 for r in found.values())
    assert len({extend.ident(r) for r in found.values()}) == 9
