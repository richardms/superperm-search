"""Independent, bounded Stage 8 price comparison (issue #377).

No search state or case ledger is modified.  SciPy proposes prices only; all
rejections are checked with Python integers.  --index verifies the external
tables at the pinned commit; the pilot itself has no external dependency.
"""
import argparse
import hashlib
import itertools
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from docs.n7_restrictions import short_companions as sc

INDEX_BLOB = "50c10c73e5112dcb34381c7585832d9dc5499e87"
CODES = ("321", "231", "213", "312", "132")
CLASSES = sorted(sc.ALL_CLASSES)
CID = {c: i for i, c in enumerate(CLASSES)}
ALL = frozenset(range(720))
SUPPORTS = tuple(sorted(tuple(sorted(CID[c] for c in s)) for s in sc.supports()))


def circles():
    """Retain cyclic order so subrows are contiguous."""
    seen = set()
    for p in itertools.permutations(range(1, 8)):
        if p in seen:
            continue
        marks = [p]
        for _ in range(5):
            marks.append(sc.rowstep(marks[-1]))
        seen.update(marks)
        yield tuple(CID[sc.cls(x)] for x in marks)


CIRCLES = tuple(circles())
assert len(CIRCLES) == 840
assert {frozenset(c) for c in CIRCLES} == {
    frozenset(CID[x] for x in c) for c in sc.circles()
}


def index_check(path):
    raw = path.read_bytes()
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == INDEX_BLOB
    sections = dict((s.split()[0], s) for s in raw.decode().split("\ndef ")[1:])
    def unpack(name, bits):
        expr = sections[name].split("let z : Nat := ",1)[1].split("\n  (z >>>",1)[0]
        tokens = iter(re.findall(r"0x[0-9a-f]+|bif|i\.ble|then|else|[0-9]+|[()]",expr))
        def parse(t):
            if t == "(":
                val = parse(next(tokens))
                assert next(tokens) == ")"
                return val
            if t.startswith("0x"):
                return int(t,16)
            assert t == "bif" and next(tokens) == "i.ble"
            cut = int(next(tokens))
            assert next(tokens) == "then"
            left = parse(next(tokens))
            assert next(tokens) == "else"
            return cut,left,parse(next(tokens))
        tree = parse(next(tokens))
        assert next(tokens,None) is None
        def lookup(t,i):
            if isinstance(t,int):
                return t
            cut,left,right = t
            return lookup(left if i <= cut else right,i)
        return [(lookup(tree,i) >> ((i%128)*bits)) & ((1<<bits)-1) for i in range(5040)]
    packed, cls_, reverse, nexts = (unpack(n, b) for n, b in
                                      (("packed",21), ("cls",10), ("reverse",13), ("nexts",65)))
    words = [tuple(1 + ((z >> (3*j)) & 7) for j in range(7)) for z in packed]
    assert set(words) == set(itertools.permutations(range(1, 8)))
    def mark(w):
        return (w[-1],) + w[:-1]
    def rank(w):
        # External order: pivot descending; rotate the six non-pivot symbols
        # to their smallest, rank the remaining five, then rotate left.
        g = w[-1]
        k = w.index(min(w[:-1]))
        z = w[k:6] + w[:k]
        tail = z[1:]
        lex = sum(sum(y < x for y in tail[k+1:])*f for k,(x,f) in enumerate(zip(tail,(24,6,2,1,1))))
        return 720*(7-g) + 6*lex + (-k)%6
    mapping = {}
    for i, w in enumerate(words):
        assert rank(w) == i
        assert 0 <= cls_[i] < 720 and 0 <= reverse[i] < 5040
        c = CID[sc.cls(mark(w))]
        assert c == CID[sc.cls(mark(words[cls_[i]]))]
        assert mapping.setdefault(cls_[i], c) == c
        j = i-i%6+(i+1)%6
        assert mark(words[j]) == sc.rowstep(mark(w))
        assert mark(words[reverse[i]]) == (mark(w)[0],) + mark(w)[:0:-1]
        for k, code in enumerate(CODES):
            n = (nexts[i] >> (13*k)) & 8191
            assert n < 5040 and mark(words[n]) == sc.join(mark(w), code)
            # Check actual six-window distance, not just symbolic relabelling.
            z = words[n]
            assert min(d for d in range(1, 7) if w[d:6] == z[:6-d]) == 2
    assert set(mapping) == ALL and set(mapping.values()) == ALL
    print("external index: 5040 words, 720 classes, 5040 turns, 5040 reversals, 25200 joins verified")


def maximal_rows(a, max_hits):
    """All inclusion-maximal contiguous runs with at most max_hits in a."""
    result = set()
    for c in CIRCLES:
        for k in range(6):
            row = c[k:] + c[:k]
            hits = 0
            out = []
            for x in row:
                hits += x in a
                if hits > max_hits:
                    break
                if x not in a:
                    out.append(x)
            if out:
                result.add(tuple(sorted(out)))
    # Nonnegative prices permit supersets, but keeping all maximal-at-start
    # rows makes this simpler to audit. Empty rows have price zero.
    return tuple(sorted(result))


def catalogue(a):
    assert a <= ALL
    supports = tuple(s for s in SUPPORTS if len(a.intersection(s)) <= 1)
    loops = tuple(c for c in CIRCLES if len(a.intersection(c)) <= 1)
    return supports, maximal_rows(a, 0), maximal_rows(a, 1), loops


def bounds(a, q, nmain, ncomp, nloop, cat=None, u=7):
    """Return exact OLD and NEW slack; negative NEW is a necessary-condition failure.

    u supports; nmain remaining main rows; ncomp ordinary companion rows;
    nloop pure loops. A is a subset of the main's actually visited classes.
    """
    assert len(q) == 720 and all(type(x) is int and x >= 0 for x in q)
    assert all(q[c] == 0 for c in a)
    assert min(nmain, ncomp, nloop, u) >= 0
    s, m, c, l = cat if cat is not None else catalogue(a)
    def value(x):
        return sum(q[i] for i in x)
    def new(x):
        return value(x) - min(q[i] for i in x)
    def top(pool, f, count):
        return sum(sorted(map(f, pool), reverse=True)[:count])
    def cap(pool, f):
        return max(map(f, pool), default=0)
    total = sum(q)
    old = (nmain+ncomp+nloop)*cap(CIRCLES, value) + top(s, value, u) - total
    new_slack = (nmain*cap(m, value) + ncomp*cap(c, value) + nloop*cap(l, new)
                 + top(s, new, u) - total)
    assert new_slack <= old
    return old, new_slack


def propose(a, counts, split, cat, u=7, *, normalise=False):
    """LP proposal only. Constrain prices in [0,1] for a bounded objective."""
    import numpy as np
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix
    s, m, c, l = cat
    def children(piece):
        hit = a.intersection(piece)
        parents = hit if hit else piece
        return [tuple(x for x in piece if x != p) for p in parents]
    groups = (m,c,tuple(x for piece in l for x in children(piece))) if split else (CIRCLES,)
    budgets = counts if split else (sum(counts),)
    # Cap variables for row kinds, and standard top-u epigraph for supports:
    # sum u-largest <= u*lambda+sum max(0, support_value-lambda).
    ng = len(groups)
    lam = 720+ng
    size = lam+1+len(s)
    rr, cc, vv = [], [], []
    n = 0
    def constraint(pool, cap, extra=None):
        nonlocal n
        for x in pool:
            rr.append(n); cc.append(x); vv.append(1)
        rr.append(n); cc.append(cap); vv.append(-1)
        if extra is not None:
            rr.append(n); cc.append(extra); vv.append(-1)
        n += 1
    for j, pool in enumerate(groups):
        for x in pool:
            constraint(x,720+j)
    for j, x in enumerate(s):
        for subset in children(x) if split else (x,):
            constraint(subset,lam,lam+1+j)
    obj = np.array([-1.0]*720 + list(budgets) + [u] + [1.0]*len(s))
    # The homogeneous LP may return all zeros on a pass. Fix the total
    # for comparisons among nonzero price vectors on the late sample.
    eq = {}
    if normalise:
        eq = dict(A_eq=np.array([[1.] * 720 + [0.] * (size - 720)]), b_eq=[1.])
    res = linprog(obj, A_ub=coo_matrix((vv,(rr,cc)),shape=(n,size)).tocsr(),
                  b_ub=np.zeros(n), bounds=[(0,0 if x in a else 1) for x in range(720)]
                  + [(0,None)]*(size-720), method="highs", **eq)
    if not res.success:
        return None
    # The solver never certifies anything. Independent exact sums below.
    scale = 10**9 if normalise else 10**6
    return [0 if x in a else max(0, round(float(res.x[x]) * scale)) for x in range(720)]


def walk_sample(seed, depth, r, marks, cap=100_000):
    """Bounded deterministic DFS to one actual class-simple Stage 8 prefix.
    Match the target's hole budget and half-direction bound; no completion
    or completeness claim. Return None if the cap is reached.
    """
    rng = random.Random(seed)
    nodes = 0
    h = 6*r-marks
    hmin = (0,) + sc.CHAIN_HOLES
    half = r//2
    def rec(p, used, lengths, joins):
        nonlocal nodes
        nodes += 1
        if nodes > cap:
            return None
        i = len(lengths)
        holes = 6*i-len(used)
        left = h-holes
        if left < hmin[r-i] or left > 5*(r-i):
            return None
        if i <= half and 2*(holes+hmin[half-i]) > h:
            return None
        if i == r and sum(lengths[:half]) < sum(lengths[-half:]):
            return None
        if i == depth:
            # replay through project definitions, not just recursion's masks
            word = "".join(str(k)+(f"[{joins[j]}]" if j < len(joins) else "")
                           for j,k in enumerate(lengths))
            a = frozenset(CID[c] for c in sc.classes_of(sc.walk(word)[0]))
            assert a == used
            return a, word, nodes
        row = []
        q = p
        for _ in range(6):
            c = CID[sc.cls(q)]
            if c in used or c in [x for x,_ in row]:
                break
            row.append((c,q))
            q = sc.rowstep(q)
        for k in range(len(row),0,-1):
            # Valid chain bound on all consecutive rows (stronger than just
            # the budget filter, not a new restriction).
            lens = lengths+(k,)
            if any(6*j-sum(lens[-j:]) < hmin[j] for j in range(1,len(lens)+1)):
                continue
            new = used.union(x for x,_ in row[:k])
            if i+1 == depth:
                result = rec(q,new,lens,joins)
                if result is not None:
                    return result
                continue
            codes = list(CODES)
            rng.shuffle(codes)
            for code in codes:
                q = sc.join(row[k-1][1],code)
                if CID[sc.cls(q)] not in new:
                    result = rec(q,new,lens,joins+(code,))
                    if result is not None:
                        return result
                if nodes > cap:
                    return None
        return None
    return rec(sc.START,frozenset(),(),())


def plants():
    """Positive relaxed tree plants: genuine catalogue supports/loops and a
    closed five-row circuit (complete, so not a mixed-family witness).
    The main is a class set, not a legal main walk. Choose a single parent
    in each disjoint piece, then cover the remaining root by singleton rows.
    """
    rng = random.Random(377)
    for _ in range(6):
        rows,_ = sc.walk("66666",closed=True)
        rename = dict(zip(range(1,8),rng.sample(range(1,8),7)))
        ring = {CID[sc.cls(tuple(rename[x] for x in mark))] for row in rows for mark in row}
        assert len(ring) == 30
        reserved, parent = set(ring), {rng.choice(sorted(ring))}
        for pool, count in ((SUPPORTS,7), (CIRCLES,3)):
            for _ in range(count):
                choices = [p for p in pool if not reserved.intersection(p)]
                piece = rng.choice(choices)
                reserved.update(piece)
                parent.add(rng.choice(piece))
        main = ALL - reserved | parent
        a = frozenset(rng.sample(sorted(main), len(main)-5))
        yield a, (len(main-a),5,3)


def main():
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    ap = argparse.ArgumentParser()
    ap.add_argument("--index",type=Path)
    ap.add_argument("--lp",action="store_true")
    ap.add_argument("--witnesses",type=Path,help="write exact price records for this bounded pilot")
    ap.add_argument("--verify",type=Path,help="check recorded price vectors without SciPy")
    args = ap.parse_args()
    if args.witnesses is not None and not args.lp:
        ap.error("--witnesses requires --lp")
    if args.index:
        index_check(args.index)
    # A strict synthetic boundary: one 30-class attached support must
    # contribute at most 29 new classes. The old loose cap says 30.
    a = ALL-frozenset(SUPPORTS[0])
    assert bounds(a,[int(x not in a) for x in range(720)],0,0,0,u=1) == (0,-1)
    if args.verify:
        records = json.loads(args.verify.read_text())
        assert records, "no records"
        for rec in records:
            rows, joins = sc.walk(rec["word"])
            assert set(joins) <= set(CODES) and not rec["word"].endswith("]")
            a = frozenset(CID[c] for c in sc.classes_of(rows))
            i,r,B = rec["depth"],rec["r"],rec["B"]
            assert len(rows) == i and sum(map(len,rows)) == len(a)
            assert all(type(x) is int for x in (i, r, B, rec["marks"]))
            assert 1 <= i <= r and 0 <= B < 97 - r
            assert len(a) + (r-i) <= rec["marks"] <= len(a) + 6*(r-i)
            masks = {k: int(v) for k, v, _ in (line.split() for line in
                     Path(__file__).with_name("options.txt").read_text().splitlines() if line.strip())}
            assert masks[f"{r}:{rec['marks']}"] & (1 << B)
            counts = (r-i,97-r-B,B)
            old,same = bounds(a,rec["old_prices"],*counts)
            _,split = bounds(a,rec["split_prices"],*counts)
            assert (old,same,split) == (rec["old_slack"],rec["same_slack"],rec["split_slack"])
            assert list(bounds(a,[int(x not in a) for x in range(720)],*counts)) == rec["uniform_slacks"]
        print("recorded integer bounds verified (no floating point)")
    rng = random.Random(20270101)
    for a, counts in plants():
        cat = catalogue(a)
        for q in ([0 if x in a else rng.randrange(100) for x in range(720)],
                  [int(x not in a) for x in range(720)]):
            old_slacks = bounds(a,q,*counts,cat)
            assert min(old_slacks) >= 0
            # One genuinely new singleton main row; reevaluate with its price zero.
            x = min(ALL-a)
            z = q.copy()
            z[x] = 0
            assert bounds(a|{x},z,counts[0]-1,counts[1],counts[2])[1] <= old_slacks[1]
        if args.lp:
            for split in (False,True):
                q = propose(a,counts,split,cat)
                assert q is not None and min(bounds(a,q,*counts,cat)) >= 0
    print("six relaxed positive plants: no false rejection; strict synthetic boundary passed")
    if not args.lp:
        return
    # Actual open-pair targets from options.txt, not completions.
    samples = tested = old_kill = new_kill = improved = uniform_improved = 0
    records = []
    for r,marks,B in ((56,302,0),(48,260,2)):
        for seed,depth in ((0,12),(1,20),(2,30),(3,38)):
            result = walk_sample(seed,depth,r,marks)
            if result is None:
                print(f"{r}:{marks} B={B} seed {seed} depth {depth}: no sample within cap")
                continue
            a,word,nodes = result
            cat = catalogue(a)
            if len(cat[0]) < 7 or len(set().union(*map(set,cat[0]))-a) < 203:
                print(f"{r}:{marks} B={B} seed {seed} depth {depth}: basic space test fails")
                continue
            counts = (r-depth,97-r-B,B)
            samples += 1
            qo = propose(a,counts,False,cat)
            qn = propose(a,counts,True,cat)
            if qo is None or qn is None:
                continue
            tested += 1
            old, same = bounds(a,qo,*counts,cat)
            _, new = bounds(a,qn,*counts,cat)
            new = min(same,new)
            old_kill += old < 0
            new_kill += new < 0
            improved += same < old
            uniform = bounds(a,[int(x not in a) for x in range(720)],*counts,cat)
            uniform_improved += uniform[1] < uniform[0]
            records.append(dict(r=r,marks=marks,B=B,depth=depth,word=word,
                                old_prices=qo,split_prices=qn,old_slack=old,
                                same_slack=same,split_slack=bounds(a,qn,*counts,cat)[1],
                                uniform_slacks=uniform))
            print(f"{r}:{marks} B={B} seed {seed} depth {depth} marks {len(a)} nodes {nodes}: "
                  f"old {old/1e6:.3f}, same-price split {same/1e6:.3f}, best split {new/1e6:.3f}; {word}")
    print(f"prefixes {samples}, priced {tested}, old cuts {old_kill}, new cuts {new_kill}, "
          f"strictly tighter at same optimised prices {improved}, at uniform prices {uniform_improved}")
    if args.witnesses:
        args.witnesses.write_text(json.dumps(records,indent=2)+"\n")


if __name__ == "__main__":
    main()
