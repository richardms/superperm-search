"""Exact window re-solve, a control for "the neighbourhood is closed" (issue 189).

Take out letters a .. b-1 of a superpermutation and look for a replacement of k letters such that
s[:a] + M + s[b:] still holds every permutation.  The permutations inside the kept prefix or suffix need nothing;
every other one ("needed") needs one of the windows that meet M.  There are k + n - 1 such windows when the prefix
and the suffix are long enough, so at most k + n - 1 - (needed) of them may be wasted: windows that are no
permutation or one already counted.  A depth-first search places the letters of M one by one, counts the wasted
windows and stops a branch as soon as it has wasted more; failed states (letters placed, last n - 1 letters,
permutations covered) are cached.  A second bound counts the arcs of needed permutations on their 1-cycles (see
`replace`).  An answer "none" is a proof.

`sweep` makes the move over sampled windows of up to w letters (moved on by `step`), trying all shorter
replacement lengths not excluded by the counting bound, and repeats until a whole pass changes nothing.
A complete final pass proves closure at sampled starts; by containment it proves closure at every start
for widths <= w - step + 1. An undecided window does not prove closure.  Its
starting strings are the greedy strings of the control of #182 (`greedy` here is the same generator).

    python experiments/window_control/window.py N SEED COUNT W STEP SECONDS OUT.jsonl
    python experiments/window_control/window.py file STRINGS.txt W STEP SECONDS OUT.jsonl

One line per string: `n`, `seed` and `index` (the greedy string's seed and place; for strings from a file `seed` is
null and `index` is the line number, from 0), `w`, `step`, `limit` (seconds per window), `start` and `end` (lengths),
`passes`, `gains` (letters gained per pass), `timeouts` (undecided windows in final no-gain pass),
`timeout_attempts` (all passes), `search` ("all_shorter_lengths"), `seconds`, `end_string`, and for
strings from a file `source` (the file's name). Both modes skip already recorded indices in OUT for the
same settings; use a new output file rather than silently mixing historical one-letter runs with these results.
"""
from __future__ import annotations

import itertools
import json
import math
import os
import random
import sys
import time


class Timeout(Exception):
    pass


def permutations_in(t: str, n: int) -> set:
    return {t[i:i + n] for i in range(len(t) - n + 1) if len(set(t[i:i + n])) == n}


def greedy(n: int, rng: random.Random) -> str:
    """Start from a random permutation and keep appending the fewest letters that reach a permutation not yet in
    the string, ties broken at random (the generator of experiments/symbol_reinsert/control.py, #188)."""
    sym = "123456789"[:n]
    todo = {"".join(p) for p in itertools.permutations(sym)}
    s = "".join(rng.sample(sym, n))
    todo.discard(s)
    while todo:
        for k in range(1, n + 1):
            head = s[len(s) - (n - k):]
            cands = sorted(q for q in todo if q.startswith(head))
            if cands:
                s += rng.choice(cands)[n - k:]
                for i in range(len(s) - n - k + 1, len(s) - n + 1):
                    todo.discard(s[i:i + n])
                break
    return s


def replace(s: str, a: int, b: int, k: int, deadline: float = math.inf):
    """A middle of exactly k letters for s[a:b], or None if there is none (proved).  Raises Timeout."""
    if time.time() > deadline:
        raise Timeout
    sym = sorted(set(s))
    n = len(sym)
    P, S = s[:a], s[b:]
    every = {"".join(p) for p in itertools.permutations(sym)}
    need = sorted(every - permutations_in(P, n) - permutations_in(S, n))
    bit = {q: 1 << i for i, q in enumerate(need)}
    full = (1 << len(need)) - 1
    # windows that meet M and lie inside the string: they start at a - n + 1 .. a + k - 1, clipped to the string
    first, last = max(0, a - n + 1), min(a + k + len(S) - n, a + k - 1)
    slack = (last - first + 1) - len(need)
    if slack < 0:
        return None
    # A second bound.  Two permutation windows next to each other are one 1-cycle apart (q, then q[1:] + q[0]), so
    # the needed permutations come in runs of such steps, one 1-cycle each, with a wasted window between runs.  The
    # needed permutations not yet covered form arcs (most runs of next steps) on their 1-cycles, and a run stays in
    # one arc: so at least (arcs - 1) more windows are wasted, one more if the last window is a permutation whose
    # next step is not needed.
    cycle, spot = {}, {}
    for q in need:
        if q not in cycle:
            r = q
            for j in range(n):
                cycle[r], spot[r] = q, j
                r = r[1:] + r[0]
    names = sorted(set(cycle.values()))
    cid = {c: i for i, c in enumerate(names)}
    left = [0] * len(names)
    for q in need:
        left[cid[cycle[q]]] |= 1 << spot[q]
    ring = (1 << n) - 1
    arcs_of = [0] * (1 << n)
    for m in range(1, 1 << n):
        arcs_of[m] = 1 if m == ring else sum(1 for i in range(n) if m >> i & 1 and not m >> ((i - 1) % n) & 1)
    head_S = S[:n - 1]
    failed = set()
    nodes = [0]

    def finish(text, covered, wasted):
        t = text + head_S
        for i in range(max(0, len(text) - n + 1), len(text)):
            w = t[i:i + n]
            if len(w) < n:
                break
            if w in bit and not covered & bit[w]:
                covered |= bit[w]
            else:
                wasted += 1
        return covered == full and wasted <= slack

    def go(text, placed, covered, wasted, arcs):
        nodes[0] += 1
        if nodes[0] & 4095 == 0 and time.time() > deadline:
            raise Timeout
        if placed == k:
            return text[a:] if finish(text, covered, wasted) else None
        key = (placed, text[-(n - 1):], covered)
        if key in failed:
            return None
        if arcs:
            more = arcs - 1
            if len(text) >= n:
                w = text[-n:]
                nxt = w[1:] + w[0]
                if len(set(w)) == n and not (nxt in bit and not covered & bit[nxt]):
                    more += 1
            if wasted + more > slack:
                failed.add(key)
                return None
        options = []
        for c in sym:
            w = (text + c)[-n:] if len(text) + 1 >= n else None
            gain = w is not None and w in bit and not covered & bit[w]
            options.append((not gain, c, w, gain))
        options.sort()
        for _, c, w, gain in options:
            nw = wasted + (w is not None and not gain)
            if nw > slack:
                continue
            if gain:
                i = cid[cycle[w]]
                old = left[i]
                left[i] = old & ~(1 << spot[w])
                r = go(text + c, placed + 1, covered | bit[w], nw, arcs + arcs_of[left[i]] - arcs_of[old])
                left[i] = old
            else:
                r = go(text + c, placed + 1, covered, nw, arcs)
            if r is not None:
                return r
        failed.add(key)
        return None

    sys.setrecursionlimit(max(10_000, 4 * k + 100))
    return go(P, 0, 0, 0, sum(arcs_of[m] for m in left))


def sweep(s: str, w: int, step: int, seconds: float = 5.0, *, all_lengths: bool = True,
          with_attempts: bool = False):
    """Return (string, passes, gains, final undecided), plus cumulative attempts if requested.

    By default try all shorter lengths: infeasibility at k does not in
    general imply infeasibility at k-1. all_lengths=False reproduces the
    historical one-letter descent for comparison, not all-length closure.
    """
    if w < 1 or step < 1 or seconds < 0:
        raise ValueError("positive window/step and nonnegative seconds required")
    n = len(set(s))
    total = math.factorial(n)
    gains, attempts = [], 0
    while True:
        gained, undecided = 0, 0
        a = 0
        while a < len(s):
            b = min(len(s), a + w)
            deadline = time.time() + seconds
            # At most k+n-1 starts are not entirely inside P or S.
            # P,S are unchanged when this window is shortened, so the
            # bound stays valid through every accepted replacement.
            need = total - len(permutations_in(s[:a], n) | permutations_in(s[b:], n))
            lower = max(0, need - n + 1)
            for k in range(b - a - 1, lower - 1, -1):
                try:
                    mid = replace(s, a, b, k, deadline)
                except Timeout:
                    undecided += 1
                    attempts += 1
                    break
                if mid is None:
                    if not all_lengths:
                        break
                    continue
                t = s[:a] + mid + s[b:]
                assert len(permutations_in(t, n)) == total, "a permutation was lost"
                gained += len(s) - len(t)
                s, b = t, a + len(mid)
            a += step
        gains.append(gained)
        if not gained:
            result = s, len(gains), gains, undecided
            return result + (attempts,) if with_attempts else result


def run(n, seed, starts, w, step, seconds, out, source=None):
    try:
        with open(out) as fh:
            previous = [json.loads(line) for line in fh if line.strip()]
        settings = dict(n=n, seed=seed, w=w, step=step, limit=seconds, source=source,
                        search="all_shorter_lengths")
        if any(any(row.get(k) != v for k, v in settings.items()) for row in previous):
            raise ValueError("different search settings or historical output; use a new output file")
        done = {row["index"] for row in previous}
    except FileNotFoundError:
        done = set()
    with open(out, "a") as fh:
        for i, s0 in enumerate(starts):
            if i in done:
                continue
            t0 = time.time()
            s, passes, gains, timeouts, attempts = sweep(s0, w, step, seconds, with_attempts=True)
            d = dict(n=n, seed=seed, index=i, w=w, step=step, limit=seconds, start=len(s0), end=len(s), passes=passes,
                     gains=gains, timeouts=timeouts, timeout_attempts=attempts, search="all_shorter_lengths",
                     seconds=round(time.time() - t0, 1), end_string=s)
            if source is not None:
                d["source"] = source
            fh.write(json.dumps(d) + "\n")
            fh.flush()
            print(json.dumps({k: v for k, v in d.items() if k != "end_string"}), flush=True)


def main(argv):
    if argv[0] == "file":
        with open(argv[1]) as fh:
            starts = ["".join(line.split()) for line in fh if line.strip()]
        n = len(set(starts[0]))
        for t in starts:
            assert len(set(t)) == n and len(permutations_in(t, n)) == math.factorial(n), "not a superpermutation"
        w, step = int(argv[2]), int(argv[3])
        run(n, None, starts, w, step, float(argv[4]), argv[5], os.path.basename(argv[1]))
        return
    n, seed, count, w, step = map(int, argv[:5])
    rng = random.Random(seed)
    starts = [greedy(n, rng) for _ in range(count)]
    run(n, seed, starts, w, step, float(argv[5]), argv[6])


if __name__ == "__main__":
    main(sys.argv[1:])
