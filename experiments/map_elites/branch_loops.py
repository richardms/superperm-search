"""Count distinct ordinary extensions of the obstructed main through indirect loops."""
from collections import defaultdict
from functools import cache
from itertools import combinations
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import balanced_gaps as base


def components(parts):
    """Connected components of the intersection graph, including singletons."""
    unseen=set(parts)
    while unseen:
        group=[unseen.pop()]
        for p in group:
            neighbors={q for q in unseen if q&p}
            unseen-=neighbors
            group.extend(neighbors)
        yield group


def direct_options(parts):
    # Once the common main has been contracted, every direct loop adds
    # five rings. Distinct overlap components have disjoint supports.
    blocks=[]
    for group in components(parts):
        support=frozenset().union(*group)
        values={frozenset()}
        for p in group:
            values|={v|p for v in values if not v&p}
        blocks.append((support,values))
    return sorted(blocks,key=lambda b:(-len(b[0]),sorted(b[0])))


def forest(chosen):
    """Return one set per indirect component, or None for a cycle."""
    groups=[]
    for group in components(chosen):
        vertices=frozenset().union(*group)
        # In the incidence graph this component has 6k edges and
        # k + |vertices| nodes. A connected graph is a tree iff e=v-1.
        if len(vertices)!=5*len(group)+1:
            return None
        groups.append(vertices)
    return tuple(sorted(groups,key=sorted))


def buckets(support,indirect,limit):
    # No direct choice alters the outer rings. Distinct keys therefore
    # describe disjoint families, even across different loop counts.
    by_outer=defaultdict(set)
    for k in range(limit+1):
        for chosen in combinations(indirect,k):
            groups=forest(chosen)
            if groups is not None and all(g&support for g in groups):
                outer=frozenset().union(*groups)-support
                by_outer[outer].add(groups)
    return by_outer


def count_bucket(blocks,patterns,target=None):
    """Count distinct visible outcomes, merging all ways to make the same one."""
    required=[(1<<len(pattern))-1 for pattern in patterns]
    union=[frozenset().union(*pattern) for pattern in patterns]

    @cache
    def steps(i,j):
        support,options=blocks[i]
        added=support&union[j]
        result=[]
        for value in options:
            # Count where the original direct choices meet each
            # indirect component, before adding the latter's rings.
            output=value|added
            if target is not None and output!=support&target:
                continue
            touched=0
            for h,group in enumerate(patterns[j]):
                common=group&value
                if len(common)>1:
                    break
                if common:
                    touched|=1<<h
            else:
                result.append((output,touched))
        return result

    # A state is a possible forest pattern and the subset of its
    # components that already touched a chosen direct ring. Branch on
    # visible ring sets, not on witnesses for those sets.
    @cache
    def visit(i,states):
        if i==len(blocks):
            return int(any(mask==required[j] for j,mask in states))
        successors=defaultdict(set)
        for j,mask in states:
            for output,touched in steps(i,j):
                if not mask&touched:
                    successors[output].add((j,mask|touched))
        return sum(visit(i+1,frozenset(s)) for s in successors.values())

    result=visit(0,frozenset((j,0) for j in range(len(patterns))))
    steps.cache_clear()
    visit.cache_clear()
    return result


class Extensions:
    """Index of added ring sets beyond a fixed main for a bounded number of indirect loops."""
    def __init__(self,parts,indirect,limit):
        if not 0<=limit<=2:
            raise ValueError('Only limits 0 through 2 are supported')
        self.blocks=direct_options(parts)
        self.support=frozenset().union(*parts)
        self.by_outer=buckets(self.support,indirect,limit)

    def includes(self,extra):
        """Test a proposed set of added rings beyond the fixed main."""
        patterns=self.by_outer.get(extra-self.support)
        if not patterns:
            return False
        return bool(count_bucket(self.blocks,list(patterns),extra))

    def count(self):
        total=0
        for i,patterns in enumerate(self.by_outer.values()):
            if i%128==0 and base.paired.stopped():
                return
            total+=count_bucket(self.blocks,list(patterns))
        return total


def prove():
    common=base.forced_core.prove()
    if common is None:
        return
    ways=base.coverage.available(base.coverage.read_rings(HERE))
    parts=base.additions(common,ways)
    indirect=[p for p in ways if len(p)==6 and not p&common]
    assert len(indirect)==91
    expected=[(1,23887872),(78,554056704),(3018,7763654016)]
    for limit,reference in enumerate(expected):
        if base.paired.stopped():
            return
        ext=Extensions(parts,indirect,limit)
        total=ext.count()
        if total is None:
            return
        assert (len(ext.by_outer),total)==reference
        assert ext.includes(base.EXTRAS)
        print('Indirect limit',limit,'exterior sets',len(ext.by_outer),
              'distinct sets',total,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    prove()
