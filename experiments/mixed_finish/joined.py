"""The beginning of one given main path, a few new rows, and the end of another, joined anew (compiled).

    python experiments/mixed_finish/joined.py PATHS.jsonl OUT.jsonl VMIN NEW [PART NPARTS] [all]

Every given main path and its mirror image is cut after every row.  Every beginning is followed by up to NEW new rows
(6, 5, 4, 3 with any join of three letters or [4321]) and then, through any of these joins, by every end; the end
keeps its text but its symbols are renamed so that it goes on where the new rows stop.  So the end lies somewhere else
than in the given main path, unlike in neighbours.py.  Written are the main paths (no 1-cycle walked twice) of value
VMIN and more that pass the first test, in the form of neighbours.py: one line for every number b of whole 3-cycles
that would make a string of 5,905 or 5,904 letters; OUT.counts.json has the different texts listed and passing for
every (rows, value).  With `all` the texts that fail the first test are written too.  PART and NPARTS share out the
beginnings.

Each text is met once: the first new row must not go on as a given main path does after that beginning, nor the last
new row come as one does before that end, and of a text and its mirror image only one is followed.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "mixed_finish"))
sys.path.insert(0, str(ROOT / "experiments" / "long_rings"))

from neighbours import JOINS, LEVEL, ROWS, _tables  # noqa: E402
from rings import renamings  # noqa: E402
from superperm.routes import lay, mirror, parse, unparse  # noqa: E402

WORDS = 12                                                     # 720 1-cycles as 12 words of 64 bits


@njit(cache=True)
def _good(mask, through, hits):
    """Does every 1-cycle that is not in the mask lie in a loop with at most one 1-cycle in it?"""
    hits[:] = 0
    n = through.shape[0]
    for c in range(n):
        if mask[c >> 6] >> np.uint64(c & 63) & np.uint64(1):
            for q in range(through.shape[1]):
                hits[through[c, q]] += 1
    for c in range(n):
        if not mask[c >> 6] >> np.uint64(c & 63) & np.uint64(1):
            alive = False
            for q in range(through.shape[1]):
                if hits[through[c, q]] <= 1:
                    alive = True
                    break
            if not alive:
                return False
    return True


@njit(cache=True)
def _join(heads, exits, values, goes_on, number, tails, tail_value, comes_before, twin, new, vmin, jt, cost, rows,
          row_mask, row_exit, through, out):
    """Every head, up to `new` rows, every tail.  tails[p, t] = the 1-cycles of tail t entered at the permutation p;
    the tails are sorted by falling value.  goes_on[h, j, k]: head h with join j and row k is a head too;
    comes_before[t, k, j]: row k with join j and tail t is a tail too.  number[h] = place of head h among all heads,
    twin[t] = that of the mirror image of tail t.  out[n] = head, tail, number of new rows, value, passes, then join,
    row, ... and the last join.  Returns (found, tails tried)."""
    nj, nd, nt = len(jt), len(rows), len(tail_value)
    hits = np.zeros(int(through.max()) + 1, np.int32)
    xs, vs, ji, di = np.zeros(new + 2, np.int32), np.zeros(new + 2, np.int32), np.zeros(new + 2, np.int32), \
        np.zeros(new + 2, np.int32)
    masks = np.zeros((new + 2, WORDS), np.uint64)
    whole = np.zeros(WORDS, np.uint64)
    n = tried = 0
    top = tail_value[0]
    for h in range(len(heads)):
        depth = 0
        xs[0], vs[0], masks[0] = exits[h], values[h], heads[h]
        fresh = True
        while depth >= 0:
            if fresh:
                fresh = False
                ji[depth], di[depth] = 0, -1
                here = masks[depth]
                for j in range(nj):
                    p = jt[j, xs[depth]]
                    v = vs[depth] - cost[j]
                    at_p = tails[p]
                    for t in range(nt):
                        if v + tail_value[t] < vmin:
                            break
                        tried += 1
                        clash = False
                        for w in range(WORDS):
                            if at_p[t, w] & here[w]:
                                clash = True
                                break
                        if clash or twin[t] < number[h] or (depth and comes_before[t, di[depth - 1], j]):
                            continue
                        if n < len(out):
                            for w in range(WORDS):
                                whole[w] = at_p[t, w] | here[w]
                            out[n, 0], out[n, 1], out[n, 2], out[n, 3] = h, t, depth, v + tail_value[t]
                            out[n, 4] = _good(whole, through, hits)
                            for k in range(depth):
                                out[n, 5 + 2 * k], out[n, 6 + 2 * k] = ji[k], di[k]
                            out[n, 5 + 2 * depth] = j
                        n += 1
            di[depth] += 1
            if di[depth] == nd:
                di[depth] = 0
                ji[depth] += 1
            if ji[depth] >= nj or depth >= new:
                depth -= 1
                continue
            e, k = jt[ji[depth], xs[depth]], di[depth]
            v = vs[depth] - cost[ji[depth]] + rows[k] - 5
            if v + (new - depth - 1) + top < vmin or (depth == 0 and goes_on[h, ji[0], k]):
                continue
            clash = False
            for w in range(WORDS):
                if row_mask[e, k, w] & masks[depth, w]:
                    clash = True
                    break
            if clash:
                continue
            for w in range(WORDS):
                masks[depth + 1, w] = masks[depth, w] | row_mask[e, k, w]
            xs[depth + 1], vs[depth + 1] = row_exit[e, k], v
            depth += 1
            fresh = True
    return n, tried


def _bits(sets):
    m = np.zeros(sets.shape[:-1] + (WORDS,), np.uint64)
    for q in range(sets.shape[-1]):
        c = sets[..., q]
        word, bit = c >> 6, np.uint64(1) << (c & 63).astype(np.uint64)
        idx = np.indices(c.shape)
        np.bitwise_or.at(m, (*idx, word), bit)
    return m


@njit(cache=True)
def _renamed(act, cycles, t, out):
    """out[p, t] = the 1-cycles after the renaming that takes permutation 0 to p, as bits"""
    for p in range(len(act)):
        for c in cycles:
            a = int(act[p, c])
            out[p, t, a >> 6] |= np.uint64(1) << np.uint64(a & 63)


def pieces(texts):
    """The different beginnings (as lists of (row, join after it), the last join open) of the texts and their mirror
    images, and the different ends."""
    heads, tails = {}, {}
    for t in dict.fromkeys(u for x in texts for u in (x, mirror(x))):
        rows = [(d, j or "321") for d, j in parse(t)]
        for a in range(1, len(rows) + 1):
            head = tuple(rows[:a - 1]) + ((rows[a - 1][0], ""),)
            heads.setdefault(head, None)
        for a in range(len(rows)):
            tail = tuple(rows[a:-1]) + ((rows[-1][0], ""),)
            tails.setdefault(tail, None)
    return list(heads), list(tails)


def value_of(rows):
    return sum(d for d, _ in rows) - 5 * len(rows) - 5 * sum(len(j) - 3 for _, j in rows if j)


def joined(texts, vmin, new, part=0, nparts=1, everything=False, room=3_000_000):
    """{text (the smaller of it and its mirror image): (value, rows, passes)}, {(rows, value): [listed, passing]},
    tails tried"""
    jt, cost, rows, row_cycles, row_exit, through = _tables()
    act = renamings()[1]                                       # act[p, c]: 1-cycle c after renaming 0 -> p
    nperm = row_exit.shape[0]
    row_mask = np.zeros((nperm, len(ROWS), WORDS), np.uint64)
    for k, d in enumerate(ROWS):
        row_mask[:, k] = _bits(row_cycles[:, k, :d])
    every_head, tails = pieces(texts)
    number = {h: i for i, h in enumerate(every_head)}
    tails.sort(key=lambda r: (-value_of(r), r))
    is_tail, best_head = set(tails), max(map(value_of, every_head)) + new
    tails = [t for t in tails if value_of(t) + best_head >= vmin]
    heads = [h for h in every_head if value_of(h) + new + value_of(tails[0]) >= vmin][part::nparts]
    hm, hx = np.zeros((len(heads), WORDS), np.uint64), np.zeros(len(heads), np.int32)
    goes_on = np.zeros((len(heads), len(JOINS), len(ROWS)), np.uint8)
    for i, h in enumerate(heads):
        x = lay(unparse(list(h)), 7, 0)
        hm[i], hx[i] = _bits(np.array([[c for r in x.rows for c in r]]))[0], x.end
        for j, name in enumerate(JOINS):
            for k, d in enumerate(ROWS):
                goes_on[i, j, k] = h[:-1] + ((h[-1][0], name), (d, "")) in number
    tm = np.zeros((nperm, len(tails), WORDS), np.uint64)
    before = np.zeros((len(tails), len(ROWS), len(JOINS)), np.uint8)
    twin = np.zeros(len(tails), np.int32)
    for i, t in enumerate(tails):
        text = unparse(list(t))
        _renamed(act, np.array([c for r in lay(text, 7, 0).rows for c in r]), i, tm)
        rev = [(d, j or "321") for d, j in parse(mirror(text))]
        twin[i] = number[tuple(rev[:-1]) + ((rev[-1][0], ""),)]
        for j, name in enumerate(JOINS):
            for k, d in enumerate(ROWS):
                before[i, k, j] = ((d, name),) + t in is_tail
    out = np.zeros((room, 6 + 2 * new), np.int32)
    n, tried = _join(hm, hx, np.array([value_of(h) for h in heads], np.int32), goes_on,
                     np.array([number[h] for h in heads], np.int32), tm,
                     np.array([value_of(t) for t in tails], np.int32), before, twin, new, vmin, jt, cost, rows,
                     row_mask, row_exit, through, out)
    assert n <= room, "more main paths than room"
    given = {min(t, mirror(t)) for t in texts}
    seen, kept, hist = set(given), {}, {}
    for s in out[:n].tolist():
        head, tail, c = heads[s[0]], tails[s[1]], s[2]
        nrows = len(head) + c + len(tail)
        if c == 0 or s[4] or everything:
            mid = [(ROWS[s[6 + 2 * a]], JOINS[s[7 + 2 * a]]) for a in range(c)]
            text = unparse(list(head[:-1]) + [(head[-1][0], JOINS[s[5]])] + mid + list(tail))
            text = min(text, mirror(text))
            if text in seen:
                continue
            seen.add(text)
            if s[4] or everything:
                kept[text] = (s[3], nrows, bool(s[4]))
        a = hist.setdefault((nrows, s[3]), [0, 0])
        a[0] += 1
        a[1] += s[4]
    return kept, hist, tried


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "all"]
    paths, out, vmin, new = args[0], args[1], int(args[2]), int(args[3])
    part, nparts = (int(args[4]), int(args[5])) if len(args) > 4 else (0, 1)
    t0 = time.time()
    texts = [json.loads(x)["route"] for x in open(paths)]
    kept, hist, tried = joined(texts, vmin, new, part, nparts, "all" in sys.argv)
    lines = 0
    with open(out, "w") as fh:
        for c, (v, nrows, good) in kept.items():
            for b in range(v % 5, v - LEVEL + 1, 5):
                fh.write(json.dumps(dict(route=c, value=v, rows=nrows, count=b, first_test=good)) + "\n")
                lines += 1
    with open(out + ".counts.json", "w") as fh:
        json.dump(dict(paths=len(texts), vmin=vmin, new=new, joins=JOINS, rows=ROWS, part=part, nparts=nparts,
                       tried=tried, lines=lines, seconds=round(time.time() - t0, 1),
                       counts=[[*k, *v] for k, v in sorted(hist.items())]), fh)
    print(f"part {part} of {nparts}: {tried} joins tried, {sum(a for a, _ in hist.values())} main paths, "
          f"{sum(b for _, b in hist.values())} pass, {time.time() - t0:.0f} s", flush=True)
