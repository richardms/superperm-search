# are two plans the same up to renaming letters and reversal? also the most rows they share under any renaming
import sys,itertools
def g(x,v):return x[1:7]+x[:1]+x[7:] if v==8 else x[v+1:]+x[:v-1]+(x[v],x[v-1])
def rd(f):
    R={}
    for l in open(f):
        a,v=l.split()
        if v!='0':R[tuple(map(int,a))]=int(v)
    return R
def rev(R):return {tuple(g(x,v)[i] for i in (5,4,3,2,1,0,6,7)):v for x,v in R.items()}
def best(A,B):
    S=list(A.items())[::97];o=(0,)
    for r,BB in((0,B),(1,rev(B))):
        c=[]
        for q in itertools.permutations(range(8)):
            k=sum(BB.get(tuple(q[i] for i in x))==v for x,v in S);c.append((k,q))
        c.sort(reverse=True)
        for k,q in c[:60]:o=max(o,(sum(BB.get(tuple(q[i] for i in x))==v for x,v in A.items()),r,q))
    return o
F=sys.argv[1:]
A=rd(F[0])
for f in F[1:]:print(F[0],f,'rows shared at best',best(A,rd(f)),'of 5040',flush=True)
