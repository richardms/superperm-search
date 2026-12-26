"""Solver-free controls for the two-symbol reinsertion domain (#182)."""
import hashlib
import itertools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments/gap_move_codex"))
from two_gap_domain import choices, normalise_gap, normalise_word


def windows(s, alphabet):
    n = len(alphabet)
    symbols = set(alphabet)
    return {s[i:i + n] for i in range(len(s) - n + 1)
            if set(s[i:i + n]) == symbols}


def canonical_sha(s):
    def renumber(t):
        return t.translate(str.maketrans("".join(dict.fromkeys(t)), "1234567"))
    return hashlib.sha256(min(renumber(s), renumber(s[::-1])).encode()).hexdigest()[:16]


def test_every_small_binary_gap_normalizes():
    domain = choices("1", "2")
    for length in range(9):
        for chars in itertools.product("12", repeat=length):
            g = "".join(chars)
            t = normalise_gap(g, "1", "2")
            assert t in domain
            if g in domain:
                assert t == g
            else:
                assert len(t) < len(g)
            # Every distinct prefix/suffix of length at most two survives.
            for k in range(1, min(2, len(g)) + 1):
                if len(set(g[:k])) == k:
                    assert t.startswith(g[:k])
                if len(set(g[-k:])) == k:
                    assert t.endswith(g[-k:])


def test_normalization_preserves_actual_windows_exhaustively():
    # Includes non-superpermutations, leading/trailing gaps and interior gaps.
    for length in range(9):
        for chars in itertools.product("123", repeat=length):
            s = "".join(chars)
            t = normalise_word(s, "1", "2")
            assert len(t) <= len(s)
            assert t.count("3") == s.count("3")
            assert windows(s, "123") <= windows(t, "123")


def check_essential_triple(s, i, a, b):
    alphabet = "1234567"
    all_perms = set(map("".join, itertools.permutations(alphabet)))
    assert windows(s, alphabet) == all_perms
    assert s[i:i + 3] == a + b + a
    assert s[i - 1] not in (a, b) and s[i + 3] not in (a, b)
    for replacement, missing_count in zip(choices(a, b)[:5], (4, 2, 4, 2, 2)):
        changed = s[:i] + replacement + s[i + 3:]
        assert len(all_perms - windows(changed, alphabet)) == missing_count
    assert windows(s[:i] + b + a + b + s[i + 3:], alphabet) != all_perms
    assert windows(normalise_word(s, a, b), alphabet) == all_perms


def test_published_palindromic_5913_requires_triple_at_fixed_gap():
    s = (ROOT / "data/known/5913-palindromic.txt").read_text().strip()
    assert len(s) == 5913
    check_essential_triple(s, 2955, "1", "2")


def test_corpus_5907_requires_triple_at_fixed_gap():
    with (ROOT / "data/corpus/gathered/strings_5907.txt").open() as f:
        s = next(itertools.islice(f, 7, 8)).strip()
    assert len(s) == 5907
    assert canonical_sha(s) == "df330379456ad84e"
    check_essential_triple(s, 3960, "5", "1")
