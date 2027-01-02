"""Check the five blocked rings shared by repairs of wider score-20 intervals."""
from collections import Counter, defaultdict
from itertools import combinations, combinations_with_replacement
from pathlib import Path
from hashlib import sha256
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import focus_gaps as g
import forced_core as fc
import one_exchange as one
import two_regions as trial
import balanced_gaps as bal
from tail_audit import check_spelling

# One representative per observed main ring set.
PATHS=(
'66646663[213]65[213]46666[4321]666646646666[4321]66664663646666[4321]666646663[213]6[312]46666[4321]666646646666[4321]666646646666[4321]66663[213]65[213]466646',
'6664666446666[4321]666646646666[4321]66664663646666[4321]666646663[213]65[213]46666[4321]666646646666[4321]666646646666[4321]66663[213]6[312]466646',
'66646663[213]6[312]46666[4321]666646646666[4321]66664663646666[4321]666646664[312]5[213]46666[4321]666646646666[4321]666646646666[4321]66663[213]6[312]466646',
'66646664[132]5[312]46666[4321]666646646666[4321]66664663646666[4321]666646664[132]5[312]46666[4321]666646646666[4321]666646646666[4321]66663[213]6[312]466646')

GAPS=frozenset((329,335,692,693,695))


def bounds(ring,ways):
    mains={fc.footprint(q,ring) for q in PATHS}
    assert len(mains)==4
    for i,z in enumerate(PATHS):
        missing,whole=check_spelling(z,21,ring,ways)
        assert whole==12 and set(missing)==(GAPS|{287} if i==0 else GAPS)
    common=frozenset.intersection(*mains)
    union=frozenset.union(*mains)
    outer=frozenset(range(720))-union
    assert len(common)==496 and len(outer)==199
    missing=set(outer)
    for p in ways:
        if len(p&common)<=1:
            missing-=p
    assert missing==GAPS
    return common,outer


def panels(common,ways):
    # A piece with five or more contacts cannot cover a gap after three
    # deletions. All contacts relevant to this first test lie in critical.
    choices=[(p&common,p&GAPS) for p in ways if p&GAPS and len(p&common)<=4]
    critical=frozenset.union(*(touch for touch,_ in choices))
    assert len(choices)==17 and len(critical)==50
    survivors=defaultdict(list)
    counts=Counter()
    for k in range(4):
        for removed in combinations(sorted(critical),k):
            left=GAPS
            for touch,targets in choices:
                if len(touch.difference(removed))<=1:
                    left=left-targets
            if len(left)<=3:
                counts[k,len(left)]+=1
                survivors[k,tuple(sorted(left))].append(frozenset(removed))
    assert counts=={(1,3):2,(2,2):15,(2,3):103,(3,1):42,(3,2):686,(3,3):2582}
    remaining=sorted(common-critical)
    for (k,forced),options in sorted(survivors.items(),reverse=True):
        columns=24 if k==1 else 12
        parts=[frozenset(remaining[i::columns]) for i in range(columns)]
        # Repeated columns include removals in the same column. Treat every
        # ring in the selected columns as optional, including when fewer
        # than 3-k further rings actually disappear.
        for blocks in combinations_with_replacement(parts,3-k):
            yield frozenset(forced),options,blocks


def graph_for(ways):
    return one.incidence(720,[p for p in ways if len(p)==6],[p for p in ways if len(p)==30])


def check_panel(graph,common,outer,panel,final=None):
    forced,options,blocks=panel
    drop=frozenset.union(*options,*blocks)
    # Even the surviving cases require at least one outside contact.
    assert 1<=len(forced)<=3 and forced<=outer
    try:
        states=one.reject(graph,(common-drop)|forced,outer-forced,
                          allowance=3-len(forced),limit=25000)
    except RuntimeError as exc:
        # An inconclusive relaxation proves nothing. In that case try
        # smaller groups, keeping both halves, or fail on a singleton.
        if str(exc) not in ('Relaxed solution','Unresolved branch limit'):
            raise
        sizes=[len(options)]+[len(block) for block in blocks]
        j=max(range(len(sizes)),key=sizes.__getitem__)
        if sizes[j]<2:
            raise
        half=sizes[j]//2
        parts=[options,*[sorted(block) for block in blocks]]
        def split(half_part):
            changed=parts[:j]+[half_part]+parts[j+1:]
            return forced,changed[0],tuple(map(frozenset,changed[1:]))
        left=check_panel(graph,common,outer,split(parts[j][:half]),final)
        right=check_panel(graph,common,outer,split(parts[j][half:]),final)
        return left[0]+right[0],left[1]+right[1]
    if final is not None:
        final.append(((common-drop)|forced,outer-forced,3-len(forced)))
    return 1,states


BASE='62b1efa6cb8797ce5c042621d5f433d029299e9d7aa76eb677cdfb642dfae9d4'
ALL='6ce4008c1ae737063d6a28eb21330de2717fa540c73cfc7a0d7c5d1dad7d9c23'
WIDE='f21c57992364d759d50bcb8b1b8ebc91d8ec24b69dca6db2eef1046295e9178e'


def digest(paths):
    return sha256(''.join(z+'\n' for z in sorted(paths)).encode()).hexdigest()


def audit(cache):
    # Use the initial rows here, including those that reached a bound.
    # We use only their saved spellings as witnesses for the four sets.
    groups=trial.load()
    h=sha256()
    saved=defaultdict(list)
    counts=Counter()
    for p in trial.cases('widen',groups):
        if trial.stopped():
            return
        raw,r=g.checked_row(cache,'widen',p,groups)
        h.update(raw)
        assert not r['passed']
        counts['cases']+=1
        for k in ('pairs','cross','changed','limited'):
            counts[k]+=r[k]
        if r['gap']!=721:
            saved[raw.decode().split()[-1]].append((p,r))
    assert h.hexdigest()==BASE
    assert counts==dict(cases=16110,pairs=121964,cross=107684,changed=121964,limited=6269)
    assert len(saved)==1398
    ring=g.read_rings(HERE)
    ways=g.available(ring)
    repairs=set()
    picked=set()
    original=Counter()
    for z,inputs in sorted(saved.items()):
        if trial.stopped():
            return
        if bal.OLD not in z:
            continue
        q=bal.repair(z,ring)
        assert q is not None and q not in repairs
        repairs.add(q)
        missing,whole=check_spelling(q,21,ring,ways)
        if len(missing)>=5:
            assert whole==12 and GAPS<=set(missing)<=GAPS|{287}
            assert len(inputs)==1
            (p,r),=inputs
            assert r['limited']
            picked.add(q)
            original[p[3],p[2]]+=1
    assert len(repairs)==534 and digest(repairs)==ALL
    assert len(picked)==28 and digest(picked)==WIDE
    assert original=={(30,18):2,(30,19):4,(31,18):22}
    assert set(PATHS)<=picked
    assert {fc.footprint(q,ring) for q in picked}=={fc.footprint(q,ring) for q in PATHS}
    print('Verified all 28 paths and their four main sets')
    return picked


def explicit_check(core,outer,credit,ways):
    # Work with sets of actual component labels, independently of incidence indices.
    main=720
    nodes=0

    def relabel(edges,taken,merged):
        out=[]
        for p in edges:
            touch=p&taken
            if not touch:
                out.append(p)
            elif len(touch)==1:
                out.append((p-touch)|{merged})
        return out

    def contract(need,edges,p,b):
        label=main if main in p else min(p)
        later=need-p
        if p<=need:
            later=later|{label}
        return walk(later,relabel(edges,p,label),b)

    def walk(need,edges,b):
        nonlocal nodes
        nodes+=1
        if nodes>120000 or not need:
            raise ValueError(('Inspect this branch',nodes,len(need)))
        counts=dict.fromkeys(need,0)
        for edge in edges:
            for u in edge:
                if u in counts:counts[u]+=1
        # Break ties towards higher labels so the branch order differs.
        v=min(counts,key=lambda u:(counts[u],-u))
        if b:
            contract(need,edges,{v,main},b-1)
        for edge in edges:
            if v in edge:
                contract(need,edges,edge,b)

    reduced=relabel(ways,core,main)
    cycles=[p for p in reduced if len(p)==30]
    loops=[p for p in reduced if len(p)==6]
    for cycle in cycles:
        contract(outer,loops,cycle,credit)
    return nodes


def prove(explicit=False):
    ring=g.read_rings(HERE)
    ways=g.available(ring)
    common,outer=bounds(ring,ways)
    graph=graph_for(ways)
    count=finished=states=extra=0
    for panel in panels(common,ways):
        if trial.stopped():
            return
        final=[]
        n,s=check_panel(graph,common,outer,panel,final)
        assert len(final)==n
        if explicit:
            for fixed,required,allowance in final:
                if trial.stopped():
                    return
                extra+=explicit_check(fixed,required,allowance,ways)
        count+=1
        finished+=n
        states+=s
    assert (count,finished,states)==(415,439,200682)
    print('Original groups',count,'final groups',finished,'states in final groups',states)
    if explicit:
        assert extra==223484
        print('States in explicit component check',extra)
    return states


if __name__=='__main__':
    import argparse
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--paths',type=Path,help='Paired replay directory with the 16,110 widen cases')
    parser.add_argument('--explicit',action='store_true',help='Recheck the final groups using explicit component labels')
    args=parser.parse_args()
    if args.paths is None or audit(args.paths) is not None:
        prove(args.explicit)
