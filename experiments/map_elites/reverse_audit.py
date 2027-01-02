"""Reconstruct the second individually covered family from reverse transfers."""
from collections import Counter
from hashlib import sha256
from itertools import islice, product
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import balanced_gaps as bal
import focus_gaps as g
import forced_core as fc
import middle_audit as ma
import one_exchange as one
import two_regions as trial
import unit_repairs as u

OLD='2666466366646636662'
NEW='66[4321]666646646666[4321]66'
GAPS=(169,172,186,228,290,291,310,352,369,487,490,500,578,661)
INNER=('4[312]6[312]3666','3[213]66[312]3666')
EXTRAS=bal.EXTRAS|{33,57,63,64,249}


def repair(z):
    assert z.count(OLD)==1
    before,after=z.split(OLD)
    assert re.fullmatch(r'(?:\d(?:\[\d+\])?)*',before)
    start=g.visit(before,'1234567')[1]
    assert start=='1352467'
    for block,n in ((OLD,96),(NEW,92)):
        entries,end=g.visit(block,start)
        assert len(entries)==n and end=='4351267'
    return before+NEW+after


def splices():
    for a,b,c,d in product(u.OUTER,INNER,u.OUTER,u.OUTER):
        yield '6664666'+a+u.FIXED+b+c+u.FIXED+d+'66646'


def check_family(ring,ways):
    paths=set(splices())
    assert len(paths)==2000 and paths.isdisjoint(u.splices())
    graphs=set()
    for q in sorted(paths):
        if trial.stopped():
            return
        assert bal.check_spelling(q,21,ring,ways)==((),14)
        entries,end=g.visit(q,'1234567')
        assert end=='1345267'
        main=frozenset(ring[e] for e in entries)
        allowed=frozenset(p for p,v in ways.items() if len(main&p)<=1
                          and any(entries.isdisjoint(w) for w in v))
        graphs.add((main,allowed))
    mains={m for m,_ in graphs}
    common=frozenset.intersection(*mains)
    union=frozenset.union(*mains)
    assert len(mains)==len(graphs)==128 and len(common)==491 and len(union)==526
    assert len(common & fc.footprint(fc.EXAMPLE,ring))==462
    assert union-common==EXTRAS
    parts=[p-common for p in ways if len(p)==6 and len(common&p)==1 and p<=union]
    assert len(parts)==7 and frozenset.union(*parts)==EXTRAS
    assert {common.union(*(p for p,keep in zip(parts,mask) if keep))
            for mask in product((False,True),repeat=7)}==mains
    depths=Counter()
    for main,allowed in graphs:
        if trial.stopped():
            return
        loops=[p for p in allowed if len(p)==6]
        for cycle in allowed:
            if len(cycle)==30:
                depth,_=ma.obstruction(main,cycle,loops)
                depths[depth]+=1
    assert depths=={0:1536,6:128,7:128}
    print('Verified',len(paths),'paths on',len(graphs),'graphs, rejected cycles by depth',dict(depths))
    return paths,common


def audit(cache,paths,ring,ways):
    groups=trial.load()
    h=sha256()
    totals=Counter()
    saved={}
    for p in islice(trial.cases('units20',groups),10740,21480):
        if trial.stopped():
            return
        raw,row=g.checked_row(cache,'units20',p,groups)
        h.update(raw)
        for key in ('limited','pairs','cross','changed','passed'):
            totals[key]+=row[key]
        if row['gap']!=721:
            z=raw.decode().split()[-1]
            assert saved.setdefault(z,row['gap'])==row['gap']
            if row['gap']==14:
                totals['best']+=1
                totals['limited_best']+=row['limited']
    assert h.hexdigest()=='37eb6d55e72bb27a8b49020ba65d5e88064ddd08c8c82a980a76526eadf28c7f'
    assert totals==dict(limited=7095,pairs=43165,cross=37030,changed=43165,passed=0,best=176,limited_best=10)
    assert len(saved)==1828 and min(saved.values())==14
    earlier=set(u.splices())
    loops={p:v for p,v in ways.items() if len(p)==6}
    counts=Counter()
    seen=set()
    for z,gap in sorted(saved.items()):
        if trial.stopped():
            return
        if gap==14:
            assert OLD in z and bal.check_spelling(z,20,ring,ways)==(GAPS,0)
            (a,b),=g.release_windows(z,ring,loops,GAPS)
            rows=re.findall(r'\d(?:\[\d+\])?',z)
            assert ''.join(rows[a:b])==OLD[1:-1]
        if OLD not in z:
            continue
        q=repair(z)
        missing,cycles=bal.check_spelling(q,21,ring,ways)
        counts[gap,len(missing),cycles,q in earlier,q in paths]+=1
        seen.add(q)
    assert len(seen)==870
    assert counts=={(14,0,14,True,False):146,
                    (15,0,14,False,True):120,(16,0,14,False,True):282,
                    (17,6,13,False,False):81,(18,7,13,False,False):87,
                    (21,7,13,False,False):154}
    print('Confirmed all 870 repairs and the shortest release intervals')
    return seen


def exchanges(common,ways):
    """A limit on a group forces subdivision. A limit on a singleton fails."""
    outer=frozenset(range(720))-common-EXTRAS
    assert len(common)==491 and len(outer)==194
    graph=one.incidence(720,[p for p in ways if len(p)==6],[p for p in ways if len(p)==30])
    blocks=[]

    def check(block):
        if trial.stopped():
            return
        limit=80000 if len(block)==1 else 12000
        try:
            nodes=one.reject(graph,common-frozenset(block),outer,limit=limit,allowance=1)
        except RuntimeError as e:
            if len(block)==1 or str(e) not in ('Unresolved branch limit','Relaxed solution'):
                raise
            mid=len(block)//2
            check(block[:mid])
            check(block[mid:])
        else:
            blocks.append((block,nodes))

    for j in range(16):
        check(sorted(common)[j::16])
    if trial.stopped():
        return
    assert sorted(r for block,_ in blocks for r in block)==sorted(common)
    visits=sum(n for _,n in blocks)
    print('Rejected',len(blocks),'groups in',visits,'final states')
    return len(blocks),visits


if __name__=='__main__':
    import argparse
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--paths',type=Path,help='Paired replay directory for the reverse transfer')
    parser.add_argument('--exchanges',action='store_true',help='Check all one-ring exchange groups')
    args=parser.parse_args()
    ring=g.read_rings(HERE)
    ways=g.available(ring)
    result=check_family(ring,ways)
    if result is not None:
        paths,common=result
        if args.paths:
            audit(args.paths,paths,ring,ways)
        if args.exchanges and not trial.stopped():
            exchanges(common,ways)
