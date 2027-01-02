"""Recheck the best score-22 paths after committing their two compulsory cycles."""
from collections import Counter
from hashlib import sha256
from itertools import islice
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import two_regions as trial
import focus_gaps as coverage
from tail_audit import check_spelling

DIGEST='07bfb66c5c1bbaaf783964fdc51c0a174408d7179d2a1a58a75f8f34eafdce8c'


def after_cycles(z,ring,ways):
    gaps,n=check_spelling(z,22,ring,ways)
    assert len(gaps)==18 and n==2
    entries,_=coverage.visit(z,'1234567')
    main={ring[e] for e in entries}
    available=[p for p,v in ways.items() if len(main & p)<=1 and
               any(entries.isdisjoint(w) for w in v)]
    parent=[720 if c in main else c for c in range(720)]
    remaining=set(range(720))-main
    for cycle in available:
        if len(cycle)!=30:
            continue
        roots={parent[c] for c in cycle}
        assert len(roots)==30
        label=min(roots)
        parent=[label if r in roots else r for r in parent]
        remaining.difference_update(cycle)
    for loop in available:
        if len(loop)==6 and len({parent[c] for c in loop})==6:
            remaining.difference_update(loop)
    assert set(gaps)<=remaining
    return gaps,len(remaining)


def audit(cache):
    groups=trial.load()
    ring=coverage.read_rings(HERE)
    ways=coverage.available(ring)
    h=sha256()
    best=set()
    counts=Counter()
    for p in islice(trial.cases('near',groups),10740,21480):
        if trial.stopped():
            return
        raw,row=coverage.checked_row(cache,'near',p,groups)
        h.update(raw)
        assert p[7]==1 and row['gap']>=18
        if row['gap']==18:
            assert not row['limited']
            z=raw.decode().split()[-1]
            best.add(z)
            counts[after_cycles(z,ring,ways)]+=1
    assert h.hexdigest()==DIGEST and len(best)==13
    assert len({g for g,_ in counts})==1
    assert {n:counts[g,n] for g,n in counts}=={26:1,28:12}
    print('Gaps after the compulsory pair',sorted((n,counts[g,n]) for g,n in counts))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    audit(Path(sys.argv[1]))
