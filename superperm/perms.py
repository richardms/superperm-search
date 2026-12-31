"""Permutation tables: the n! permutations in lexicographic order, and fast ranking.

Symbols are written "1".."9", and the tenth, for n = 10 only, as "0". n runs from 1 to 10.
"""
from __future__ import annotations

import math
from functools import lru_cache
from itertools import permutations

import numpy as np

MAX_N = 10
TABLE_MAX_N = 7          # up to here windows are ranked by one lookup in a table of n**n entries


@lru_cache(maxsize=None)
def all_perms(n: int) -> np.ndarray:
    """(n!, n) uint8 array of the permutations of 0..n-1, in lexicographic order.

    Row i is permutation number i. Symbol value v is printed as the character "1234567890"[v].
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


def window_ranks(symbols: np.ndarray, n: int, chunk: int = 1 << 18) -> np.ndarray:
    """Permutation index of every length-n window of a symbol array, or -1 where the window is no permutation.

    Small n use perm_index_table. Larger n count inversions instead, a chunk at a time, so n = 10 needs no big table.
    """
    if len(symbols) < n:
        return np.empty(0, dtype=np.int32)
    if n <= TABLE_MAX_N:
        return perm_index_table(n)[window_codes(symbols, n)]
    windows = np.lib.stride_tricks.sliding_window_view(np.asarray(symbols, dtype=np.uint8), n)
    out = np.empty(len(windows), dtype=np.int32)
    for lo in range(0, len(windows), chunk):
        w = windows[lo:lo + chunk]
        idx = np.zeros(len(w), dtype=np.int32)
        for i in range(n - 1):
            smaller = (w[:, i + 1:] < w[:, i:i + 1]).sum(axis=1, dtype=np.int32)
            idx += smaller * math.factorial(n - 1 - i)
        full = np.bitwise_or.reduce(np.left_shift(1, w, dtype=np.int32), axis=1) == (1 << n) - 1
        out[lo:lo + chunk] = np.where(full, idx, -1)
    return out


def rank(perm, n: int | None = None) -> int:
    """Index of one permutation, given as a string like "3127456" or a sequence of 0..n-1."""
    if isinstance(perm, str):
        perm = [(int(c) - 1) % 10 for c in perm]
    perm = np.asarray(perm, dtype=np.int64)
    n = len(perm) if n is None else n
    if len(perm) != n or perm.min() < 0 or perm.max() >= n:
        raise ValueError(f"not a permutation of {n} symbols: {perm!r}")
    idx = int(window_ranks(perm.astype(np.uint8), n)[0])
    if idx < 0:
        raise ValueError(f"not a permutation of {n} symbols: {perm!r}")
    return idx


def perm_to_str(index: int, n: int) -> str:
    left, out = list("1234567890"[:n]), []
    for k in range(n - 1, -1, -1):
        i, index = divmod(int(index), math.factorial(k))
        out.append(left.pop(i))
    return "".join(out)


def parse(string: str, n: int) -> np.ndarray:
    """Turn a string over "1".."n" (the tenth symbol is "0") into a uint8 array over 0..n-1. Whitespace is ignored."""
    if not 1 <= n <= MAX_N:
        raise ValueError(f"n must be 1 to {MAX_N}, not {n}")
    raw = np.frombuffer("".join(string.split()).encode("ascii"), dtype=np.uint8)
    symbols = raw - ord("1")  # uint8 wraps, so anything below "1" becomes large
    if n == 10:
        symbols = np.where(raw == ord("0"), np.uint8(9), symbols)
    if len(symbols) and symbols.max() >= n:
        bad = sorted({chr(c) for c in raw[symbols >= n]})
        raise ValueError(f"characters outside {"0..9" if n == 10 else f"1..{n}"}: {bad}")
    return symbols


def unparse(symbols: np.ndarray) -> str:
    symbols = np.asarray(symbols, dtype=np.uint8)
    return np.where(symbols == 9, ord("0"), symbols + ord("1")).astype(np.uint8).tobytes().decode("ascii")
