"""Exact row windows for the ten observed gaps in four-ring transfers."""
from collections import Counter
from itertools import product, permutations
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import focus_gaps as g
from tail_audit import check_spelling
from two_regions import stopped

GAPS=(24,30,337,358,557,571,595,606,608,693)
LEFT=('4[312]5[213]4','4[312]6[132]3')
RIGHT=('3[213]65[213]4','3[213]66[132]3','4[132]55[213]4',
       '4[132]56[132]3','4[312]55[312]4')
CORE=('6666[4321]666646636666[4321]66664663666466266466646646666[4321]'
      '666646646666[4321]6664663[213]65[213]463664666')


def examples():
    return {'6664666'+a+CORE+b+'66646' for a,b in product(LEFT,RIGHT)}


def required_rows(z,ring,loops,gaps):
    """One mask per way to uncover a loop, allowing one compatible contact."""
    rows=re.findall(r'\d(?:\[\d+\])?',z)
    assert ''.join(rows)==z
    owner={}
    entry='1234567'
    per_row=[]
    for i,row in enumerate(rows):
        entries,entry=g.visit(row,entry)
        per_row.append(entries)
        for e in entries:
            assert ring[e] not in owner
            owner[ring[e]]=i,e
    groups={x:set() for x in gaps}
    assert not set(gaps).intersection(owner)
    for cells,readings in loops.items():
        targets=cells.intersection(gaps)
        if not targets:
            continue
        contacts=[owner[x] for x in cells if x in owner]
        keep=[None]+[e for _,e in contacts if any(e not in p for p in readings)]
        for exempt in keep:
            # Several contacts can belong to one row. Deleting a row
            # also releases a retained contact that happens to be in it.
            need={i for i,e in contacts if e!=exempt}
            assert need
            mask=sum(1<<i for i in need)
            for x in targets:
                groups[x].add(mask)
    return per_row,list(groups.values())


def shortest(n,groups):
    """Minimise total released rows over one interval or two disjoint intervals."""
    best=n+1
    pairs=[]
    for a in range(n):
        for b in range(a+1,n+1):
            if b-a>best:
                break
            left=((1<<(b-a))-1)<<a
            pending=[]
            for masks in groups:
                if any(not (m & ~left) for m in masks):
                    continue
                choices=[]
                for m in masks:
                    rem=m & ~left
                    first=(rem & -rem).bit_length()-1
                    if first>b:  # adjacent intervals count as one
                        choices.append((first,rem.bit_length()))
                if not choices:
                    break
                pending.append(choices)
            else:
                if not pending:
                    options=[((a,b),)]
                else:
                    # For fixed second start c, each gap can use any mask
                    # whose remaining rows start at or after c. Take the
                    # earliest end for each gap, then the latest of those.
                    last=min(max(i for i,j in group) for group in pending)
                    options=[]
                    for c in range(b+1,last+1):
                        d=max(min(j for i,j in group if i>=c) for group in pending)
                        options.append(((a,b),(c,d)))
                for cuts in options:
                    cost=sum(j-i for i,j in cuts)
                    if cost<best:
                        pairs=[]
                        best=cost
                    if cost==best:
                        pairs.append(cuts)
    return best,sorted(pairs)


def analyze(z,ring,ways):
    loops={k:v for k,v in ways.items() if len(k)==6}
    assert check_spelling(z,20,ring,ways)==(GAPS,0)
    per_row,groups=required_rows(z,ring,loops,GAPS)
    one=g.release_windows(z,ring,loops,GAPS)
    cost,windows=shortest(len(per_row),groups)
    assert windows and cost<=one[0][1]-one[0][0]
    for cuts in windows+[(x,) for x in one]:
        fixed=frozenset().union(*(row for i,row in enumerate(per_row)
                                  if not any(a<=i<b for a,b in cuts)))
        main={ring[x] for x in fixed}
        missing=set(GAPS)
        for p,v in loops.items():
            if len(p&main)<=1 and any(fixed.isdisjoint(w) for w in v):
                missing.difference_update(p)
        assert not missing
    return tuple(one),cost,tuple(windows)


MINIMUM=(27,33,47,51)
EXTENSIONS=((26,33,47,51),(27,34,47,51),(27,33,46,51),(27,33,47,52))


def fillings(start,end,blocked,ring,budget=10,required=4):
    """Each candidate must leave at least one budget unit for its partner.

    A row of d rings using u units spends 6*u-d of the allowed deficit.
    Total score >= required allows deficit <= budget-required. An order
    of length five or more would spend at least 12 deficit by itself.
    """
    assert 0<=budget-required<=11
    orders={w:[(''.join(p),tuple(int(x)-1 for x in p))
               for p in permutations('1234'[:w])] for w in (3,4)}
    assert start!=end and ring[end] in blocked
    visits=0
    def dfs(entry,seen,units,deficit,word):
        nonlocal visits
        visits+=1
        if visits>1000000:
            raise RuntimeError("Unfinished enumeration")
        if entry==end:
            yield units,deficit,seen,word
            return
        if units>=budget-1 or ring[entry] in blocked or ring[entry] in seen:
            return
        for d in range(1,7):
            label=ring[entry]
            if label in blocked or label in seen:
                break
            seen=seen|{label}
            last=entry[-1]+entry[:-1]
            entry=last[2:]+last[1::-1]
            for width in (3,4):
                cost=width-2
                loss=deficit+6*cost-d
                if units+cost>=budget or loss>budget-required:
                    continue
                for order,indices in orders[width]:
                    nxt=last[width:]+''.join(last[i] for i in indices)
                    token=str(d)+('' if order=='321' else '['+order+']')
                    yield from dfs(nxt,seen,units+cost,loss,word+token)
    return list(dfs(start,frozenset(),0,0,''))


def refills(z,ring,ways,budget=10,window=MINIMUM):
    """Keep the score at least 20, with the exterior fixed for this cut."""
    assert window in (MINIMUM,*EXTENSIONS)
    i,j,k,l=window
    tokens=re.findall(r'\d(?:\[\d+\])?',z)
    pre,a,mid,b,post=(''.join(tokens[r:s]) for r,s in
                     ((0,i),(i,j),(j,k),(k,l),(l,len(tokens))))
    # On these examples every released row costs one unit.
    assert (a+b).isdigit() and len(a+b)==j-i+l-k
    required=sum(int(n)-5 for n in a+b)
    if window==MINIMUM:
        assert (a,b)==('666466','4664')
    assert len(a+b)<=budget<=required+11
    fixed=set()
    entry='1234567'
    cuts=[]
    for idx,block in enumerate((pre,a,mid,b,post)):
        begin=entry
        entries,entry=g.visit(block,entry)
        if idx%2:
            cuts.append((begin,entry))
        else:
            fixed.update(ring[p] for p in entries)
    if window==MINIMUM:
        assert cuts==[('1462357','3165247'),('3124567','4125367')]
    left,right=(fillings(s,t,fixed,ring,budget,required) for s,t in cuts)
    outcomes=Counter()
    original=0
    for (u,d,x,first),(v,e,y,second) in product(left,right):
        gain=u+v-d-e-required
        if u+v>budget or gain<0 or not x.isdisjoint(y):
            continue
        q=pre+first+mid+second+post
        original+=int(q==z)
        missing,cycles=check_spelling(q,20+gain,ring,ways)
        outcomes[u+v,20+gain,len(missing),cycles]+=1
    assert original==1
    return len(left),len(right),tuple(sorted(outcomes.items()))


def main():
    ring=g.read_rings(HERE)
    ways=g.available(ring)
    summary=Counter()
    repairs=Counter()
    for z in sorted(examples()):
        if stopped():
            return
        summary[analyze(z,ring,ways)]+=1
        for cut,budget in zip((MINIMUM,*EXTENSIONS),(15,16,13,16,16),strict=True):
            if stopped():
                return
            repairs[cut,budget,refills(z,ring,ways,budget,cut)]+=1
    print('Refills',repairs)
    for (one,cost,windows),count in summary.items():
        print(count,'paths',one,'two-window minimum',cost,'choices',len(windows),windows[:5])


if __name__=='__main__':
    main()
