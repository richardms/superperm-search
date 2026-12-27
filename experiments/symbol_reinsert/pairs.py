"""Take two symbols out of a superpermutation and put both back, inside one window of gaps at a time (issue 182).

W is the string without the symbols a and b, and every gap of W holds one of the seven words "", a, b, ab, ba, aba,
bab.  These are enough (Codex, #184, `docs/two_symbol_gap_domain.md`): a gap that holds any other word can be cut
down to one of them without losing a permutation, and some known strings need aba (the 5,913 palindrome of
`data/known` has 121).  A permutation is an arrangement C of the other n-2 symbols with a and b put in:
u0 c1 u1 ... c(n-2) u(n-2) with words u over {a, b} of two letters in all.
An occurrence of C at W[i .. i+n-3] gives it when the inner gaps i+1 .. i+n-3 hold exactly u1 .. u(n-3), gap i ends
with u0 and gap i+n-2 starts with u(n-2).  Every permutation must be given by some occurrence.

Over the whole string this is too hard for the solver even at six symbols, so `sweep` frees only the gaps of one
window [lo, hi] at a time (all other gaps keep their words) and asks for another placement inside it with no more
letters.  "complete" means that the window has no other placement with as few letters (a proof, for words of at
most three letters, so for any placement); "time" that the solver ran out of time.

    python experiments/symbol_reinsert/pairs.py STRING_FILE PAIRS WIDTH STEP OUT.jsonl [SECONDS]

PAIRS is a comma-separated list such as 57,12.  One JSON line is written for each window.
"""
from __future__ import annotations

import itertools
import json
import math
import sys
import time

from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Solver


def split(s: str, a: str, b: str):
    """-> W and the word over a, b in each of its len(W) + 1 gaps."""
    W, words, cur = [], [], []
    for c in s:
        if c in (a, b):
            cur.append(c)
        else:
            words.append("".join(cur))
            cur = []
            W.append(c)
    words.append("".join(cur))
    return "".join(W), words


def build(W: str, words) -> str:
    return "".join(words[g] + (W[g] if g < len(W) else "") for g in range(len(W) + 1))


def model(s: str, a: str, b: str):
    """-> (W, own words, word variables v[g, w], clauses, pool, missing, letter literals, words)."""
    symbols = sorted(set(s))
    n = len(symbols)
    W, own = split(s, a, b)
    L = len(W)
    WORDS = (a, b, a + b, b + a, a + b + a, b + a + b)
    assert all(w in ("",) + WORDS for w in own), "a gap holds a word that is none of the seven"
    pool = IDPool()
    v = {(g, w): pool.id((g, w)) for g in range(L + 1) for w in WORDS}
    clauses = [[-v[g, w1], -v[g, w2]] for g in range(L + 1) for w1, w2 in itertools.combinations(WORDS, 2)]
    m = n - 2
    occ = {}
    for i in range(L - m + 1):
        c = W[i:i + m]
        if len(set(c)) == m:
            occ.setdefault(c, []).append(i)
    rest = [x for x in symbols if x not in (a, b)]
    missing = 0
    for p in itertools.permutations(rest + [a, b]):
        us, cur = [], []
        for x in p:
            if x in (a, b):
                cur.append(x)
            else:
                us.append("".join(cur))
                cur = []
        us.append("".join(cur))
        c = "".join(x for x in p if x not in (a, b))
        lits = []
        for i in occ.get(c, []):
            t = pool.id(("t", p, i))
            lits.append(t)
            for j in range(1, m):
                if us[j]:
                    clauses.append([-t, v[i + j, us[j]]])
                else:
                    clauses.extend([-t, -v[i + j, w]] for w in WORDS)
            if us[0]:
                clauses.append([-t] + [v[i, w] for w in WORDS if w.endswith(us[0])])
            if us[m]:
                clauses.append([-t] + [v[i + m, w] for w in WORDS if w.startswith(us[m])])
        missing += not lits
        clauses.append(lits)
    letters = ([], [], [])                     # the gap holds at least one, two, three letters
    for g in range(L + 1):
        for k, lits in enumerate(letters):
            y = pool.id(("letters", k + 1, g))
            lits.append(y)
            longer = [v[g, w] for w in WORDS if len(w) > k]
            clauses.extend([-x, y] for x in longer)
            clauses.append([-y] + longer)
    return W, own, v, clauses, pool, missing, letters, WORDS


def sweep(s: str, a: str, b: str, width: int = 100, step: int = 50, seconds: float = 30.0, count: int = 5,
          out=None, los=None):
    """Other placements with no more letters, one window of gaps at a time.  -> one dict a window.  LOS, if given,
    lists the window starts to run (for example the windows that ran out of time before, with more time)."""
    symbols = sorted(set(s))
    W, own, v, clauses, pool, missing, letters, WORDS = model(s, a, b)
    assert not missing
    L = len(W)
    solver = Solver(name="cadical195", bootstrap_with=clauses)
    top, res = pool.top, []
    for lo in (range(0, L + 1, step) if los is None else los):
        hi = min(L, lo + width)
        t1 = time.time()
        top += 1
        on = top                               # switches this window's own clauses on
        keep = [on] + [v[g, w] if own[g] == w else -v[g, w]
                       for g in itertools.chain(range(0, lo), range(hi + 1, L + 1)) for w in WORDS]
        inside = range(lo, hi + 1)
        have = sum(len(own[g]) for g in inside)
        card = CardEnc.atmost(lits=[lits[g] for lits in letters for g in inside], bound=have, top_id=top,
                              encoding=EncType.seqcounter)
        top = max(top, card.nv)
        for c in card.clauses:
            solver.add_clause(c + [-on])
        solver.add_clause([-v[g, own[g]] for g in inside if own[g]] +
                          [v[g, w] for g in inside if not own[g] for w in WORDS] + [-on])
        found, status = [], "count"
        while len(found) < count:
            r = None
            while r is None and time.time() - t1 < seconds:
                solver.conf_budget(100_000)
                r = solver.solve_limited(assumptions=keep)
            if r is None or r is False:
                status = "time" if r is None else "complete"
                break
            chosen = {x for x in solver.get_model() if x > 0}
            words = [next((w for w in WORDS if v[g, w] in chosen), "") for g in range(L + 1)]
            t = build(W, words)
            n = len(symbols)
            assert len({t[i:i + n] for i in range(len(t) - n + 1) if len(set(t[i:i + n])) == n}) == math.factorial(n)
            found.append(t)
            solver.add_clause([-v[g, words[g]] for g in inside if words[g]] +
                              [v[g, w] for g in inside if not words[g] for w in WORDS] + [-on])
        solver.add_clause([-on])               # this window is done
        r = dict(a=a, b=b, lo=lo, hi=hi, own_inside=have, status=status, seconds=round(time.time() - t1, 1),
                 lengths=[len(x) for x in found], strings=found)
        res.append(r)
        if out is not None:
            out.write(json.dumps(r) + "\n")
            out.flush()
        if hi == L and los is None:
            break
    solver.delete()
    return res


if __name__ == "__main__":
    path, pairs, width, step, outp = sys.argv[1:6]
    seconds = float(sys.argv[6]) if len(sys.argv) > 6 else 30.0
    s = "".join(open(path).read().split())
    with open(outp, "a") as fh:
        for ab in pairs.split(","):
            sweep(s, ab[0], ab[1], int(width), int(step), seconds, out=fh)
