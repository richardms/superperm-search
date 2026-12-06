"""Next-letter ("how far back") token encoding of a string.

A string over n symbols with no immediate repeat is written as

    first letter  +  one token in 1..n-1 for every later letter.

The token of a letter is its *recency rank*: the number of distinct other
symbols that have appeared since that symbol was last used. Rank n-1 is the
symbol unused for longest; rank 1 is the symbol before the previous one.
Rank 0 would be an immediate repeat and never occurs in a useful string.

A symbol that has not appeared yet is treated as older than every symbol that
has, so its token is n-1 as well, and with the canonical labelling (symbols
named 1, 2, 3, ... in order of first appearance) the tokens alone give the
string back. All n! relabellings of a string therefore share one token list.

Rank is never more than "distance back minus one", and equals it on plain
rotation steps (rank 6 = the letter 7 places back). After wasted letters the
distance can be 8 or more, while rank always stays in 1..n-1, which is why rank
is the token.

Facts that follow from the definition (checked in tests/test_tokens.py):

* the window ending at position i is a permutation exactly when the n-1 tokens
  t[i-n+2..i] satisfy t[i-n+1+k] >= k for k = 1..n-1; in particular the last
  token of a permutation window is always n-1;
* an edge of weight 1 is the token n-1; weight 2 is "n-2, n-1"; in general an
  edge of weight w is w tokens ending in n-1.
"""
from __future__ import annotations

from typing import Iterable, Sequence

import numpy as np

from .perms import parse, unparse


def encode(string: str, n: int = 7) -> tuple[str, np.ndarray]:
    """Return (labelling, tokens).

    labelling: the n symbols in order of first appearance (symbols that never
               appear are appended in increasing order), as a string.
    tokens:    uint8 array, one per letter after the first, values 0..n-1
               (0 only for an immediate repeat).
    """
    s = parse(string, n)
    if len(s) == 0:
        raise ValueError("empty string")
    seen: list[int] = []
    for v in s:
        if int(v) not in seen:
            seen.append(int(v))
            if len(seen) == n:
                break
    seen += [v for v in range(n) if v not in seen]
    # recency list, most recent first; unseen symbols sit at the back so that
    # the next new symbol is always the last entry
    rec = seen[::-1]
    rec.remove(int(s[0]))
    rec.insert(0, int(s[0]))
    tokens = np.empty(len(s) - 1, dtype=np.uint8)
    for i in range(1, len(s)):
        v = int(s[i])
        r = rec.index(v)
        tokens[i - 1] = r
        if r:
            del rec[r]
            rec.insert(0, v)
    return unparse(np.array(seen, dtype=np.uint8)), tokens


def decode(tokens: Iterable[int], labelling: str | None = None, n: int = 7) -> str:
    """Inverse of encode. With labelling=None the canonical one "123..n" is used."""
    if labelling is None:
        order = list(range(n))
    else:
        order = [int(v) for v in parse(labelling, n)]
        if sorted(order) != list(range(n)):
            raise ValueError(f"labelling is not a permutation of 1..{n}: {labelling!r}")
    rec = order[::-1]
    first = rec.pop()
    rec.insert(0, first)
    out = [first]
    for t in tokens:
        t = int(t)
        if not 0 <= t < n:
            raise ValueError(f"token {t} outside 0..{n - 1}")
        v = rec[t]
        if t:
            del rec[t]
            rec.insert(0, v)
        out.append(v)
    return unparse(np.array(out, dtype=np.uint8))


def canonical(string: str, n: int = 7) -> str:
    """The string relabelled so its symbols first appear in the order 1, 2, 3, ..."""
    return decode(encode(string, n)[1], None, n)


def distances(string: str, n: int = 7) -> np.ndarray:
    """Raw distance back to the previous use of each letter (0 = first use)."""
    s = parse(string, n)
    last = [-1] * n
    out = np.zeros(len(s), dtype=np.int32)
    for i, v in enumerate(s):
        v = int(v)
        if last[v] >= 0:
            out[i] = i - last[v]
        last[v] = i
    return out


def perm_window_mask(tokens: Sequence[int], n: int = 7) -> np.ndarray:
    """mask[j] is True when the window ending at tokens[j] is a permutation.

    Uses the tokens only (no symbols): window ending at token j is a permutation
    iff tokens[j-(n-1)+k] >= k for k = 1..n-1. Token j is letter j+1, so the
    first possible window ends at j = n-2.
    """
    t = np.asarray(tokens, dtype=np.int64)
    mask = np.zeros(len(t), dtype=bool)
    if len(t) < n - 1:
        return mask
    w = np.lib.stride_tricks.sliding_window_view(t, n - 1)
    mask[n - 2:] = (w >= np.arange(1, n)).all(axis=1)
    return mask


def to_text(tokens: Sequence[int]) -> str:
    return "".join(str(int(t)) for t in tokens)


def from_text(text: str) -> np.ndarray:
    return np.array([int(c) for c in "".join(text.split())], dtype=np.uint8)


def runs(tokens: Sequence[int], n: int = 7) -> list[tuple[str, int]]:
    """Split the tokens into "words": a maximal block of non-(n-1) tokens (as
    text, possibly empty at the very start) followed by its run of (n-1) tokens.

    Egan's string becomes mostly ("5", 7) words: one costly token, then seven
    free ones.
    """
    out: list[tuple[str, int]] = []
    head, count, in_run = "", 0, False
    top = n - 1
    for t in tokens:
        t = int(t)
        if t == top:
            count += 1
            in_run = True
        else:
            if in_run:
                out.append((head, count))
                head, count, in_run = "", 0, False
            head += str(t)
    out.append((head, count))
    return out
