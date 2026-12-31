"""The foundations at n other than 7: ranking without the big table, the tenth symbol, and strings of 8 to 10 symbols."""
import math
import random
from itertools import permutations

import numpy as np
import pytest

from superperm import evaluate, hamiltonian_route, perm_to_str, rank, string_to_route
from superperm import perms
from superperm.constructions import recursive_superperm
from superperm.evaluator import main, symbols_in

DIGITS = "1234567890"


def recursive(n: int) -> str:
    """The classic construction with the tenth symbol written 0."""
    return recursive_superperm(n) if n < 10 else recursive_ten()


def recursive_ten() -> str:
    prev, out, seen = recursive_superperm(9), [], set()
    tail = ""
    for i in range(len(prev) - 8):
        w = prev[i:i + 9]
        if len(set(w)) == 9 and w not in seen:
            seen.add(w)
            piece = w + "0" + w
            k = next(k for k in range(min(len(tail), 19), -1, -1) if tail.endswith(piece[:k]))
            out.append(piece[k:])
            tail = (tail + piece[k:])[-19:]
    return "".join(out)


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6, 7])
def test_counting_agrees_with_the_table(n, monkeypatch):
    symbols = np.random.default_rng(n).integers(0, n, 5000).astype(np.uint8)
    symbols = np.concatenate([symbols, perms.parse(recursive_superperm(n), n)])
    table = perms.window_ranks(symbols, n)
    monkeypatch.setattr(perms, "TABLE_MAX_N", 0)
    assert np.array_equal(perms.window_ranks(symbols, n, chunk=777), table)
    assert (table >= 0).sum() >= math.factorial(n)


@pytest.mark.parametrize("n", [3, 8, 9, 10])
def test_rank_and_perm_to_str(n):
    rng = random.Random(n)
    first = ["".join(p) for _, p in zip(range(50), permutations(sorted(DIGITS[:n], key=DIGITS.index)))]
    assert [perm_to_str(i, n) for i in range(len(first))] == first
    for i in [0, math.factorial(n) - 1] + [rng.randrange(math.factorial(n)) for _ in range(50)]:
        p = perm_to_str(i, n)
        assert sorted(p) == sorted(DIGITS[:n]) and rank(p) == i
    with pytest.raises(ValueError):
        rank("1" * n)


@pytest.mark.parametrize("n", [8, 9, 10])
def test_recursive_strings_and_damage(n):
    s = recursive(n)
    ev = evaluate(s, n)
    assert ev.valid and ev.length == sum(math.factorial(k) for k in range(1, n + 1))
    assert ev.found == math.factorial(n)
    cut = evaluate(s[:-1], n)          # the last window is the only place of its permutation
    assert not cut.valid and [perm_to_str(i, n) for i in cut.missing] == [s[-n:]]
    assert "first missing: " + s[-n:] in cut.summary()


def test_routes_at_eight():
    s = recursive_superperm(8)
    route = hamiltonian_route(s, 8)
    assert len(route) == math.factorial(8) == len(np.unique(route))
    assert perm_to_str(string_to_route(s, 8)[0], 8) == s[:8]


def test_the_tenth_symbol():
    assert perms.unparse(perms.parse("1234567890", 10)) == "1234567890"
    with pytest.raises(ValueError):
        perms.parse("1230", 9)
    with pytest.raises(ValueError):
        perms.parse("12", 11)
    assert symbols_in("123121321") == 3 and symbols_in("1234567890") == 10


def test_command_line_reads_n(tmp_path, capsys):
    f = tmp_path / "strings.txt"
    f.write_text("123121321\n" + recursive_superperm(5) + "\n")
    assert main([str(f)]) == 0
    out = capsys.readouterr().out
    assert "n=3  length=9" in out and "n=5  length=153" in out
    assert main([str(f), "-n", "5"]) == 1
