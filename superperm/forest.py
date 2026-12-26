"""Exact answer to "can this route be finished with whole 2-cycles?" for n=6 and n=7 (needs numba).

Every 1-cycle off the route must be brought in by exactly one loop, which hangs from a 1-cycle already
reached. Always branch on the 1-cycle with the fewest loops left; refuse a loop that closes a cycle.
"dead" is a proof (the search ran to its end); "works" comes with loops that build a checked string.
"""
from __future__ import annotations

import numpy as np
from numba import njit

from .kernel import tables
from .routes import build_string, lay


@njit(cache=True)
def _search(oa,orr,ro,rn,onk,prio,cap,sol,NB):
    NR=onk.shape[0];no=oa.shape[0]
    cov=onk.copy();kill=np.zeros(no,np.int32);cn=np.zeros(NR,np.int32);par=np.full(NR,-1,np.int32);rem=0
    for r in range(NR):
        if not onk[r]: rem+=1;cn[r]=rn[r]
    D=rem//NB+2;sr=np.zeros(D,np.int32);si=np.zeros(D,np.int32);so=np.zeros(D,np.int32);dep=0;nodes=0;sel=True
    while True:
        if sel:
            if rem==0:
                for i in range(dep): sol[i]=so[i]
                return dep,nodes
            best=-1;bc=1<<30;bp=0
            for r in range(NR):
                if cov[r]: continue
                c=cn[r]
                if c<bc or (c==bc and prio[r]<bp):
                    best=r;bc=c;bp=prio[r]
                    if c==0: break
            sr[dep]=best;si[dep]=-1;sel=False
        r=sr[dep];found=-1;i=si[dep]+1
        while i<rn[r]:
            o=ro[r,i]
            if kill[o]==0:
                x=oa[o]
                while (not onk[x]) and cov[x]: x=par[x]
                ok=True
                if not onk[x]:
                    for b in range(NB):
                        if orr[o,b]==x: ok=False
                if ok: found=o;break
            i+=1
        si[dep]=i
        if found<0:
            dep-=1
            if dep<0: return -1,nodes
            o=so[dep]
            for b in range(NB-1,-1,-1):
                c=orr[o,b]
                for j in range(rn[c]):
                    o2=ro[c,j];kill[o2]-=1
                    if kill[o2]==0:
                        for b2 in range(NB): cn[orr[o2,b2]]+=1
                cov[c]=False;par[c]=-1
            rem+=NB;continue
        o=found;nodes+=1
        if nodes>cap: return -2,nodes
        for b in range(NB):
            c=orr[o,b];cov[c]=True;par[c]=oa[o]
            for j in range(rn[c]):
                o2=ro[c,j];kill[o2]+=1
                if kill[o2]==1:
                    for b2 in range(NB): cn[orr[o2,b2]]-=1
        rem-=NB;so[dep]=o;dep+=1;sel=True


def settle(text: str, n: int, start=0, cap: int = 10_000_000, seed: int = 0):
    """-> ("works", loops, nodes) / ("dead", None, nodes) / ("open", None, nodes) when the node cap is reached.
    A route that visits a 1-cycle twice is dead: `build_string` makes no string of it, whatever the loops."""
    k = lay(text, n, start)
    if k is None:
        return "dead", None, 0
    t = tables(n)
    nr, nb = t.n_cycles, n - 2
    on = np.zeros(nr, bool)
    on[k.cycles] = True
    if (nr - len(k.cycles)) % nb:
        return "dead", None, 0
    if on.all():
        return ("works", [], 0) if build_string(text, [], n, start) else ("dead", None, 0)
    hits = on[t.tc_cycles].sum(axis=1)
    hits[sorted(k.forbidden)] = 99
    use, hang, brings = [], [], []
    for q in np.flatnonzero(hits <= 1):
        members = [int(c) for c in t.tc_cycles[q]]
        for a in [c for c in members if on[c]] or members:
            use.append(int(q))
            hang.append(a)
            brings.append([c for c in members if c != a])
    if not use:
        return "dead", None, 0
    lists = [[] for _ in range(nr)]
    for o, row in enumerate(brings):
        for c in row:
            lists[c].append(o)
    rn = np.array([len(x) for x in lists], np.int32)
    ro = np.full((nr, rn.max()), -1, np.int32)
    rng = np.random.default_rng(seed)
    for c in range(nr):
        ro[c, :rn[c]] = rng.permutation(np.array(lists[c], np.int32))
    hang, brings = np.array(hang, np.int32), np.array(brings, np.int32)
    sol, total = np.zeros(nr, np.int32), 0
    for limit in [c for c in (3_000, 100_000) if c < cap] + [cap]:
        d, nodes = _search(hang, brings, ro, rn, on, rng.permutation(nr).astype(np.int32), limit, sol, nb)
        total += int(nodes)
        if d != -2:
            break
    if d == -2:
        return "open", None, total
    if d == -1:
        return "dead", None, total
    loops = sorted(use[o] for o in sol[:d])
    assert build_string(text, loops, n, start), text
    return "works", loops, total
