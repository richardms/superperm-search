"""Check the shorter substitutions in the score-20 budget transfer panel."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import focus_gaps as g
import two_regions as trial
import balanced_gaps as bal
import contact_core as cc
import forced_core as fc
import middle_audit as ma
from itertools import product

REPAIRS=(('4[312]4664666466636666[4132]5666','4'+bal.NEW),
         ('5[213]4664666466636666[4312]666',bal.NEW))


def repair(z,ring,old,new):
    """Reject collisions anywhere on the main, including the unchanged rows."""
    if old not in z:
        return None
    assert z.count(old)==1
    before,after=z.split(old)
    assert re.fullmatch(r'(?:\d(?:\[\d+\])?)*',before)
    start=g.visit(before,'1234567')[1]
    a,end=g.visit(old,start)
    b,finish=g.visit(new,start)
    assert end==finish and len(b)==len(a)+6
    q=before+new+after
    rows=re.findall(r'\d(?:\[\d+\])?',q)
    assert ''.join(rows)==q
    entry='1234567'
    occupied=set()
    for row in rows:
        entries,entry=g.visit(row,entry)
        for e in entries:
            if ring[e] in occupied:
                return None
            occupied.add(ring[e])
    return q


OUTER=('3[213]65[213]4','3[213]66[132]3','3[213]6[312]4','44',
       '4[132]55[213]4','4[132]56[132]3','4[132]5[312]4',
       '4[312]55[312]4','4[312]5[213]4','4[312]6[132]3')
FIXED='6666[4321]666646646666[4321]666646646666[4321]6666'


def splices():
    """All four independently selected fragments, in traversal order."""
    for a,b,c,d in product(OUTER,('3[213]6[312]','4'),('65[213]4','66[132]3','6[312]4'),OUTER):
        yield '6664666'+a+FIXED+b+'46663[312]'+c+FIXED+d+'66646'


def check_family(ring,ways):
    common=fc.footprint(fc.EXAMPLE,ring)
    parts=[p for p in bal.additions(common,ways) if p<=bal.EXTRAS]
    assert len(parts)==6 and frozenset.union(*parts)==bal.EXTRAS
    targets={common.union(*(p for p,keep in zip(parts,mask) if keep))
             for mask in product((False,True),repeat=6)}
    paths=set(splices())
    assert len(paths)==600 and len(targets)==64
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
    assert {main for main,_ in graphs}==targets and len(graphs)==64
    depths=Counter()
    for main,allowed in graphs:
        if trial.stopped():
            return
        loops=[p for p in allowed if len(p)==6]
        for cycle in allowed:
            if len(cycle)==30:
                depth,_=ma.obstruction(main,cycle,loops)
                depths[depth]+=1
    assert depths=={0:768,3:64,4:64}
    print('Verified',len(paths),'paths on',len(graphs),'graphs, rejected cycles by depth',dict(depths))
    return paths


def audit(cache,paths,ring,ways):
    groups=trial.load()
    base,combined=sha256(),sha256()
    totals=Counter()
    saved={}
    for p,q in zip(trial.cases('units20',groups),trial.cases('deep-units20',groups),strict=True):
        if p[0]>=10740:
            break
        if trial.stopped():
            return
        raw,row=g.checked_row(cache,'units20',p,groups)
        base.update(raw)
        if p[0]<3580 and row['limited']:
            assert p[:-1]==q[:-1] and p[-1]<q[-1]
            raw,row=g.checked_row(cache,'deep-units20',q,groups)
            totals['extended']+=1
        combined.update(raw)
        totals['cases']+=1
        for key in ('pairs','changed','cross','passed','limited'):
            totals[key]+=row[key]
        if row['gap']!=721:
            z=raw.decode().split()[-1]
            assert saved.setdefault(z,row['gap'])==row['gap']
            if row['gap']==4:
                totals['best']+=1
                assert not row['limited']
    assert base.hexdigest()=='5b9388045ab14e61efe5d07bf2abeffb0a07c8d74324d37c2c508df4ba9eaa56'
    assert combined.hexdigest()=='9fbf3c4af21f582cd13f3572b2bd99d6dc732559add5dbb938fd7b76dee42cbd'
    assert totals==dict(cases=10740,extended=1521,pairs=256604,changed=256604,
                        cross=192073,passed=0,limited=3373,best=71)
    assert len(saved)==2568 and min(saved.values())==4
    seen=Counter()
    hits,misses=set(),set()
    for z,gap in sorted(saved.items()):
        if trial.stopped():
            return
        assert bal.OLD not in z
        for i,(old,new) in enumerate(REPAIRS):
            if old not in z:
                continue
            seen[i]+=1
            missing,_=bal.check_spelling(z,20,ring,ways)
            assert len(missing)==gap
            q=repair(z,ring,old,new)
            if q is None:
                continue
            if i==0:
                assert bal.check_spelling(q,21,ring,ways)==(tuple(sorted(cc.GAPS)),14)
                misses.add(q)
            else:
                assert q in paths
                hits.add(q)
                if gap==4:
                    assert missing==(59,460,477,672)
                    seen['best']+=1
    assert seen=={0:126,1:610,'best':28}
    assert sum(gap==4 for gap in saved.values())==28
    assert len(misses)==48 and len(hits)==206
    assert sha256(''.join(q+'\n' for q in sorted(hits|misses)).encode()).hexdigest()==(
        '003a12eb52a60cbd3dc192d1b40b21b52c9720a45179b73d148faae2d8376fe5')
    print('Verified 254 repairs, including 206 with individual coverage')
    return hits


if __name__=='__main__':
    import argparse
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--paths',type=Path,help='Paired replay directory for the left transfer')
    parser.add_argument('--compare',type=Path,help='Replay directory for the balanced comparison')
    args=parser.parse_args()
    ring=g.read_rings(HERE)
    ways=g.available(ring)
    family=check_family(ring,ways)
    if family is not None:
        hits=audit(args.paths,family,ring,ways) if args.paths else None
        if args.compare and not trial.stopped():
            earlier=bal.audit(args.compare)
            if earlier is not None:
                assert earlier<=family
                if hits is not None:
                    assert len(hits-earlier)==2
                    assert len({fc.footprint(q,ring) for q in hits|earlier})==62
                print('All 380 earlier paths occur among the 600')
