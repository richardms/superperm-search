"""Word-level generation of superpermutations in the token encoding.

A string is built as a sequence of *words*. A word is (head, run): a block of
costly tokens (each below n-1) followed by `run` copies of the free token n-1.
The first n-1 tokens of every canonical string are forced (they spell 12..n),
so the first word is ("", run) and counts only the free tokens after them.

`Builder` keeps the string, the recency list and the set of permutations seen,
and can push and pop words, so a depth-first search can walk the word tree.
A word is legal when every free token in its run lands on a permutation that
has not been seen (so strings that repeat a permutation are not generated),
except that free tokens directly after a head may land on a non-permutation
window; the last token of the word must land on a new permutation.

A word is a whole run, so the word after it starts with a costly token. The
budget check in `push` counts on that. `push` also takes a word with an empty
head later on, which only makes the current run longer; with a budget, push the
long word at once instead.
"""
from __future__ import annotations

import math
from typing import Sequence

from .tokens import encode, runs

Word = tuple[str, int]


def to_words(string: str, n: int) -> list[Word]:
    """Words of a string, with the forced first n-1 tokens removed from word 0."""
    tok = encode(string, n)[1]
    ws = runs(tok, n)
    head, r = ws[0]
    if head != "" or r < n - 1:
        raise ValueError("string does not start with a permutation")
    return [("", r - (n - 1))] + ws[1:]


class Builder:
    def __init__(self, n: int, budget: int | None = None):
        self.n = n
        self.top = n - 1
        self.total = math.factorial(n)
        self.letters = list(range(n))
        self.rec = list(range(n - 1, -1, -1))        # most recent first
        self.seen: set[int] = set()
        # permutations still unseen in each 1-cycle (the n rotations of one permutation),
        # keyed by the rotation that starts with symbol 0; missing key = untouched
        self.cyc: dict[int, int] = {}
        self.live = self.total // n          # 1-cycles that still hold an unseen permutation
        self._add(self._code())
        self.costly = 0
        self.budget = budget                          # max costly tokens, or None
        self._undo: list[tuple[int, list[int], list[int], int]] = []

    def _code(self) -> int:
        """Code of the last n letters if they are a permutation, else -1."""
        n = self.n
        w = self.letters[-n:]
        if len(set(w)) != n:
            return -1
        c = 0
        for v in w:
            c = c * n + v
        return c

    def _cycle(self) -> int:
        n = self.n
        w = self.letters[-n:]
        j = w.index(0)
        c = 0
        for v in w[j:] + w[:j]:
            c = c * n + v
        return c

    def _add(self, code: int) -> None:
        self.seen.add(code)
        k = self._cycle()
        left = self.cyc.get(k, self.n) - 1
        self.cyc[k] = left
        if left == 0:
            self.live -= 1

    def _remove(self, code: int, k: int) -> None:
        self.seen.discard(code)
        if self.cyc[k] == 0:
            self.live += 1
        self.cyc[k] += 1

    def _step(self, t: int) -> None:
        v = self.rec[t]
        del self.rec[t]
        self.rec.insert(0, v)
        self.letters.append(v)

    def push(self, word: Word) -> bool:
        """Append a word. Returns False (and changes nothing) if it is illegal."""
        head, r = word
        if r < 1 and (head or self._undo):
            return False
        rec0 = self.rec[:]
        len0 = len(self.letters)
        added: list[int] = []
        ok = True
        wasted = 0
        for ch in head:
            t = int(ch)
            if not 0 < t < self.top:
                ok = False
                break
            self._step(t)
        if ok:
            if self.budget is not None and self.costly + len(head) > self.budget:
                ok = False
        if ok:
            started = not head
            for i in range(r):
                self._step(self.top)
                c = self._code()
                if c < 0:
                    if started or i == r - 1:
                        ok = False
                        break
                    wasted += 1
                    continue
                started = True
                if c in self.seen:
                    ok = False
                    break
                self._add(c)
                added.append((c, self._cycle()))
        if ok and r and not added:
            ok = False
        if ok and self.budget is not None:
            # every 1-cycle that still holds an unseen permutation needs one more word, the
            # current one too, and every word after this one costs at least one token
            if self.costly + len(head) + wasted + self.live > self.budget:
                ok = False
        if not ok:
            for c, k in reversed(added):
                self._remove(c, k)
            del self.letters[len0:]
            self.rec = rec0
            return False
        self.costly += len(head) + wasted
        self._undo.append((len0, rec0, added, len(head) + wasted))
        return True

    def pop(self) -> None:
        len0, rec0, added, cost = self._undo.pop()
        for c, k in reversed(added):
            self._remove(c, k)
        del self.letters[len0:]
        self.rec = rec0
        self.costly -= cost

    def entry_shortfall(self) -> int:
        """Lower bound on the slack still needed just to *enter* every unfinished 1-cycle.

        A 1-cycle with unseen permutations must be entered again by a word that leaves
        from a permutation q which is either still unseen or the current one. Entering
        with a longer head costs extra tokens. For each unfinished cycle take the
        cheapest such entry; the sum is a lower bound. Returns a large number when
        some cycle cannot be entered at all (a certain dead end).
        """
        pred = _pred_table(self.n)
        cur = self._code()
        best: dict[int, int] = {}
        seen = self.seen
        for p, (k, entries) in pred.items():
            if p in seen:
                continue
            b = best.get(k, 99)
            if b == 0:
                continue
            for q, extra in entries:
                if extra < b and (q == cur or q not in seen):
                    b = extra
                    if b == 0:
                        break
            best[k] = b
        return sum(best.values())

    @property
    def slack(self) -> int:
        """Costly tokens to spare once every unfinished 1-cycle has got one more word."""
        return self.budget - self.costly - self.live

    @property
    def done(self) -> bool:
        return len(self.seen) == self.total

    @property
    def depth(self) -> int:
        return len(self._undo)

    def string(self) -> str:
        return "".join(str(v + 1) for v in self.letters)


HEADS = {5: ("3", "23"), 6: ("4", "34", "234", "23", "3"), 7: ("5", "45", "345", "4", "2345")}
_PRED: dict[int, dict] = {}


def _pred_table(n: int) -> dict:
    """perm code p -> (its 1-cycle key, [(q code, extra cost)]) over the heads in HEADS[n]."""
    if n in _PRED:
        return _PRED[n]
    from itertools import permutations

    def code(w):
        c = 0
        for v in w:
            c = c * n + v
        return c

    def key(w):
        j = w.index(0)
        return code(w[j:] + w[:j])

    table: dict[int, tuple[int, list]] = {code(list(w)): (key(list(w)), []) for w in permutations(range(n))}
    for w in permutations(range(n)):
        q = code(list(w))
        for head in HEADS[n]:
            letters = list(w)
            rec = letters[::-1]
            for ch in head:
                v = rec.pop(int(ch))
                rec.insert(0, v)
                letters.append(v)
            wasted = 0
            for _ in range(n):
                v = rec.pop(n - 1)
                rec.insert(0, v)
                letters.append(v)
                if len(set(letters[-n:])) == n:
                    break
                wasted += 1
            else:
                continue
            table[code(letters[-n:])][1].append((q, len(head) + wasted - 1))
    for k, entries in table.values():
        entries.sort(key=lambda e: e[1])
    _PRED[n] = table
    return table


def replay(words: Sequence[Word], n: int) -> str:
    b = Builder(n)
    for w in words:
        if not b.push(w):
            raise ValueError(f"illegal word {w} at position {b.depth}")
    return b.string()
