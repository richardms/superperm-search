"""Permutation tables: the n! permutations in lexicographic order, and fast ranking."""
from __future__ import annotations

from functools import lru_cache
from itertools import permutations

import numpy as np


@lru_cache(maxsize=None)
def all_perms(n: int) -> np.ndarray:
    """(n!, n) uint8 array of the permutations of 0..n-1, in lexicographic order.

    Row i is permutation number i. Symbol value v is printed as the character str(v + 1).
    """
    arr = np.array(list(permutations(range(n))), dtype=np.uint8)
    arr.setflags(write=False)
    return arr


@lru_cache(maxsize=None)
def perm_index_table(n: int) -> np.ndarray:
    """Lookup table from a base-n code to a permutation index.

    A window w of n symbols has code sum(w[j] * n**(n-1-j)). The table has n**n
    entries (823,543 for n = 7) holding the permutation index, or -1 for a window
    that is not a permutation.
    """
    table = np.full(n ** n, -1, dtype=np.int32)
    table[all_perms(n).astype(np.int64) @ _weights(n)] = np.arange(len(all_perms(n)), dtype=np.int32)
    table.setflags(write=False)
    return table


def _weights(n: int) -> np.ndarray:
    return n ** np.arange(n - 1, -1, -1, dtype=np.int64)


def window_codes(symbols: np.ndarray, n: int) -> np.ndarray:
    """Base-n codes of every length-n window of a symbol array (values 0..n-1)."""
    if len(symbols) < n:
        return np.empty(0, dtype=np.int64)
    windows = np.lib.stride_tricks.sliding_window_view(symbols.astype(np.int64), n)
    return windows @ _weights(n)


def rank(perm, n: int | None = None) -> int:
    """Index of one permutation, given as a string like "3127456" or a sequence of 0..n-1."""
    if isinstance(perm, str):
        perm = [int(c) - 1 for c in perm]
    perm = np.asarray(perm, dtype=np.int64)
    n = len(perm) if n is None else n
    if len(perm) != n or perm.min() < 0 or perm.max() >= n:
        raise ValueError(f"not a permutation of {n} symbols: {perm!r}")
    idx = int(perm_index_table(n)[int(perm @ _weights(n))])
    if idx < 0:
        raise ValueError(f"not a permutation of {n} symbols: {perm!r}")
    return idx


def perm_to_str(index: int, n: int) -> str:
    return "".join(str(int(v) + 1) for v in all_perms(n)[index])


def parse(string: str, n: int) -> np.ndarray:
    """Turn a string over "1".."n" into a uint8 array over 0..n-1. Whitespace is ignored."""
    raw = np.frombuffer("".join(string.split()).encode("ascii"), dtype=np.uint8)
    symbols = raw - ord("1")  # uint8 wraps, so anything below "1" becomes large
    if len(symbols) and symbols.max() >= n:
        bad = sorted({chr(c) for c in raw[symbols >= n]})
        raise ValueError(f"characters outside 1..{n}: {bad}")
    return symbols


def unparse(symbols: np.ndarray) -> str:
    return (np.asarray(symbols, dtype=np.uint8) + ord("1")).tobytes().decode("ascii")
