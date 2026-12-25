"""Draw mirror-symmetric main paths at random, for lengths where list_paths.py cannot list them all.

The same growth from the centre as list_paths.py, but depth-first with the choices in random order, stopping at
the first path with exactly K rows per half and exactly the wanted value.  A draw that uses up its budget of
steps is thrown away and started again.  The paths are a sample, not a list: nothing can be concluded from
what is missing.

usage: sample_paths.py K VALUE JOINS COUNT OUT.jsonl [SEED 0] [ROWS 6543]
       K rows per half; JOINS as in list_paths.py (e.g. 321,312,231,132,213 or all3 or all4)
"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from list_paths import ALL4, CYC, N, THREE, T, W1I, W2, phi_cycles, tag  # noqa: E402
from superperm.routes import _mirror_code, join_table, lay, mirror  # noqa: E402


class Found(Exception):
    pass


def draw(k: int, value: int, joins, rows, rnd: random.Random, budget: int = 200_000):
    """One random mirror-symmetric main path with k rows per half and this value, or None."""
    JT = {j: join_table(N, j).tolist() for j in set(joins) | {"321", "4321"}}
    cost = {j: 5 * (len(j) - 3) for j in JT}
    centres = [("join", j) for j in JT if _mirror_code(j) == j and (j in joins or j == "4321")]
    centres += [("row", d) for d in (6, 4, 2)]
    rnd.shuffle(centres)
    worst = 2 + max(cost[j] for j in joins)          # a further row lowers the half's value by at most this
    for kind, c in centres:
        if kind == "join":
            sr = phi_cycles(0, JT[c][0])
            if sr is None:
                continue
            seen = bytearray(T.n_cycles)
            # the centre join is taken as the first step of the half and counted once, not twice
            x0, base, first = 0, cost[c], [c]

            def wrap(half, c=c):
                body = half[len(tag(c)):]
                return mirror(body) + tag(c) + body
        else:
            ee, cs = 0, []
            for q in range(c):
                cs.append(CYC[ee])
                xx = W1I[ee]
                if q < c - 1:
                    ee = W2[xx]
            sr = phi_cycles(0, xx)
            if sr is None:
                continue
            seen = bytearray(T.n_cycles)
            for cyc in cs:
                seen[cyc] = 1
            x0, base, first = xx, c - 5, list(joins)

            def wrap(half, c=c):
                return mirror(str(c) + half) + half

        if (value - base) % 2:
            continue                  # twice the half's value plus the centre cannot give this value
        out, steps = [], [0]

        def rec(x, left, v, js):
            js = list(js)
            rnd.shuffle(js)
            for j in js:
                e = JT[j][x]
                vj = v - cost[j]
                ds = list(rows)
                rnd.shuffle(ds)
                for d in ds:
                    rest = left - 1
                    # each row still to come changes the half's value by at most +1 and at least -worst
                    hi = base + 2 * (vj + d - 5 + rest)
                    lo = base + 2 * (vj + d - 5 - worst * rest)
                    if hi < value or lo > value:
                        continue
                    steps[0] += 1
                    if steps[0] > budget:
                        raise Found(None)
                    ee, cs, ok = e, [], True
                    for q in range(d):
                        cyc = CYC[ee]
                        if seen[cyc]:
                            ok = False
                            break
                        seen[cyc] = seen[sr[cyc]] = 1
                        cs.append(cyc)
                        xx = W1I[ee]
                        if q < d - 1:
                            ee = W2[xx]
                    if ok:
                        out.append(tag(j) + str(d))
                        vv = vj + d - 5
                        if rest == 0:
                            if base + 2 * vv == value:
                                raise Found(wrap("".join(out)))
                        else:
                            rec(xx, rest, vv, joins)
                        out.pop()
                    for cyc in cs:
                        seen[cyc] = seen[sr[cyc]] = 0

        try:
            rec(x0, k, 0, first)
        except Found as f:
            if f.args[0]:
                return f.args[0]
    return None


if __name__ == "__main__":
    k, value, count, out = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[4]), sys.argv[5]
    joins = ALL4 if sys.argv[3] == "all4" else THREE if sys.argv[3] == "all3" else sys.argv[3].split(",")
    seed = int(sys.argv[6]) if len(sys.argv) > 6 else 0
    rows = [int(c) for c in (sys.argv[7] if len(sys.argv) > 7 else "6543")]
    rnd = random.Random(seed)
    t0, got, tries = time.time(), {}, 0
    while len(got) < count and tries < 50 * count:
        tries += 1
        text = draw(k, value, joins, rows, rnd)
        if text is None:
            continue
        L = lay(text, N, 0)
        assert L is not None and L.score == value and mirror(text) == text, text
        got.setdefault(tuple(L.cycles), (text, L))
    with open(out, "w") as f:
        for text, L in sorted(got.values(), key=lambda tl: (len(tl[1].rows), tl[0])):
            f.write(json.dumps({"route": text, "V": L.score, "rows": len(L.rows), "cycles": len(L.cycles)}) + "\n")
    print("rows per half", k, "| value", value, "| joins", len(joins), "| draws", tries, "| paths", len(got), "|",
          round(time.time() - t0, 1), "s")
