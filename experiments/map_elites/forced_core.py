"""A necessary ring condition for ordinary score-21 closure."""
from collections import Counter
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import focus_gaps as coverage
from tail_audit import check_spelling
from two_regions import stopped

# Only the ring set of this example is fixed. Its entries need not be used.
EXAMPLE='6664666446666[4321]666646646666[4321]666646646666[4321]6666446663[312]6[312]46666[4321]666646646666[4321]666646646666[4321]66664466646'
REQUIRED=frozenset({
    59,71,113,141,150,151,154,164,214,224,288,293,300,304,306,307,310,311,
    334,348,349,352,358,360,361,362,363,364,365,372,373,381,382,410,411,
    424,432,433,448,450,451,454,455,460,513,550,552,553,592,594,632,660,
    661,664,670,672,685,712,
})


def footprint(z,ring):
    entries,_=coverage.visit(z,'1234567')
    labels=frozenset(ring[e] for e in entries)
    assert len(labels)==len(entries)
    return labels


def obstruction(common,missing,cycle,loops):
    """Relax connectivity to the required rings. Fail loudly on any surviving branch."""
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
        # An optional vertex might be on the actual main. Stop requiring
        # a component as soon as it touches ANY vertex outside missing.
        required={parent[c] for c in missing}-{parent[c] for c in optional}
        if not required:
            raise RuntimeError('Relaxed solution')
        options={r:[] for r in required}
        for loop in loops:
            touched={parent[c] for c in loop}
            if len(touched)==6:
                for r in touched & required:
                    options[r].append(loop)
        x=min(options,key=lambda r:(len(options[r]),r))
        if not options[x]:
            return depth
        # In a tree the remaining pieces can be added in any order.
        # Some loop must touch x. Branches need not be disjoint.
        return max(check(merge(parent,p),depth+(len(options[x])>1)) for p in options[x])

    nodes=0
    optional=set(range(720))-missing
    parent=merge(list(range(720)),common)
    depth=check(merge(parent,cycle),0)
    return depth,nodes


def prove():
    ring=coverage.read_rings(HERE)
    ways=coverage.available(ring)
    common=footprint(EXAMPLE,ring)
    assert len(common)==491 and len(REQUIRED)==58
    assert REQUIRED.isdisjoint(common) and REQUIRED<=set(range(720))
    assert check_spelling(EXAMPLE,21,ring,ways)==((),14)
    # Ignore all entry conflicts and any main rings beyond the fixed 491.
    pool=[p for p in ways if len(common & p)<=1]
    loops=[p for p in pool if len(p)==6]
    cycles=[p for p in pool if len(p)==30]
    assert (len(loops),len(cycles))==(119,14)
    visits=0
    depths=Counter()
    for cycle in cycles:
        if stopped():
            return None
        d,n=obstruction(common,REQUIRED,cycle,loops)
        depths[d]+=1
        visits+=n
    assert depths=={0:10,3:1,5:1,6:2} and visits==294
    print('Rejected all',len(cycles),'cycles in',visits,'states')
    return common


def check_paths(paths,common):
    ring=coverage.read_rings(HERE)
    mains={footprint(z,ring) for z in paths}
    assert EXAMPLE in paths and len(paths)==76 and len(mains)==15
    assert frozenset.intersection(*mains)==common
    assert all(REQUIRED.isdisjoint(main) for main in mains)
    print('Condition verified for all',len(paths),'paths')


if __name__=='__main__':
    import argparse
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--paths',type=Path,help='Check the 76 paths using the near cache')
    args=parser.parse_args()
    common=prove()
    if common is not None and args.paths:
        import middle_extended
        paths=middle_extended.audit(args.paths)
        if paths is not None:
            check_paths(paths,common)
