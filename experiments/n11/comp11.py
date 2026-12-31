# joins of a plan by the templates: components of walks under free exchanges, then the cheapest paid links. comp11.py TPL PLAN...
import sys,collections
from lib11 import *
T=[[(q[:9],int(q[9]),q[10:19],int(q[19])) for q in l.split()] for l in open(sys.argv[1])]
for f in sys.argv[2:]:
    R=read(f);W=walks(R);wi={x:i for i,(w,c) in enumerate(W) for x in w};n=len(W);p=list(range(n))
    def fd(a):
        while p[a]!=a:p[a]=p[p[a]];a=p[a]
        return a
    J=[]
    for t in sorted(T,key=lambda t:sum(q[1]-q[3] for q in t)):
        dq=sum(q[1]-q[3] for q in t);v0=t[0][1]
        for x,v in R.items():
            if v!=v0:continue
            if all(R.get(''.join(x[int(c)] for c in q[0]))==q[1] for q in t):
                ws={wi[''.join(x[int(c)] for c in q[0])] for q in t}
                if len(ws)>1:J.append((dq,tuple(ws)))
    J.sort();cost=0;hist=collections.Counter();n0=n;first=None
    for dq,ws in J:
        if dq>0 and first is None:first=len({fd(i) for i in range(n0)});comp=collections.Counter(collections.Counter((len(W[i][0])) for i in range(n0) if fd(i)==r).__repr__()[8:-1] for r in {fd(i) for i in range(n0)});print(' parts after free joins',first,dict(comp))
        r={fd(i) for i in ws}
        if len(r)>1:
            r=list(r)
            for b in r[1:]:p[fd(b)]=fd(r[0])
            hist[dq,len(r)]+=1;cost+=dq
    print(f,'Q',sum(9-v for v in R.values()),'walks',n0,'free/paid exchanges',collections.Counter(j[0] for j in J),'used',dict(hist),'left',len({fd(i) for i in range(n0)}),'cost',cost)
