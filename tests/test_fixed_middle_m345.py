"""Controls for the fixed-middle experiment (#261)."""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
from superperm.routes import lay, parse  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "fixed_middle"))
import m345  # noqa: E402


def cycle(p):
    return min(p[i:] + p[:i] for i in range(7))


def row_set(text):
    """Independent literal symbol operations, no kernel or permutation-ID tables."""
    p = "1234567"
    seen = []
    for d, j in parse(text):
        for a in range(d):
            seen.append(cycle(p))
            p = p[-1:] + p[:-1]  # last permutation of this 1-cycle
            if a != d - 1:
                p = p[2:] + p[1] + p[0]
        if j:
            p = p[len(j):] + "".join(p[int(i) - 1] for i in j)
    return set(seen) if len(set(seen)) == len(seen) else None


def supports():
    """All whole 2-cycles' supports, directly from their six 1-cycles."""
    out = set()
    for p in map("".join, itertools.permutations("1234567")):
        members = []
        for _ in range(6):
            members.append(cycle(p))
            p = p[2:] + p[1] + p[0]
            p = p[-1:] + p[:-1]
        assert len(set(members)) == 6
        out.add(frozenset(members))
    assert len(out) == 840
    return out


def test_candidates_and_necessary_filter():
    circles = supports()
    universe = set().union(*circles)
    assert len(universe) == 720
    for m, expected in ((335, (0, 0, 0)), (340, (10, 3, 1)), (345, (150, 7, 1))):
        texts = list(m345.candidates(m))
        assert len(texts) == len(set(texts)) == expected[0]
        laid, passing = 0, 0
        for text in texts:
            direct = row_set(text)
            k = lay(text, 7, 0)
            assert (direct is None) == (k is None)
            if direct is None:
                continue
            laid += 1
            assert len(direct) == m
            allowed = [c for c in circles if len(c & direct) <= 1]
            good = universe - direct <= set().union(*allowed)
            assert good == m345.first_test(k)
            passing += good
        assert (laid, passing) == expected[1:]


def test_exhaustive_finisher_on_survivors():
    a, b = m345.run(340), m345.run(345)
    assert a["counts"] == {"listed": 10, "crossing": 7, "first_test_dead": 2,
                           "first_test_pass": 1, "dead": 1}
    assert b["counts"] == {"listed": 150, "crossing": 143, "first_test_dead": 6,
                           "first_test_pass": 1, "dead": 1}
    for r in (a, b):
        assert len(r["verdicts"]) == 1
        v = r["verdicts"][0]
        assert v["status"] == "dead" and v["nodes"] < m345.CAP
