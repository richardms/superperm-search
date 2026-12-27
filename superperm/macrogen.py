"""Three-level generation: tokens -> words -> committed detours through a 2-cycle.

A 2-cycle is what the word (n-2 | n) walks: said n-1 times it visits n-1 one-cycles
in full and comes back to where it started. A *detour* leaves the current 1-cycle
after some of its permutations, walks the other n-2... (precisely: n-2 further
1-cycles for the walk that started in this one) in full, and returns to finish the
1-cycle it left. In token words that is the bracket pair  (n-2 | k) ... (n-2 | rest).

An action is (head, run, commit):
  commit=False  plain word, as in wordgen.
  commit=True   word, then a promise: the next moves walk the whole 2-cycle that
                starts from here and come back. It is only legal when every 1-cycle
                of that 2-cycle is still untouched, which is checked at once.
While a promise is open the head is forced to n-2 and the only choice at each
1-cycle is whether (and after how many permutations) to open a nested detour.
With no promise open ("top level") any word may be played.
"""
from __future__ import annotations

from .wordgen import Builder, Word

Action = tuple[str, int, bool]


class MacroBuilder:
    def __init__(self, n: int, budget: int | None, vocab: list[Word]):
        self.n = n
        self.b = Builder(n, budget)
        self.vocab = list(vocab)
        self.step = str(n - 2)
        self.full: Word = (self.step, n)
        # frames: [1-cycles of the promised walk still to enter, permutations left in the parent]
        self.frames: list[list[int]] = []
        self.rem = 0                    # unseen permutations ahead in the current 1-cycle
        self._undo: list[tuple] = []

    # -- helpers -------------------------------------------------------------
    def _walk_free(self, rem: int) -> bool:
        """Can the 2-cycle starting from the current permutation be walked in full, and the current
        1-cycle be finished on return? rem = its unseen permutations. A shorter return word would
        leave the 1-cycle unfinished, and the budget would then ask for one more word."""
        b = self.b
        k = 0
        while k < self.n - 2 and b.push(self.full):
            k += 1
        ok = k == self.n - 2
        if ok:
            ok = b.push((self.step, rem))
            if ok:
                b.pop()
        for _ in range(k):
            b.pop()
        return ok

    def _ahead(self) -> int:
        """Unseen permutations directly ahead by rotation."""
        b = self.b
        k = 0
        while b.push(("", 1)):
            k += 1
        for _ in range(k):
            b.pop()
        return k

    # -- moves ---------------------------------------------------------------
    def push(self, a: Action) -> bool:
        head, run, commit = a
        b = self.b
        saved = (self.rem, [f[:] for f in self.frames])
        first = b.depth == 0
        if self.frames:
            # inside a promise: either enter the next 1-cycle of the walk, or return to the parent
            if head != self.step:
                return False
            fr = self.frames[-1]
            if self.rem != 0:
                return False
        if not b.push((head, run)):
            return False
        if first:
            rem = self.n - (self.n - 1) - run       # first cycle: n-1 forced tokens gave 1 permutation
            rem = self.n - 1 - run
        elif self.frames:
            fr = self.frames[-1]
            if fr[0] > 0:
                fr[0] -= 1
                rem = self.n - run
            else:
                rem = fr[1] - run
                self.frames.pop()
            if rem < 0:
                b.pop()
                self.rem, self.frames = saved
                return False
        else:
            rem = self._ahead()
        if self.frames or commit:
            # inside a promise a 1-cycle may only be left through a detour
            if (rem > 0) != commit:
                b.pop()
                self.rem, self.frames = saved
                return False
        if commit:
            if rem <= 0 or not self._walk_free(rem):
                b.pop()
                self.rem, self.frames = saved
                return False
            self.frames.append([self.n - 2, rem])
            rem = 0
        self.rem = rem
        self._undo.append(saved)
        return True

    def pop(self) -> None:
        self.b.pop()
        self.rem, self.frames = self._undo.pop()

    def candidates(self) -> list[Action]:
        if self.frames:
            fr = self.frames[-1]
            top = self.n if fr[0] > 0 else fr[1]
            return [(self.step, top, False)] + [(self.step, k, True) for k in range(1, top)]
        out: list[Action] = []
        for h, r in self.vocab:
            out.append((h, r, False))
            out.append((h, r, True))
        return out

    @property
    def done(self) -> bool:
        return self.b.done

    def string(self) -> str:
        return self.b.string()


def parse(words: list[Word], n: int, budget: int | None, vocab: list[Word]) -> list[Action] | None:
    """Write a word sequence as actions, using a promise wherever one fits. None if impossible."""
    m = MacroBuilder(n, budget, vocab)
    out: list[Action] = []
    fails = [0]

    def rec(i: int) -> bool:
        if i == len(words):
            return m.done and not m.frames
        h, r = words[i]
        for commit in (True, False):
            if m.push((h, r, commit)):
                out.append((h, r, commit))
                if rec(i + 1):
                    return True
                out.pop()
                m.pop()
                fails[0] += 1
                if fails[0] > 2000:
                    return False
        return False

    import sys
    sys.setrecursionlimit(10000)
    return out if rec(0) else None
