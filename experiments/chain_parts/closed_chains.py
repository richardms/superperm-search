"""Every closed chain of the record's make that gains, with no symmetry asked for (compiled; issue 112).

    python experiments/chain_parts/closed_chains.py list MMAX CMIN OUT.jsonl [PART NPARTS]
    python experiments/chain_parts/closed_chains.py classes OUT.jsonl LISTED.jsonl [LISTED.jsonl ...]
    python experiments/chain_parts/closed_chains.py alone OUT.jsonl CHAINS.jsonl[.gz]
    python experiments/chain_parts/closed_chains.py closing STRINGS.txt [STRINGS.txt ...]

A closed chain of value V, cut open at a join of three letters, is a main path of value V that a 321 join leads
back to its start; cut at a [4321] join it is a main path of value V + 5 that [4321] leads back.  So `list` is
the search of `experiments/every_path/allpaths.py` (rows of 6, 4 and 3, joins 321 and [4321], cut by "m more
rows add at most g(m)"), without its first test, and a main path of up to MMAX rows is written only when it
closes on a chain of value CMIN or more.  Every chain comes out once for each of its joins and directions.

`classes` keeps one text of every chain: cut at a 321 join, the smallest of all such turns of the chain and of
its mirror image.  It marks the chains of the catalogue of repeated units (`cut_open.py`,
data/chain_parts/catalogue_u22.jsonl.gz) and counts the 1-cycles that the chain strands on its own: 1-cycles off
the chain all of whose seven 2-cycles hold two or more 1-cycles of the chain.  No loop can bring those, so a
main path beside the chain would have to walk through them.

`alone` writes the chains that loops alone could finish as main paths for `long_palindromes/decide.py`.  A closed
chain with loops hung on it is a closed tour, and the tour cut at a join of the chain is a string: of 5908 - V/5
letters at a join of three letters, one letter shorter at a [4321] join.  A loop brings five new 1-cycles, so only
a chain whose value is a multiple of 5 can be finished this way; one cut answers for every cut of the chain.

`closing` is a check on finished strings (one a line, or lines of JSON with the string under "string" or "s"):
the heaviest step of the walk and the weight of the step from the last permutation back to the first.  A string
whose walk closes more cheaply than its heaviest step could be shortened by cutting the closed tour there.
"""
from __future__ import annotations

import gzip
import json
import lzma
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT, HERE, HERE.parent / "every_path"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import allpaths                                               # noqa: E402
from superperm.kernel import tables                           # noqa: E402
from superperm.routes import join_table, lay, mirror, parse, unparse  # noqa: E402

JOINS, ROWS = ["321", "4321"], (6, 4, 3)
SPLIT = allpaths.SPLIT


@njit(cache=True)
def _run(joins, rows, mmax, vmin, cmin, gain, jt, cost, cyc, w1i, w2, back3, back4, part, nparts, out):
    """Depth first over the main paths from permutation 0; out[i] = (rows, value, 3 or 4 for the join that closes
    it, then join and row of every step).  -> (written, nodes, out was too small)"""
    nj, nr = len(joins), len(rows)
    seen = np.zeros(int(cyc.max()) + 1, np.uint8)
    xs = np.zeros(mmax + 1, np.int32)
    vs = np.zeros(mmax + 1, np.int32)
    ji = np.zeros(mmax + 1, np.int32)
    di = np.zeros(mmax + 1, np.int32)
    nl = np.zeros(mmax + 1, np.int32)
    laid = np.zeros((mmax + 1, 6), np.int32)
    jsel = np.zeros(mmax + 1, np.int32)
    dsel = np.zeros(mmax + 1, np.int32)
    depth, n, nodes, split, over = 0, 0, 0, 0, False
    xs[0], vs[0], ji[0], di[0] = 0, 0, 0, -1
    while depth >= 0:
        for i in range(nl[depth]):
            seen[laid[depth, i]] = 0
        nl[depth] = 0
        di[depth] += 1
        if di[depth] == nr:
            di[depth] = 0
            ji[depth] += 1
        if ji[depth] >= (1 if depth == 0 else nj):
            depth -= 1
            continue
        j, d = joins[ji[depth]], rows[di[depth]]
        left = mmax - depth - 1
        vv = vs[depth] + d - 5 - (0 if depth == 0 else cost[j])
        if vv + gain[left] < vmin:
            continue
        ee, ok, xx = (0 if depth == 0 else jt[j, xs[depth]]), True, 0
        for q in range(d):
            c = cyc[ee]
            if seen[c]:
                ok = False
                break
            seen[c] = 1
            laid[depth, nl[depth]] = c
            nl[depth] += 1
            xx = w1i[ee]
            if q < d - 1:
                ee = w2[xx]
        if not ok:
            continue
        jsel[depth], dsel[depth] = j, d
        if depth == SPLIT - 1:
            split += 1
            if split % nparts != part:
                continue
        if depth >= SPLIT - 1 or part == 0:
            nodes += 1
            how = 0
            if vv >= cmin and back3[xx] == 0:
                how = 3
            elif vv >= cmin + 5 and back4[xx] == 0:
                how = 4
            if how:
                if n < out.shape[0]:
                    out[n, 0], out[n, 1], out[n, 2] = depth + 1, vv, how
                    for i in range(depth + 1):
                        out[n, 3 + 2 * i], out[n, 4 + 2 * i] = jsel[i], dsel[i]
                    n += 1
                else:
                    over = True
        if left:
            depth += 1
            xs[depth], vs[depth], ji[depth], di[depth], nl[depth] = xx, vv, 0, -1, 0
    return n, nodes, over


def closing_paths(mmax: int, cmin: int, part: int = 0, nparts: int = 1, room: int = 2_000_000):
    """-> ([(text, rows, value of the main path, join that closes it, value of the chain)], nodes)"""
    names, ji, jt, cost, cyc, w1i, w2, through = allpaths.tables(JOINS)
    gain = allpaths.gains(JOINS, list(ROWS), mmax)
    out = np.zeros((room, 3 + 2 * mmax), np.int16)
    n, nodes, over = _run(ji, np.array(sorted(ROWS, reverse=True), np.int32), mmax, cmin, cmin,
                          np.array(gain, np.int32), jt, cost, cyc, w1i, w2, join_table(7, "321").astype(np.int32),
                          join_table(7, "4321").astype(np.int32), part, nparts, out)
    if over:
        raise ValueError("more closing main paths than room")
    found = []
    for i in range(n):
        m = int(out[i, 0])
        text = "".join((allpaths.tag(names[int(out[i, 3 + 2 * a])]) if a else "") + str(int(out[i, 4 + 2 * a]))
                       for a in range(m))
        how = "321" if out[i, 2] == 3 else "4321"
        found.append((text, m, int(out[i, 1]), how, int(out[i, 1]) - (5 if how == "4321" else 0)))
    return found, int(nodes)


def turns(text: str, closing: str) -> list[str]:
    """every text of the closed chain that is cut at a 321 join"""
    rows = parse(text)
    cyc = rows[:-1] + [(rows[-1][0], closing)]                # the closing join after the last row
    out = []
    for i in range(len(cyc)):
        if cyc[i][1] == "321":
            r = cyc[i + 1:] + cyc[:i + 1]
            out.append(unparse(r[:-1] + [(r[-1][0], "")]))
    return out


def canonical(text: str, closing: str = "321") -> str | None:
    """one text for the chain and its mirror image (None when the chain has no 321 join)"""
    both = turns(text, closing) + turns(mirror(text), closing)    # the mirror image closes by the same join
    return min(both) if both else None


def stranded(text: str) -> tuple[int, int]:
    """-> (1-cycles of the chain, 1-cycles off it that no loop can bring)"""
    t = tables(7)
    k = lay(text, 7, 0)
    on = np.zeros(t.n_cycles, bool)
    on[k.cycles] = True
    full = on[t.tc_cycles].sum(axis=1) >= 2                   # 2-cycles that cannot be a loop
    through = [[] for _ in range(t.n_cycles)]
    for q, members in enumerate(t.tc_cycles):
        for c in members:
            through[int(c)].append(q)
    lost = ~on & full[np.array(through)].all(axis=1)
    return int(on.sum()), int(lost.sum())


def classes(files, catalogue=ROOT / "data" / "chain_parts" / "catalogue_u22.jsonl.gz") -> list[dict]:
    old = set()
    with gzip.open(catalogue, "rt") as fh:
        for x in fh:
            d = json.loads(x)
            t = d["unit"] * d["k"]
            old.add(canonical(t, parse(t)[-1][1] or "321"))   # a unit that ends in a written join closes by it
    seen: dict[str, dict] = {}
    for f in files:
        for x in open(f):
            d = json.loads(x)
            c = canonical(d["route"], d["closes_by"])
            if c is None or c in seen:
                continue
            k = lay(c, 7, 0)
            assert k is not None and k.closes and int(k.score) == d["chain_value"], (c, d)
            cyc, lost = stranded(c)
            seen[c] = dict(chain=c, rows=d["rows"], chain_value=d["chain_value"], four_letter_joins=c.count("["),
                           in_catalogue=c in old, cycles=cyc, stranded=lost)
    return sorted(seen.values(), key=lambda d: (-d["chain_value"], d["rows"], d["chain"]))


def alone(chains) -> list[dict]:
    """the chains that loops alone could finish, each as a main path (its text is cut at a 321 join)"""
    return [dict(route=d["chain"], rows=d["rows"], value=d["chain_value"], stranded=d["stranded"],
                 four_letter_joins=d["four_letter_joins"], in_catalogue=d["in_catalogue"])
            for d in chains if d["chain_value"] % 5 == 0]


def closing_weight(s: str, n: int = 7) -> tuple[int, int]:
    """-> (the heaviest step of the walk of the string, the weight of the step from its last permutation back to
    its first).  When the second is the smaller, the closed tour cut at the heaviest step is a shorter string."""
    seen, order = set(), []
    for i in range(len(s) - n + 1):
        w = s[i:i + n]
        if len(set(w)) == n and w not in seen:
            seen.add(w)
            order.append((i, w))
    heaviest = max(b[0] - a[0] for a, b in zip(order, order[1:]))
    last, first = order[-1][1], order[0][1]
    return heaviest, next(k for k in range(1, n + 1) if last[k:] == first[:n - k])


if __name__ == "__main__":
    if sys.argv[1] == "closing":
        tab: dict[tuple[int, int, int], int] = {}
        for f in sys.argv[2:]:
            opener = gzip.open if f.endswith(".gz") else lzma.open if f.endswith(".xz") else open
            with opener(f, "rt") as fh:
                for x in fh:
                    x = x.strip()
                    if x.startswith("{"):                     # a line of JSON with the string under "string" or "s"
                        d = json.loads(x)
                        x = d.get("string") or d.get("s") or ""
                    if len(x) > 7 and set(x) <= set("1234567"):
                        key = (len(x), *closing_weight(x, len(set(x))))
                        tab[key] = tab.get(key, 0) + 1
        for (length, heaviest, back), count in sorted(tab.items()):
            print(f"{count} strings of {length}: heaviest step {heaviest}, step back to the start {back}")
        print(sum(tab.values()), "strings,", sum(c for (_, h, b), c in tab.items() if b < h), "could be shortened")
    elif sys.argv[1] == "alone":
        opener = gzip.open if sys.argv[3].endswith(".gz") else open
        with opener(sys.argv[3], "rt") as fh:
            paths = alone([json.loads(x) for x in fh])
        with open(sys.argv[2], "w") as fh:
            for d in paths:
                fh.write(json.dumps(d) + "\n")
        print(len(paths), "chains as main paths,", sum(d["stranded"] == 0 for d in paths), "strand no 1-cycle")
    elif sys.argv[1] == "list":
        mmax, cmin, outp = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        part, nparts = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, 1)
        t0 = time.time()
        found, nodes = closing_paths(mmax, cmin, part, nparts)
        with open(outp, "w") as fh:
            for text, m, v, how, cv in found:
                fh.write(json.dumps(dict(route=text, rows=m, value=v, closes_by=how, chain_value=cv)) + "\n")
        print(f"part {part} of {nparts}: {nodes} nodes, {len(found)} closing main paths, {time.time() - t0:.0f} s")
    else:
        rows = classes(sys.argv[3:])
        with open(sys.argv[2], "w") as fh:
            for d in rows:
                fh.write(json.dumps(d) + "\n")
        print(len(rows), "chains,", sum(d["in_catalogue"] for d in rows), "of them in the catalogue")
