"""Bounded paired-end control of issue #283 (Codex, 29 December 2026).

Both ends can trade score; this does not test the one-end 8/10 search.
Run without options to reproduce the complete candidate sets and static screens.
Run --sat to replay all surviving spellings against the unrestricted whole-loop
SAT cover model (requires python-sat; an UNSAT result rules out any finish).
"""
from __future__ import annotations
import argparse
import collections
import hashlib
import lzma
import sys
import itertools
import json
from pathlib import Path
from functools import lru_cache
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from superperm.kernel import tables
from superperm.routes import parse, unparse, mirror, lay, join_table

CODES=tuple(''.join(x) for x in itertools.permutations('123') if ''.join(x)!='123')
T=tables(7)
JT={j:join_table(7,j) for j in CODES}
CY=list(map(int,T.cyc)); WI=list(map(int,T.w1_inv)); W2=list(map(int,T.w2))
JT={j:list(map(int,a)) for j,a in JT.items()}
B=[1<<i for i in range(720)]
def mask(cycles): return sum(B[c] for c in cycles)

@lru_cache(None)
def choices(x):
    out=[]
    for j,tab in JT.items():
        m=0; e=tab[x]
        for d in range(1,7):
            b=B[CY[e]]
            if m&b: break
            m|=b; xx=WI[e]
            out.append((j,d,xx,m))
            e=W2[xx]
    return out

def extend(text,end,used,L,lo,hi):
    # Include empty extension. Prune only by max attainable remaining gain and minimum attainable loss.
    rows=parse(text)
    def rec(x,seen,add,v):
        depth=len(add)
        if lo<=v<=hi:
            r=list(rows)
            for j,d in add:
                r[-1]=(r[-1][0],j)
                r.append((d,''))
            yield unparse(r),v,depth
        if depth==L:return
        for j,d,y,m in choices(x):
            vv=v+d-5
            rem=L-depth-1
            if vv+rem<lo or vv-4*rem>hi or m&seen:continue
            yield from rec(y,seen|m,add+[(j,d)],vv)
    yield from rec(end,used,[],0)

def bare(route,k):
    rows=parse(route)[k:-k]
    return unparse(rows[:-1]+[(rows[-1][0],'')])

def generate(seeds,k=4,L=4):
    """All spellings up to mirror; no dedup by incomplete graph keys.

    For target score S=5(5908-target_length), existing core score V and M0 cycles,
    the new ends must contribute score D=S-V. With r added all3 rows,
    they add D+5r cycles. Since M is a multiple of five, M<=295 gives
    r <= (295-M0-D)//5. Each added row contributes between -4 and +1.
    """
    result={}; stats={}
    for target in (5906,5907):
        S=(5908-target)*5
        for source in (5908,5909):
            cs=set()
            for x in seeds:
                if x['L']==source:
                    c=bare(x['route'],k)
                    cs.add(min(c,mirror(c)))
            cnt=collections.Counter(cores=len(cs))
            out=set()
            for c in sorted(cs):
                core=lay(c,7); assert core
                want=S-core.score
                # Total added rows r: added cycles=want+5r, as all added joins are three-letter.
                max_rows=min(2*L,(295-len(core.cycles)-want)//5)
                # Also enforce M>=200 at the leaf; lo-score -4 per row.
                if max_rows<0 or want>max_rows or want < -4*max_rows:continue
                cnt['eligible_cores']+=1
                cm=mirror(c); cl=lay(cm,7); assert cl
                ask=min(L,max_rows)
                for left,v,r in extend(cm,cl.end,mask(cl.cycles),ask,want-min(L,max_rows),want+4*min(L,max_rows)):
                    avail=min(L,max_rows-r)
                    d=want-v
                    if not -4*avail<=d<=avail:continue
                    w=mirror(left); wk=lay(w,7); assert wk
                    for t,_,rr in extend(w,wk.end,mask(wk.cycles),avail,d,d):
                        if not 200<=len(core.cycles)+want+5*(r+rr)<=295:continue
                        cnt['laid']+=1
                        out.add(min(t,mirror(t)))
            cnt['canonical_spellings']=len(out)
            stats[f'{source}->{target}']=dict(cnt)
            result.setdefault(target,set()).update(out)
            print(source,target,cnt,flush=True)
    return result,stats

def screen(route):
    """Necessary conditions for any whole-loop finish; no solver call."""
    k=lay(route,7); assert k
    root=set(k.cycles)
    forbidden=k.forbidden
    use=[i for i,cs in enumerate(T.tc_cycles) if i not in forbidden and len(root.intersection(cs))<=1]
    rem=set(range(720))-root
    union={int(c) for i in use for c in T.tc_cycles[i]}
    if not rem<=union:
        return 'uncovered'
    # Connectedness of possible hypergraph, contracting the route.
    reachable=set(root)
    pending=use
    while pending:
        nxt=[]
        for i in pending:
            cs=T.tc_cycles[i]
            if reachable.intersection(cs): reachable.update(map(int,cs))
            else: nxt.append(i)
        if len(nxt)==len(pending):break
        pending=nxt
    if len(reachable)<720:return 'disconnected'
    return 'open'

def canonical(s):
    def norm(w):
        return w.translate(str.maketrans("".join(dict.fromkeys(w)), "1234567"))
    return min(norm(s), norm(s[::-1]))


def digest(rows):
    return hashlib.sha256(("\n".join(sorted(rows)) + "\n").encode()).hexdigest()


def read_summary():
    return json.loads((ROOT / "data/price_gap_paired/summary.json").read_text())


def verify_seed_archives(data):
    """Materialised seeds are tied to a specific corpus snapshot.
    Verify literal coverage and M independently of the route reader.
    """
    files = [ROOT / p for p in data["source_files"] if p != "data/corpus/index.jsonl"]
    strings = {}
    for f in files:
        with (lzma.open(f, "rt") if f.suffix == ".xz" else f.open()) as fh:
            for line in fh:
                if not line.strip():
                    continue
                s = canonical(line.split()[-1])
                strings[hashlib.sha256(s.encode()).hexdigest()[:16]] = s
    perms = {"".join(p) for p in itertools.permutations("1234567")}
    def circular(w):
        return min(w[i:] + w[:i] for i in range(len(w)))
    for seed in data["seed_routes"]:
        s = strings[seed["sha"]]
        hits = [(i, q) for i in range(len(s)-6) if (q := s[i:i+7]) in perms]
        assert len(s) == seed["L"] and {q for _, q in hits} == perms
        twos = collections.Counter((a[0], circular(a[1:]))
                                   for (i, a), (j, b) in zip(hits, hits[1:])
                                   if j-i == 2 and b == a[2:] + a[1] + a[0])
        assert 720 - 5 * sum(v == 6 for v in twos.values()) == seed["M"]
        k = lay(seed["route"], 7)
        assert k and len(k.cycles) == seed["M"] and len(k.rows) == seed["rows"]
        assert k.score == (5908-seed["L"])*5


def verify(data, check_seeds=True):
    if check_seeds:
        verify_seed_archives(data)
    results, stats = generate(data["seed_routes"])
    assert stats == data["generation"]
    all_open = {}
    for target, routes in results.items():
        expect = data["targets"][str(target)]
        cnt = collections.Counter()
        survivors, orders, m_counts = [], set(), collections.Counter()
        for route in sorted(routes):
            k = lay(route, 7)
            assert k.score == (5908-target)*5 and 200 <= len(k.cycles) <= 299
            orders.add(min(tuple(k.cycles), tuple(lay(mirror(route), 7).cycles)))
            m_counts[str(len(k.cycles))] += 1
            r = screen(route)
            cnt[r] += 1
            if r == "open":
                survivors.append(route)
        assert len(routes) == expect["spellings"] and digest(routes) == expect["spellings_sha256"]
        assert len(orders) == expect["order_classes"] and dict(m_counts) == expect["M_spellings"]
        assert cnt["uncovered"] == expect["static_dead_uncovered"]
        assert cnt["disconnected"] == expect["static_dead_disconnected"]
        # These survive the static checks; the saved UNSAT verdicts are replayed only with --sat.
        assert len(survivors) == expect["sat_unsat"]
        assert digest(survivors) == expect["sat_survivors_sha256"]
        all_open[target] = survivors
        print("static control", target, len(routes), dict(cnt), flush=True)
    return all_open


def replay_sat(survivors, solver="cadical195"):
    """Check the exact cover relaxation: no connectivity cuts were needed in the recorded replay."""
    import numpy as np
    from pysat.solvers import Solver
    sys.path.insert(0, str(ROOT / "experiments/sat_finish"))
    from satfin import clauses
    count = 0
    for target, routes in survivors.items():
        for route in routes:
            k = lay(route, 7)
            on = np.zeros(T.n_cycles, bool)
            on[k.cycles] = True
            hits = on[T.tc_cycles].sum(axis=1)
            hits[sorted(k.forbidden)] = 99
            hm = T.tc_cycles[hits <= 1]
            model = clauses(hm, on)
            if model is not None:
                with Solver(name=solver, bootstrap_with=model[0]) as sat:
                    # Only a completed UNSAT counts. This is the first SAT call, not a traversal cap.
                    assert sat.solve() is False, (target, route)
            count += 1
        print("UNSAT", target, len(routes), flush=True)
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sat", action="store_true")
    parser.add_argument("--solver", default="cadical195")
    args = parser.parse_args()
    survivors = verify(read_summary())
    if args.sat:
        assert replay_sat(survivors, args.solver) == 1262
    print("paired price-gap control verified")
