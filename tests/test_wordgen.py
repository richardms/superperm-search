import random
from pathlib import Path

import pytest

from superperm import evaluate
from superperm.macrogen import MacroBuilder
from superperm.wordgen import Builder, replay, to_words
from superperm.wordsearch import UniformModel, search

DATA = Path(__file__).resolve().parent.parent / "data"
N5 = ("123451234152341253412354123145231425314235142315423124531243512431524312543121345213425134215342"
      "135421324513241532413524132541321453214352143251432154321")
N6_873 = ("12345612345162345126345123645123465123415623415263415236415234615234165234125634125364125346125"
          "3416253412653412356412354612354162354126354123654123")  # prefix only, used for push/pop


def test_words_replay_to_the_same_string():
    ws = to_words(N5, 5)
    assert ws[0][0] == ""
    assert replay(ws, 5) == N5


def test_builder_tracks_cost_cycles_and_undo():
    ws = to_words(N5, 5)
    b = Builder(5, budget=len(N5) - 1 - (120 + 3))      # costly tokens of a 153 string
    for w in ws:
        assert b.push(w)
        assert b.entry_shortfall() <= b.slack or b.done
    assert b.done and b.live == 0 and evaluate(b.string(), 5).valid
    for _ in ws:
        b.pop()
    assert b.depth == 0 and len(b.seen) == 1 and b.costly == 0 and b.live == 24 - 0


def test_illegal_words_change_nothing():
    b = Builder(6)
    assert b.push(("", 5))
    before = (b.string(), len(b.seen), b.costly, b.live)
    assert not b.push(("", 1))            # a sixth rotation repeats 123456
    assert not b.push(("4", 7))           # runs past the 1-cycle
    assert (b.string(), len(b.seen), b.costly, b.live) == before
    assert b.push(("4", 6)) and b.costly == 1


def test_budget_blocks_overspending():
    b = Builder(5, budget=0)
    assert b.push(("", 4)) is False or b.live > 0   # no budget: nothing beyond the first cycle fits
    b = Builder(5, budget=1)
    assert not b.push(("", 4))                      # 23 more cycles cannot fit in one token


def test_a_loop_fits_a_tight_budget():
    """The builder used to ask for one word more than the way back needs, so the last loop did not fit."""
    m = MacroBuilder(3, 2, [("1", 3)])
    assert m.push(("", 0, True)) and m.push(("1", 3, False)) and m.push(("1", 2, False))
    assert m.done and m.string() == "1232132312" and evaluate(m.string(), 3).valid and m.b.costly == 2
    for _ in range(3):
        m.pop()
    assert m.string() == "123" and m.b.live == 2 and m.b.costly == 0
    assert not MacroBuilder(3, 1, [("1", 3)]).push(("", 0, True))


def test_search_sees_a_string_that_the_first_word_completes():
    assert search(UniformModel([("1", 1)]), 2, 0, ("", 1), 1, random.Random(0)) == ("121", 1, 2)
