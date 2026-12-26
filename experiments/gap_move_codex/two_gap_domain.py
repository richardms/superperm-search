"""An exact gap alphabet for minimum-length reinsertion of two symbols.

For n >= 3 and a fixed order of the other n-2 symbols, replacing each
movable gap by a word from this alphabet need never destroy a permutation.
This is a normalization/verification helper, not a SAT solver.
"""
from __future__ import annotations


def choices(a: str, b: str) -> tuple[str, ...]:
    if len(a) != 1 or len(b) != 1 or a == b:
        raise ValueError("two distinct single-character symbols required")
    return "", a, b, a + b, b + a, a + b + a, b + a + b


def normalise_gap(gap: str, a: str, b: str) -> str:
    """Return a no-longer word retaining every useful prefix and suffix."""
    domain = choices(a, b)
    if any(c not in (a, b) for c in gap):
        raise ValueError("gap contains a third symbol")
    if gap in domain:
        return gap
    # A non-domain gap cannot be internal to a permutation. Its only
    # useful boundaries are its longest distinct prefix and suffix.
    prefix = gap[:2] if len(set(gap[:2])) == 2 else gap[:1]
    suffix = gap[-2:] if len(set(gap[-2:])) == 2 else gap[-1:]
    result = min((w for w in domain if w.startswith(prefix) and w.endswith(suffix)),
                 key=lambda w: (len(w), w))
    assert len(result) < len(gap)
    return result


def normalise_word(word: str, a: str, b: str) -> str:
    """Normalize all gaps, preserving the projection to other symbols."""
    choices(a, b)  # validate the symbols even for an empty word
    out, gap = [], []
    for c in word:
        if c in (a, b):
            gap.append(c)
        else:
            out.extend((normalise_gap("".join(gap), a, b), c))
            gap.clear()
    out.append(normalise_gap("".join(gap), a, b))
    return "".join(out)
