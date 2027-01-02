"""Check the second shared set from the earlier starts at score 20."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import forced_core as fc
import focus_gaps as g
import balanced_gaps as bal
import two_regions as trial
import one_exchange as one

EXAMPLE='6664666446666[4321]666646646666[4321]666646646666[4321]6666463666446666[4321]666646646666[4321]666646646666[4321]66664466646'
ADDITIONS=one.EXTRAS|{33,57,63,64,249,161,203,214,215,281}
GAPS=frozenset((311,353,692,693))


def candidates(common,ways):
    # Removing at most two contacts can free only pieces touching at most three.
    options=[(p&GAPS,p&common) for p in ways if p&GAPS and len(p&common)<=3]
    for k in range(3):
        for drop in combinations(sorted(common),k):
            left=set(GAPS)
            for targets,touches in options:
                if len(touches.difference(drop))<=1:
                    left-=targets
            if len(left)<=2:
                yield frozenset(drop),frozenset(left)


def propagate(common,outer,drop,added,ways):
    # Any still-unreachable outer ring must be part of the new main.
    # Adding more main rings can only reduce the set of admissible pieces.
    while True:
        main=(common-drop)|added
        missing=(outer-added)|drop
        for p in ways:
            if len(p&main)<=1:
                missing-=p
        if missing&drop or len(added)+len(missing)>2:
            return None
        if not missing:
            return added
        added=added|missing


def checks(common,ways):
    outer=frozenset(range(720))-common-ADDITIONS
    assert len(common)==491 and len(outer)==199 and GAPS<=outer
    assert not any(p&GAPS and len(p&common)<=1 for p in ways)
    graph=one.incidence(720,[p for p in ways if len(p)==6],
                       [p for p in ways if len(p)==30])
    counts=Counter()
    for drop,left in candidates(common,ways):
        if trial.stopped():
            return
        counts[len(drop)]+=1
        added=propagate(common,outer,drop,left,ways)
        if added is None:
            continue
        # Forget that dropped rings must stay off the main at this point.
        # That only makes the remaining test more permissive.
        yield graph,common-drop|added,outer-added,drop,added
    assert counts=={1:4,2:1957}


def prove():
    ring=g.read_rings(HERE)
    common=fc.footprint(EXAMPLE,ring)
    ways=g.available(ring)
    assert bal.check_spelling(EXAMPLE,21,ring,ways)==(tuple(sorted(GAPS)),14)
    states=Counter()
    panels=Counter()
    for graph,main,outer,drop,added in checks(common,ways):
        if trial.stopped():
            return
        key=len(drop),len(added)
        panels[key]+=1
        states[key]+=one.reject(graph,main,outer,limit=50000,allowance=2-len(added))
    if trial.stopped():
        return
    assert panels=={(1,1):2,(1,2):2,(2,0):8,(2,1):241,(2,2):232}
    assert states=={(1,1):1645,(1,2):176,(2,0):32042,(2,1):204455,(2,2):20642}
    print('Rejected panels and states',panels,states)
    return sum(states.values())


BASE='cc7abac123ffe7b244b5b13df72a9386ee9e99403e322e3b3488966d4e40027e'
COMBINED='43581b670811f9075f3bab531069476172bc136bbc7672239e2174ed8fb516ad'
REPAIRED='fa62a5703cd038b34d9e9d5f4269b65d30686892a205ac90661c75f863aae8f1'


def audit(cache):
    groups=trial.load()
    base,combined=sha256(),sha256()
    totals=Counter()
    saved={}
    for p,q in zip(trial.cases('early',groups),trial.cases('deep-early',groups),strict=True):
        if trial.stopped():
            return
        raw,row=g.checked_row(cache,'early',p,groups)
        base.update(raw)
        if row['limited']:
            assert p[:-1]==q[:-1] and p[-1]<q[-1]
            raw,row=g.checked_row(cache,'deep-early',q,groups)
            totals['extended']+=1
        combined.update(raw)
        assert not row['limited'] and not row['passed']
        totals['cases']+=1
        for key in ('pairs','changed','cross'):
            totals[key]+=row[key]
        if row['gap']!=721:
            z=raw.decode().split()[-1]
            assert saved.setdefault(z,row['gap'])==row['gap']
            totals['best']+=row['gap']==6
    assert (base.hexdigest(),combined.hexdigest())==(BASE,COMBINED)
    assert totals==dict(cases=17005,extended=191,pairs=62319,changed=62319,cross=51477,best=120)
    assert len(saved)==875 and min(saved.values())==6
    ring=g.read_rings(HERE)
    ways=g.available(ring)
    repaired=set()
    original=Counter()
    mains=set()
    for z,gap in sorted(saved.items()):
        if trial.stopped():
            return
        if gap==6:
            assert bal.check_spelling(z,20,ring,ways)[0]==(460,477,672,677,691,693)
            assert bal.OLD in z
        if bal.OLD not in z:
            continue
        assert len(g.gaps(z,ring,ways))==gap
        original[gap]+=1
        path=bal.repair(z,ring)
        assert path is not None
        assert bal.check_spelling(path,21,ring,ways)==(tuple(sorted(GAPS)),14)
        cuts=g.release_windows(path,ring,ways,GAPS)
        (i,j),(a,b)=cuts
        assert (j,a,b)==(i+1,i+1,i+2)
        rows=re.findall(r'\d(?:\[\d+\])?',path)
        assert ''.join(rows[i:b])=='46' and g.visit(''.join(rows[:i]),'1234567')[1]=='3214567'
        repaired.add(path)
        mains.add(fc.footprint(path,ring))
    assert original=={6:28,7:177,8:220}
    assert len(repaired)==425 and len(mains)==61
    assert sha256(''.join(q+'\n' for q in sorted(repaired)).encode()).hexdigest()==REPAIRED
    common=fc.footprint(EXAMPLE,ring)
    assert common==frozenset.intersection(*mains)
    assert common|ADDITIONS==frozenset.union(*mains)
    print('Confirmed all 425 repaired paths and 61 ring sets')
    return repaired


if __name__=='__main__':
    import argparse
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--paths',type=Path,help='Paired replay directory with early and deep-early rows')
    args=parser.parse_args()
    if args.paths is None or audit(args.paths) is not None:
        prove()
