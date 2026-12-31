import sys
from cand import *
base={(x,v) for i in range(4) for x,v in m.read_sel(f'base{i}.sel').values()}
def win(R,n=20):
    D={}
    for x in R:
        y=x;w=[]
        for _ in range(n):w.append(R[y]);y=m.gstep(y,R[y])
        D.setdefault(tuple(w),[]).append(x)
    return D
B=win(dict(base2)) if 0 else win({x:v for x,v in m.read_sel('base2.sel').values()})
for f in sys.argv[1:]:
    s=m.read_sel(f);R={x:v for x,v in s.values() if v};D=win(R);best=(0,)
    votes=collections.Counter()
    for w,xs in list(D.items())[:1500]:
        for y in B.get(w,[])[:3]:
            g=[0]*8
            for a,b in zip(xs[0],y):g[a]=b
            votes[tuple(g)]+=1
    for g,_ in votes.most_common(40):
        k=sum((tuple(g[i] for i in x),v) in base for x,v in R.items());best=max(best,(k,g))
    k,g=best;print(f,best)
    o=open('al_'+f,'w')
    for x,v in s.values():o.write(''.join(str(g[i]) for i in x)+f' {v}\n')
    o.close();b=m.read_sel('al_'+f)
    for i in (0,1,2,3):
        A=m.read_sel(f'base{i}.sel');q=lambda s,c:sum(8-s[L][1] if s[L][1] else 0 for L in c)
        print(' base',i,sorted((len(c),q(b,c)-q(A,c)) for c in comps(A,b)))
