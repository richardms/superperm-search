"""Two or more closed chains of rows and no main path at all: every way to lay them (compiled; issues 112 and 126).

    python experiments/chain_parts/clusters.py list VMIN LEVEL OUT.jsonl [PART NPARTS]
    python experiments/chain_parts/clusters.py decide OUT.jsonl PROCS SECONDS LEVEL CLUSTERS.jsonl [...]
    python experiments/chain_parts/clusters.py types VMIN

A string whose parts are all closed (closed chains, loops, whole 3-cycles) is a closed tour cut open at one step.  Its
total is T = 6 + the sum of (V - 6) over the closed chains, V their values, and 5 more when one of them has a [4321]
join, because the tour is then cut there; a whole 3-cycle hung on costs 1, a loop nothing.  The string has
5908 - T/5 letters, T = 15 for 5,905 and 20 for 5,904.

`list` takes the complete lists of closed chains of value VMIN (7) and more (data/chain_parts/low_value_chains.jsonl.gz,
to 32 rows, and closed_chains_to_40.jsonl.gz, value 10 and more to 40 rows; rows 6/4/3, joins 321 and [4321]), lays the
first chain of a cluster in one place and all others in every place where they share at most one 1-cycle with each
other and form no ring, and keeps every cluster with T >= LEVEL that passes the first test: every 1-cycle off the
chains lies in a loop that has at most one 1-cycle on each connected part of the cluster.  (Whole 3-cycles cannot help
a 1-cycle that fails it: a 3-cycle through a 1-cycle contains whole loops through it.)

OUT: one line for every such cluster: chains (text, value, start permutation, mirrored), total T, size, parts;
OUT.counts.json: how many chains fit beside each first chain, and the clusters met and passing by (size, T).  A
cluster comes up once for each of its chains of the first kind and for each symmetry of that chain.

`decide` asks experiments/mixed_finish/mixed.py for a finish of every cluster with loops and exactly T - LEVEL whole
3-cycles (and 5, 10, ... fewer), and appends one line each; it can be stopped and started again.
"""
from __future__ import annotations

import collections
import gzip
import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT, HERE, HERE.parent / "long_rings", HERE.parent / "mixed_finish"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from rings import renamings                                   # noqa: E402
from superperm.kernel import tables                           # noqa: E402
from superperm.routes import lay, mirror, parse, unparse      # noqa: E402

DATA = ROOT / "data" / "chain_parts"
MOST = 8                                                      # no cluster has more chains


@njit(cache=True)
def _hashes(cycles, act, H):
    out = np.zeros(len(act), np.int64)
    for p in range(len(act)):
        h = 0
        for c in cycles:
            h += H[act[p, c]]
        out[p] = h
    return out


@njit(cache=True)
def _fit(on, one, other, starts, act, out):
    """the placements (start, or 5040 + start for the mirror image) with at most one 1-cycle on `on`"""
    n = 0
    for q in starts:
        p, cycles = (q, one) if q < len(act) else (q - len(act), other)
        hits = 0
        for c in cycles:
            if on[act[p, c]]:
                hits += 1
                if hits > 1:
                    break
        if hits <= 1:
            if n < len(out):
                out[n] = q
            n += 1
    return n


@njit(cache=True)
def _passes(owner, loops, through, bad):
    """owner[c]: the part that 1-cycle c belongs to, or -1"""
    for q in range(len(loops)):
        bad[q] = False
        for a in range(5):
            o = owner[loops[q, a]]
            if o >= 0:
                for b in range(a + 1, 6):
                    if owner[loops[q, b]] == o:
                        bad[q] = True
                        break
            if bad[q]:
                break
    for c in range(len(owner)):
        if owner[c] < 0:
            alive = False
            for a in range(through.shape[1]):
                if not bad[through[c, a]]:
                    alive = True
                    break
            if not alive:
                return False
    return True


@njit(cache=True)
def _grow(first, lists, lengths, gain, four, need, loops, through, out, hist):
    """Depth first over the sets of chains.  first: 1-cycles of the first chain; lists[i, :lengths[i]]: those of the
    i-th chain that fits beside it; gain[i] = V - 6 (gain[-1]: the first chain's), four[i]: has a [4321] join.
    out[n] = size, T, parts, then the numbers of the chains.  hist[size, T] = (clusters, passing)."""
    m = len(lists)
    owner = np.full((MOST + 1, through.shape[0]), -1, np.int8)
    for c in first:
        owner[0, c] = 0
    parts = np.ones(MOST + 1, np.int64)                        # number of parts, and the next free name
    names = np.ones(MOST + 1, np.int64)
    at = np.zeros(MOST + 1, np.int64)
    total = np.zeros(MOST + 1, np.int64)
    has4 = np.zeros(MOST + 1, np.uint8)
    chosen = np.zeros(MOST + 1, np.int64)
    bad = np.zeros(len(loops), np.uint8)
    met = np.zeros(MOST + 2, np.int64)
    total[0], has4[0] = 6 + gain[m], four[m]
    n = tried = 0
    depth, at[0] = 0, 0
    while depth >= 0:
        i = at[depth]
        if i >= m or depth + 1 >= MOST:
            depth -= 1
            continue
        at[depth] += 1
        tried += 1
        met[:] = 0
        ok = True
        o = owner[depth]
        for a in range(lengths[i]):
            w = o[lists[i, a]]
            if w >= 0:
                met[w] += 1
                if met[w] > 1:
                    ok = False
                    break
        if not ok:
            continue
        o2 = owner[depth + 1]
        name = names[depth]
        joined = 0
        for c in range(len(o)):
            w = o[c]
            o2[c] = name if (w >= 0 and met[w]) else w
        for a in range(lengths[i]):
            o2[lists[i, a]] = name
        for w in range(name):
            joined += met[w]
        depth += 1
        chosen[depth] = i
        names[depth], parts[depth] = name + 1, parts[depth - 1] + 1 - joined
        total[depth], has4[depth] = total[depth - 1] + gain[i], has4[depth - 1] | four[i]
        at[depth] = i + 1
        t = total[depth] + 5 * has4[depth]
        if t >= need:
            good = _passes(o2, loops, through, bad)
            hist[depth + 1, t, 0] += 1
            hist[depth + 1, t, 1] += good
            if good:
                if n < len(out):
                    out[n, 0], out[n, 1], out[n, 2] = depth + 1, t, parts[depth]
                    for a in range(depth):
                        out[n, 3 + a] = chosen[a + 1]
                n += 1
    return n, tried


class Types:
    """The closed chains (or `only` those with these texts), highest value first, with every different placement of
    each."""

    def __init__(self, vmin: int, only=None, files=("low_value_chains.jsonl.gz", "closed_chains_to_40.jsonl.gz")):
        found = {}
        for f in files:
            with gzip.open(DATA / f, "rt") as fh:
                for d in map(json.loads, fh):
                    if d["chain_value"] >= vmin and (only is None or d["chain"] in only):
                        found[d["chain"]] = d
        self.chains = sorted(found.values(), key=lambda d: (-d["chain_value"], d["rows"], d["chain"]))
        self.act = renamings()[1]
        name = np.random.default_rng(1).integers(1, 2 ** 62, self.act.shape[1], dtype=np.int64)
        self.cycles, self.starts = [], []
        for d in self.chains:
            both = [np.array(lay(t, 7, 0).cycles, np.int32) for t in (d["chain"], mirror(d["chain"]))]
            h = np.concatenate([_hashes(c, self.act, name) for c in both])
            self.cycles.append(both)
            self.starts.append(np.sort(np.unique(h, return_index=True)[1]))

    def where(self, i: int, q: int) -> np.ndarray:
        """the 1-cycles of chain i in placement q"""
        n = len(self.act)
        return self.act[q % n, self.cycles[i][q // n]].astype(np.int32)


def clusters_with(T: Types, i: int, level: int, room: int = 200_000):
    """Every cluster whose first chain is the i-th, laid in its first place, and whose others are not before it in
    the list -> [(T, parts, [(number of the chain, placement), ...])], {(size, T): [met, passing]}, chains that fit,
    sets tried"""
    t = tables(7)
    loops = np.array(t.tc_cycles, np.int32)
    through = [[] for _ in range(t.n_cycles)]
    for q, members in enumerate(loops):
        for c in members:
            through[c].append(q)
    through = np.array(through, np.int32)
    first = T.where(i, 0)
    on = np.zeros(t.n_cycles, np.uint8)
    on[first] = 1
    fits, buf = [], np.zeros(20_000, np.int64)
    for j in range(i, len(T.chains)):
        n = _fit(on, *T.cycles[j], T.starts[j], T.act, buf)
        assert n <= len(buf), "more placements than room"
        fits += [(j, int(q)) for q in buf[:n]]
    if not fits:
        return [], {}, 0, 0
    sets = [T.where(j, q) for j, q in fits]
    lists = np.zeros((len(sets), max(map(len, sets))), np.int32)
    for a, s in enumerate(sets):
        lists[a, :len(s)] = s
    kinds = [j for j, _ in fits] + [i]
    gain = np.array([T.chains[j]["chain_value"] - 6 for j in kinds], np.int64)
    four = np.array([T.chains[j]["four_letter_joins"] > 0 for j in kinds], np.uint8)
    out, hist = np.zeros((room, 3 + MOST), np.int32), np.zeros((MOST + 2, 120, 2), np.int64)
    n, tried = _grow(first, lists, np.array([len(s) for s in sets], np.int64), gain, four, level, loops, through, out,
                     hist)
    assert n <= room, "more clusters than room"
    found = [(s[1], s[2], [(i, 0)] + [fits[a] for a in s[3:2 + s[0]]]) for s in out[:n].tolist()]
    return found, {(int(a), int(b)): [int(x) for x in hist[a, b]] for a, b in zip(*np.nonzero(hist[:, :, 0]))}, \
        len(fits), tried


def cut_open(text: str, start: int, mirrored: bool = False):
    """A laid closed chain as a main path: cut at its first [4321] join, or where its text begins if it has none ->
    (text, start permutation)."""
    text = mirror(text) if mirrored else text
    rows = [(d, j or "321") for d, j in parse(text)]
    i = next((i for i, (_, j) in enumerate(rows) if len(j) == 4), len(rows) - 1)
    turned = rows[i + 1:] + rows[:i + 1]
    turned[-1] = (turned[-1][0], "")
    k = lay(text, 7, start)
    return unparse(turned), int(k.entries[(i + 1) % len(rows)])


def verdict(cluster: dict, count: int, seconds: float) -> dict:
    """The finish of a cluster with loops and `count` whole 3-cycles, by the mixed finisher"""
    import mixed
    chains = sorted(cluster["chains"], key=lambda c: "[" not in c["chain"])           # one with a [4321] join first
    text, start = cut_open(chains[0]["chain"], chains[0]["start"], chains[0]["mirrored"])
    others = [lay(mirror(c["chain"]) if c["mirrored"] else c["chain"], 7, c["start"]) for c in chains[1:]]
    try:
        r = mixed.finish(text, count, seconds, 7, start, others)
    except ValueError as e:
        r = dict(result="dead", why=str(e))
    return dict(cluster, count=count, root=text, root_start=start, **{k: v for k, v in r.items() if k not in
                                                                    ("route", "value", "count")})


def _one(job):
    return verdict(*job)


def decide(out, procs, seconds, level, files):
    from multiprocessing import Pool
    key = lambda d, b: json.dumps([d["chains"], b])  # noqa: E731
    done = {key(d, d["count"]) for d in map(json.loads, open(out))} if Path(out).exists() else set()
    todo = []
    for d in (json.loads(x) for f in files for x in open(f)):
        for b in range((d["total"] - level) % 5, d["total"] - level + 1, 5):
            if key(d, b) not in done:
                todo.append((d, b, seconds))
    print(len(todo), "to decide", flush=True)
    tally, t0 = collections.Counter(), time.time()
    with Pool(procs) as pool, open(out, "a") as fh:
        for i, r in enumerate(pool.imap_unordered(_one, todo)):
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            tally[r["size"], r["total"], r["count"], r["result"]] += 1
            if r["result"] == "works":
                print("WORKS", r["length"], json.dumps(r["chains"]), r["count"], flush=True)
            if (i + 1) % 100 == 0:
                print(i + 1, dict(tally), round(time.time() - t0), "s", flush=True)
    print("done", dict(tally), round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "decide":
        decide(sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), sys.argv[6:])
        raise SystemExit
    mode, vmin = sys.argv[1], int(sys.argv[2])
    T = Types(vmin)
    if mode == "types":
        print(len(T.chains), "closed chains,", sum(map(len, T.starts)), "placements")
        raise SystemExit
    level, out = int(sys.argv[3]), sys.argv[4]
    part, nparts = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 5 else (0, 1)
    t0, hist, fit, tried, lines = time.time(), collections.defaultdict(lambda: [0, 0]), {}, 0, 0
    with open(out, "w") as fh:
        for i in range(part, len(T.chains), nparts):
            found, h, nfit, m = clusters_with(T, i, level)
            tried += m
            fit[i] = nfit
            for key, (a, b) in h.items():
                hist[key][0] += a
                hist[key][1] += b
            for total, parts, members in found:
                fh.write(json.dumps(dict(total=total, size=len(members), parts=parts, chains=[
                    dict(chain=T.chains[j]["chain"], value=T.chains[j]["chain_value"], start=q % 5040,
                         mirrored=q >= 5040) for j, q in members])) + "\n")
                lines += 1
            if (i // nparts) % 50 == 0:
                fh.flush()
                print(i, sum(a for a, _ in hist.values()), "clusters,", lines, "pass,", round(time.time() - t0), "s",
                      flush=True)
    with open(out + ".counts.json", "w") as fh:
        json.dump(dict(vmin=vmin, level=level, part=part, nparts=nparts, chains=len(T.chains), tried=tried,
                       seconds=round(time.time() - t0, 1), fit=sorted(fit.items()),
                       counts=[[*k, *v] for k, v in sorted(hist.items())]), fh)
    print("done", dict(hist), lines, "lines,", round(time.time() - t0), "s", flush=True)
