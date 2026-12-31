# templates (old state, old v, new state, new v) from small connected difference parts of BASE -> PLAN pairs, first row renamed to identity
import sys,collections
from lib11 import *
T=collections.Counter()
for a,b in zip(sys.argv[2::2],sys.argv[3::2]):
    for f,g in((a,b),(b,a)):
        A,B=read(f),read(g);la={can(x):(x,v) for x,v in A.items()};lb={can(x):(x,v) for x,v in B.items()};D=[l for l in la if la[l]!=lb.get(l)];p={}
        def fd(z):
            p.setdefault(z,z)
            while p[z]!=z:p[z]=p[p[z]];z=p[z]
            return z
        for l in D:
            for t in(la[l],lb.get(l)):
                if t:p[fd(l)]=fd(t[0]);p[fd(l)]=fd(gs(*t))
        C=collections.defaultdict(list)
        for l in D:C[fd(l)].append(l)
        for c in C.values():
            if len(c)>12 or any(l not in lb for l in c):continue
            best=None
            for l in c:
                t=str.maketrans(la[l][0],'012345678');k=tuple(sorted(la[m][0].translate(t)+str(la[m][1])+lb[m][0].translate(t)+str(lb[m][1]) for m in c));k=(la[l][0].translate(t)+str(la[l][1])+lb[l][0].translate(t)+str(lb[l][1]),)+tuple(q for q in k if not q.startswith('012345678'))
                if best is None or k<best:best=k
            T[best]+=1
print('templates',len(T));k=collections.Counter()
o=open(sys.argv[1],'w')
for t,n in T.most_common():
    dq=sum(int(q[9])-int(q[19]) for q in t);k[len(t),dq]+=1;o.write(' '.join(t)+'\n')
print(sorted(k.items()));print(T.most_common(6))
