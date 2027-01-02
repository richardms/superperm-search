"""Check the score-20 balanced panels and transfer the wider repair."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import focus_gaps as coverage
from tail_audit import check_spelling
import two_regions as paired
import forced_core
import slim_core
import one_exchange
import middle_audit

# The 380 repaired mains have these 30 possible extra rings beyond EXAMPLE.
EXTRAS=one_exchange.EXTRAS|{161,203,214,215,281,353,689,692,693,695}
DIGEST='24061641afd4009d63f122ebdd6304406c0cdf04069d9c6e6eca131fbe36ad2d'


def additions(common,ways):
    # Adding any one of these five-ring sets to the main has the same
    # connectivity effect as using a six-ring loop at its sole contact.
    parts=[p-common for p in ways if len(p)==6 and len(p&common)==1]
    assert len(parts)==28 and len(set(parts))==28
    # Each part has a ring belonging to no other part. The union therefore
    # uniquely identifies the chosen subset, even if some parts conflict.
    assert all(p-set().union(*(q for q in parts if q!=p)) for p in parts)
    return parts


def count_unions(parts):
    """Multiply independent-set counts for the connected conflict components."""
    unseen=set(parts)
    total=1
    sizes=[]
    while unseen:
        group=[unseen.pop()]
        for part in group:
            neighbors={p for p in unseen if p&part}
            unseen-=neighbors
            group.extend(neighbors)
        choices=0
        for mask in range(1<<len(group)):
            chosen=[p for i,p in enumerate(group) if mask>>i&1]
            if len(set().union(*chosen))==5*len(chosen):
                choices+=1
        sizes.append((len(group),choices))
        total*=choices
    print('Conflict components',Counter(sizes))
    return total


def count_family():
    common=forced_core.prove()
    if common is None:
        return
    ways=coverage.available(coverage.read_rings(HERE))
    total=count_unions(additions(common,ways))
    assert total==23887872
    print('Distinct ring sets including the base',total)


def larger_groups(common):
    for i,block in enumerate(one_exchange.groups(common)):
        if i in (2,4):
            values=sorted(block)
            assert len(values)==31
            for part in (values[:7],values[7:15],values[15:]):
                yield frozenset(part)
        else:
            yield block


def exchanges():
    ring=coverage.read_rings(HERE)
    common=forced_core.footprint(forced_core.EXAMPLE,ring)
    outer=frozenset(range(720))-common-EXTRAS
    assert len(common)==491 and len(EXTRAS)==30 and len(outer)==199
    ways=coverage.available(ring)
    loops=[p for p in ways if len(p)==6]
    cycles=[p for p in ways if len(p)==30]
    graph=one_exchange.incidence(720,loops,cycles)
    blocks=list(larger_groups(common))
    assert len(blocks)==40 and frozenset.union(*blocks)==common
    nodes=0
    for block in blocks:
        if paired.stopped():
            return
        nodes+=one_exchange.reject(graph,common-block,outer)
    assert nodes==211851
    print('Rejected all',len(blocks),'groups in',nodes,'states')


SMALL='98010e7b1d5c391e8dee0bd790e5a96e88fc2be20f74e554fcbdc069b0f19761'
WIDE='300a7870bbd9ccdecddb6c8cd9516d27cbbdb793cb9bf2f65aa64a1a6116aa64'
COMBINED='d732f200a10120e740a0b3ee4e3db18099157a0425ff8cbfcf4cd748da968913'
OLD='5[213]4664666466636666[4132]5666'
NEW='6666[4321]666646646666[4321]6666'


def read_panel(cache):
    groups=paired.load()
    first,second,combined=sha256(),sha256(),sha256()
    selected={}
    totals=Counter()
    for p,q in zip(paired.cases('balanced',groups),paired.cases('deep-balanced',groups),strict=True):
        if p[0]==21480:
            break
        if paired.stopped():
            return
        raw,r=coverage.checked_row(cache,'balanced',p,groups)
        (first if p[0]<14320 else second).update(raw)
        if r['limited']:
            assert q[:-1]==p[:-1] and q[-1]>p[-1]
            raw,r=coverage.checked_row(cache,'deep-balanced',q,groups)
            totals['extended']+=1
        combined.update(raw)
        totals['cases']+=1
        for k in ('limited','pairs','cross','changed','passed'):
            totals[k]+=r[k]
        if r['gap']!=721:
            z=raw.decode().split()[-1]
            assert selected.setdefault(z,r['gap'])==r['gap']
            if r['gap']==5:
                totals['best']+=1
                totals['best_limited']+=r['limited']
    assert (first.hexdigest(),second.hexdigest(),combined.hexdigest())==(SMALL,WIDE,COMBINED)
    assert totals==dict(cases=21480,extended=7127,limited=1634,pairs=1337961,
                        cross=1209762,changed=1337961,passed=0,best=1570,best_limited=35)
    assert len(selected)==1475 and min(selected.values())==5
    return selected


def repair(z,ring):
    """Return None for a missing segment or ring collision after substitution."""
    if OLD not in z:
        return None
    assert z.count(OLD)==1
    prefix,suffix=z.split(OLD)
    assert re.fullmatch(r'(?:\d(?:\[\d+\])?)*',prefix)
    _,start=coverage.visit(prefix,'1234567')
    assert coverage.visit(OLD,start)[1]==coverage.visit(NEW,start)[1]
    path=prefix+NEW+suffix
    # Test each row before combining. A repeated entry also repeats its ring.
    entry='1234567'
    occupied=set()
    tokens=re.findall(r'\d(?:\[\d+\])?',path)
    assert ''.join(tokens)==path
    for row in tokens:
        entries,entry=coverage.visit(row,entry)
        for e in entries:
            if ring[e] in occupied:
                return None
            occupied.add(ring[e])
    return path


def audit(cache):
    selected=read_panel(cache)
    if selected is None:
        return
    ring=coverage.read_rings(HERE)
    ways=coverage.available(ring)
    common=forced_core.footprint(forced_core.EXAMPLE,ring)
    outside=set(range(720))-common-one_exchange.EXTRAS
    groups=list(one_exchange.groups(common))
    observed=Counter()
    graphs=Counter()
    hits=set()
    seen=set()
    for z,gap in sorted(selected.items()):
        if paired.stopped():
            return
        if OLD not in z:
            continue
        assert len(coverage.gaps(z,ring,ways))==gap
        new=repair(z,ring)
        if new is None:
            observed['collision']+=1
            continue
        if new in seen:
            observed['repeated']+=1
            continue
        seen.add(new)
        gaps,cycles=check_spelling(new,21,ring,ways)
        main=forced_core.footprint(new,ring)
        slim=slim_core.CONTACTS<=main and main.isdisjoint(forced_core.REQUIRED)
        single=len(main&outside)<=1 and any((common-main)<=block for block in groups)
        observed[gap,len(gaps),slim,single]+=1
        if not gaps:
            assert cycles==14
            hits.add(new)
            entries,_=coverage.visit(new,'1234567')
            allowed=frozenset(p for p,v in ways.items() if len(main&p)<=1
                              and any(entries.isdisjoint(w) for w in v))
            graphs[main,allowed]+=1
    assert observed=={
        'collision':242,(5,0,True,True):76,(6,0,False,False):130,
        (7,0,True,False):64,(8,0,False,False):110,(6,4,False,False):20,
        (7,4,False,False):144,(8,4,False,False):220,(10,5,False,False):2,
    }
    assert len(seen)==766 and len(hits)==380
    assert sha256(''.join(z+'\n' for z in sorted(hits)).encode()).hexdigest()==DIGEST
    mains={m for m,_ in graphs}
    assert len(mains)==len(graphs)==61
    assert frozenset.intersection(*mains)==common
    assert frozenset.union(*mains)==common|EXTRAS
    parts=additions(common,ways)
    used=set()
    depths=Counter()
    for (main,allowed),multiplicity in graphs.items():
        if paired.stopped():
            return
        chosen=[p for p in parts if p<=main-common]
        assert set().union(*chosen)==main-common and len(main-common)==5*len(chosen)
        used.update(chosen)
        loops=[p for p in allowed if len(p)==6]
        for cycle in allowed:
            if len(cycle)==30:
                depth,_=middle_audit.obstruction(main,cycle,loops)
                depths[depth]+=multiplicity
    assert len(used)==6 and depths=={0:4560,3:380,4:380}
    print('Verified',len(hits),'paths on',len(mains),'sets. Branch depths',dict(depths))
    return hits


if __name__=='__main__':
    import argparse
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--paths',type=Path,help='Check the balanced and deep-balanced cache')
    ap.add_argument('--exchanges',action='store_true',help='Check all 40 exchange groups')
    args=ap.parse_args()
    count_family()
    if args.paths and not paired.stopped():
        audit(args.paths)
    if args.exchanges and not paired.stopped():
        exchanges()
