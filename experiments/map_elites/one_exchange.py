"""A one-ring exchange cannot fix the 76 ordinary score-21 closures."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import forced_core as fc

# The union of the 15 main sets is their intersection plus these 20.
EXTRAS=frozenset({19,22,23,29,32,43,56,61,62,97,100,101,159,201,208,209,245,248,259,279})
# Split the sorted intersection into 16 columns by index modulo 16.
# Within each column the following consecutive groups can be freed together.
WIDTHS=((31,),)*7+((15,8,2,1,1,4),(31,),(3,1,1,2,8,16),
                    (7,1,1,2,4,16),(7,1,1,2,4,15))+((30,),)*4


def groups(common):
    assert len(WIDTHS)==16
    for i,widths in enumerate(WIDTHS):
        column=sorted(common)[i::16]
        assert sum(widths)==len(column)
        pos=0
        for width in widths:
            yield frozenset(column[pos:pos+width])
            pos+=width


def incidence(size,loops,cycles):
    # One bit per piece. After a merge, pieces touching both components
    # must be removed permanently, since they would form a cycle.
    masks=[0]*size
    for i,p in enumerate([*loops,*cycles]):
        for u in p:
            masks[u]|=1<<i
    return masks,(1<<len(loops))-1,(1<<(len(loops)+len(cycles)))-1


def reject(graph,core,outer,limit=25000,allowance=1):
    """Allow a bounded number of outer main rings and any unassigned main rings."""
    assert allowance in (0,1,2)
    masks,loops,pool=graph
    assert core and not core & outer and core|outer<=set(range(len(masks)))
    root=0
    for u in core:
        pool&=~(root&masks[u])
        root|=masks[u]
    required=[masks[u] for u in sorted(outer)]
    optional=[m for u,m in enumerate(masks) if u not in core and u not in outer]
    nodes=0

    def search(main,need,other,live,credit,first=False):
        nonlocal nodes
        nodes+=1
        if nodes>limit:
            raise RuntimeError('Unresolved branch limit')
        if not need:
            raise RuntimeError('Relaxed solution')
        if first:
            # Precisely one whole cycle must be present. Try each first.
            candidates=live & ~loops
        else:
            j=min(range(len(need)),key=lambda i:(need[i]&live).bit_count())
            candidates=need[j]&live
            if credit:
                # This component might contain an allowed outer main
                # ring. Contract it to the main without adding a loop.
                m=need[j]
                search(main|m,need[:j]+need[j+1:],other,live&~(main&m),credit-1)
        while candidates:
            edge=candidates & -candidates
            candidates-=edge
            # Contract every component touched by this piece. Each meets
            # it exactly once, since all double contacts were removed.
            touched=[]
            pending=[]
            rest=[]
            for m in need:
                (touched if m&edge else pending).append(m)
            for m in other:
                (touched if m&edge else rest).append(m)
            hits_main=bool(main&edge)
            if hits_main:
                touched.append(main)
            joined=0
            allowed=live&loops
            for m in touched:
                allowed&=~(joined&m)
                joined|=m
            if hits_main:
                new_main=joined
            else:
                new_main=main
                # A component touching even one optional ring need
                # never be joined to the main in this relaxation.
                (pending if len(rest)==len(other) else rest).append(joined)
            search(new_main,pending,rest,allowed,credit)

    search(root,required,optional,pool,allowance,True)
    return nodes


def verify_family(paths,ring,common):
    mains={fc.footprint(z,ring) for z in paths}
    assert len(paths)==76 and len(mains)==15
    assert frozenset.intersection(*mains)==common
    assert frozenset.union(*mains)==common|EXTRAS


def prove(cache=None):
    ring=fc.coverage.read_rings(HERE)
    common=fc.footprint(fc.EXAMPLE,ring)
    assert len(common)==491 and not common&EXTRAS and len(EXTRAS)==20
    outer=frozenset(range(720))-common-EXTRAS
    assert len(outer)==209
    if cache is not None:
        import middle_extended
        paths=middle_extended.audit(cache)
        if paths is None:
            return
        verify_family(paths,ring,common)
    ways=fc.coverage.available(ring)
    loops=[p for p in ways if len(p)==6]
    cycles=[p for p in ways if len(p)==30]
    assert (len(loops),len(cycles))==(840,504)
    graph=incidence(720,loops,cycles)
    blocks=list(groups(common))
    assert len(blocks)==36 and frozenset.union(*blocks)==common
    nodes=0
    for block in blocks:
        if fc.stopped():
            return
        nodes+=reject(graph,common-block,outer)
    print('Rejected all',len(blocks),'groups in',nodes,'states')
    return nodes


if __name__=='__main__':
    import argparse
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--paths',type=Path,help='Verify the intersection and union from the near cache')
    prove(parser.parse_args().paths)
