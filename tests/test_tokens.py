import random
from itertools import permutations
from pathlib import Path

import numpy as np
import pytest

from superperm import evaluate
from superperm.perms import parse, perm_index_table, window_codes
from superperm.tokens import (canonical, decode, distances, encode, from_text,
                              perm_window_mask, runs, to_text)

DATA = Path(__file__).resolve().parent.parent / "data"
EGAN = (DATA / "egan_7_5906.txt").read_text().strip()
N5 = ("123451234152341253412354123145231425314235142315423124531243512431524312543121345213425134215342"
      "135421324513241532413524132541321453214352143251432154321")


def test_small_example_by_hand():
    # 1 2 3 1 : new, new, then "1" with two other symbols since -> rank 2
    lab, tok = encode("1231", 3)
    assert lab == "123" and tok.tolist() == [2, 2, 2]
    # 1 2 1 : "1" again with one other symbol since -> rank 1
    assert encode("121", 3)[1].tolist() == [2, 1]
    # immediate repeat is rank 0
    assert encode("112", 3)[1].tolist() == [0, 2]


def test_round_trip_known_strings():
    for s, n in [(EGAN, 7), (N5, 5), ("123121321", 3)]:
        lab, tok = encode(s, n)
        assert decode(tok, lab, n) == s
        assert len(tok) == len(s) - 1
        assert tok.min() >= 1 and tok.max() == n - 1


def test_round_trip_random_strings():
    rng = random.Random(1)
    for _ in range(300):
        n = rng.randint(2, 7)
        s = "".join(str(rng.randint(1, n)) for _ in range(rng.randint(1, 60)))
        lab, tok = encode(s, n)
        assert decode(tok, lab, n) == s


def test_decode_then_encode_random_tokens():
    rng = random.Random(2)
    for _ in range(200):
        n = rng.randint(3, 7)
        tok = [n - 1] * (n - 1) + [rng.randint(1, n - 1) for _ in range(80)]
        s = decode(tok, None, n)
        lab, back = encode(s, n)
        assert lab == "1234567"[:n] and back.tolist() == tok
        assert all(a != b for a, b in zip(s, s[1:]))        # tokens >= 1: no immediate repeat


def test_relabelling_invariance():
    lab, tok = encode(EGAN)
    rng = random.Random(3)
    for _ in range(20):
        p = list("1234567")
        rng.shuffle(p)
        t = EGAN.translate(str.maketrans("1234567", "".join(p)))
        lab2, tok2 = encode(t)
        assert np.array_equal(tok, tok2)
        assert decode(tok2, lab2) == t
    assert canonical(EGAN).startswith("1234567")
    assert evaluate(canonical(EGAN)).valid


def test_rank_never_exceeds_distance_minus_one():
    _, tok = encode(EGAN)
    d = distances(EGAN)[1:]
    used = d > 0
    assert (tok[used] <= d[used] - 1).all()
    # equal after a plain rotation step, larger gaps only after wasted letters
    assert (tok[used] == d[used] - 1).mean() > 0.8
    assert d.max() > 7
    assert set(tok[perm_window_mask(tok)].tolist()) == {6}


def test_perm_window_mask_matches_symbols():
    rng = random.Random(4)
    for n in (4, 5, 7):
        for _ in range(30):
            tok = [n - 1] * (n - 1) + [rng.choice([n - 1] * 4 + list(range(1, n))) for _ in range(200)]
            s = decode(tok, None, n)
            is_perm = perm_index_table(n)[window_codes(parse(s, n), n)] >= 0   # window starting at i
            mask = perm_window_mask(tok, n)
            # window starting at i ends at letter i+n-1 = token i+n-2
            assert np.array_equal(mask[n - 2:], is_perm)


def test_edge_weights_as_tokens():
    # weight 1: 6.  weight 2: 5 6.  the two weight-3 edges: 4 5 6 and 5 5 6.
    for nxt, want in [("2345671", "6"), ("3456721", "56"), ("4567321", "456"), ("4567231", "556")]:
        s = "1234567"
        k = next(k for k in range(1, 8) if s[k:] == nxt[:7 - k])
        _, tok = encode(s + nxt[7 - k:])
        assert to_text(tok[6:]) == want


def test_every_edge_ends_in_top_token_n4():
    n = 4
    for a in permutations("1234"):
        for b in permutations("1234"):
            if a == b:
                continue
            a_, b_ = "".join(a), "".join(b)
            k = next(k for k in range(1, n + 1) if a_[k:] == b_[:n - k])
            tok = encode(a_ + b_[n - k:], n)[1][n - 1:]
            assert len(tok) == k and tok[-1] == n - 1


def test_runs_and_text():
    _, tok = encode(EGAN)
    r = runs(tok)
    assert sum(len(h) + c for h, c in r) == len(tok)
    assert np.array_equal(from_text(to_text(tok)), tok)
    assert r[0] == ("", 12)       # 1234567 then six rotations before the first costly token


def test_decode_rejects_bad_input():
    with pytest.raises(ValueError):
        decode([7], None, 7)
    with pytest.raises(ValueError):
        decode([1], "1234566", 7)
