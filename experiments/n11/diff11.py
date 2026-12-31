# connected parts of the difference base -> record: loops, change of cost, walks joined
import sys,collections
from lib11 import *
A,B=read(sys.argv[1]),read(sys.argv[2]);la={can(x):(x,v) for x,v in A.items()};lb={can(x):(x,v) for x,v in B.items()}
D=[l for l in la if la[l]!=lb.get(l)];p={}
def fd(a):
    p.setdefault(a,a)
    while p[a]!=a:p[a]=p[p[a]];a=p[a]
    return a
for l in D:
    for t in(la[l],lb.get(l)):
        if t:p[fd(l)]=fd(t[0]);p[fd(l)]=fd(gs(*t))
W=walks(A);wi={x:i for i,(w,c) in enumerate(W) for x in w};C=collections.defaultdict(list)
for l in D:C[fd(l)].append(l)
print('loops changed',len(D),'parts',len(C));k=collections.Counter()
for c in C.values():
    dq=sum((9-lb[l][1] if l in lb else 0)-(9-la[l][1]) for l in c);w=collections.Counter(wi[la[l][0]] for l in c);ln=collections.Counter(len(W[i][0]) for i in w)
    k[len(c),dq,len(w),tuple(sorted(ln.items()))]+=1
for q in sorted(k.items()):print(q)
# zero-cost switches: pairs of starts x, x' (last two letters swapped) both used
n=sum(1 for x in A if x[:7]+x[8]+x[7] in A)//2;print('switches in base',n,'in the record',sum(1 for x in B if x[:7]+x[8]+x[7] in B)//2)
