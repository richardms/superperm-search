"""Independently verify the interval repairs and their ordinary closing obstruction."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import focus_gaps as coverage
import tail_repair as trial
from tail_audit import check_spelling

DIGESTS={
    66:'a70e21784f131f6f9cc89dec7e8adfd3cde81dbb66fad357c22f35182279d066',
    63:'337f621b68e09f68c2ac03658f35d546115f1cf62fbf9b18cd39c66ab668bb78',
    60:'adff46c82a8d571e9770ab1f3cefe3aea0555f010ce3c6f2ce51e26959c09f4d',
    57:'930312c116b581bb21e4105057ea2f15a0707a909489550dc66bfe390cd39593',
}


def obstruction(main,cycle,loops):
    """Reject a cycle only after eliminating every way to connect the components."""
    def merge(parent,piece):
        roots={parent[c] for c in piece}
        assert len(roots)==len(piece)
        label=min(roots)
        return [label if x in roots else x for x in parent]

    def check(parent,depth):
        nonlocal nodes
        nodes+=1
        if nodes>20000:
            raise RuntimeError('Unresolved branch limit')
        if len(set(parent))==1:
            raise RuntimeError('Inspect connected forest')
        options={r:[] for r in parent}
        for loop in loops:
            touched={parent[c] for c in loop}
            if len(touched)==6:
                for r in touched:
                    options[r].append(loop)
        # Every component must be joined by a loop incident to it.
        # A loop meeting one component twice cannot be part of a tree.
        # Branches may overlap, which does not affect a negative result.
        x=min(options,key=lambda r:(len(options[r]),r))
        if not options[x]:
            return depth
        return max(check(merge(parent,p),depth+(len(options[x])>1)) for p in options[x])

    nodes=0
    parent=merge(list(range(720)),main)
    depth=check(merge(parent,cycle),0)
    return depth,nodes


def check_pass(z,ring,ways):
    missing,whole=check_spelling(z,21,ring,ways)
    assert not missing and whole==14
    entries,_=coverage.visit(z,'1234567')
    main={ring[e] for e in entries}
    pieces=[p for p,readings in ways.items() if len(main & p)<=1 and
            any(entries.isdisjoint(w) for w in readings)]
    loops=[p for p in pieces if len(p)==6]
    cycles=[p for p in pieces if len(p)==30]
    assert len(cycles)==14 and (720-len(main)-29)%5==0
    # This relaxed test ignores reading conflicts between added pieces.
    # If even this cannot connect the rings, no ordinary closure exists.
    depths=Counter(obstruction(main,c,loops)[0] for c in cycles)
    assert depths=={0:12,3:1,4:1}
    return depths


def check_shortest(raw,ring,ways):
    repaired=set()
    for line in raw.decode().splitlines():
        _,z=line.split()
        rows=re.findall(r'\d(?:\[\d+\])?',z)
        assert ''.join(rows[66:81])=='64666466636666[4132]5'
        middle='64666466636666[4312]'
        prefix=''.join(rows[:66])
        _,start=coverage.visit(prefix,'1234567')
        entries,end=coverage.visit(middle,start)
        assert (start,end,len(entries))==('2415736','2435167',77)
        new=prefix+middle+''.join(rows[81:])
        gaps,whole=check_spelling(new,20,ring,ways)
        assert gaps==(59,460,477,672) and whole==0
        repaired.add(new)
    assert len(repaired)==9
    return repaired


def audit(cache):
    raw=trial.MIDDLE.read_bytes()
    assert sha256(raw).hexdigest()==trial.MIDDLE_HASH
    ring=coverage.read_rings(HERE)
    ways=coverage.available(ring)
    repaired=check_shortest(raw,ring,ways)
    counts=Counter()
    for start,(_,lo,hi) in trial.WINDOWS.items():
        h=sha256()
        folder=cache/f'middle-{start}'
        totals=Counter()
        paths=set()
        for d in (0,1,2):
            for b in range(lo,hi+1):
                if trial.stopped():
                    return
                path=folder/f'{b}_{d}.json'
                if path.with_suffix('.pending').exists():
                    raise RuntimeError(f'Inspect partial receipt for {path}')
                data=json.loads(path.read_bytes())
                assert (data['budget'],data['delta'],data['inputs'])==(b,d,trial.MIDDLE_HASH)
                out=data['output']
                assert sha256(out.encode()).hexdigest()==data['digest']
                h.update(out.encode())
                f=list(map(int,trial.validate(out,b,d,middle=start)))
                totals.update(dict(zip(('matches','legal','controls','unique','passes'),f[5:10])))
                if f[-1]!=721:
                    z=out.split()[-1]
                    gaps,_=check_spelling(z,20+d,ring,ways)
                    assert len(gaps)==f[-1]
                    if (start,b,d)==(66,15,0):
                        assert z in repaired and f[5:10]==[1,9,0,9,0]
                for line in out.splitlines()[:-1]:
                    tag,score,left,z=line.split()
                    assert tag=='P' and score=='21' and d==1 and int(left)>0
                    assert z not in paths
                    paths.add(z)
        assert h.hexdigest()==DIGESTS[start]
        assert len(paths)==(0 if start==66 else 9)
        counts.update(paths)
        print(start,dict(totals))
    assert len(counts)==9 and set(counts.values())=={3}
    depths=Counter()
    for z in sorted(counts):
        if trial.stopped():
            return
        depths.update(check_pass(z,ring,ways))
    print('Verified',len(counts),'distinct paths. Branch depths',dict(depths))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    audit(Path(sys.argv[1]))
