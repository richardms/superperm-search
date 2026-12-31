import collections
K=9
def gs(x,v):return x[1:K-1]+x[0]+x[K-1] if v==K else x[v+1:]+x[:v-1]+x[v]+x[v-1]
can=lambda x:x[x.index('0'):]+x[:x.index('0')]
def read(f):return {a:int(v) for a,v in (l.split() for l in open(f)) if v!='0'}
sg=None
def revmap():
    import itertools
    x='012345678';rl=lambda x:can(x[::-1])
    for s in itertools.permutations(range(K)):
        ps=lambda p:''.join(p[i] for i in s)
        if all(can(ps(gs(x,v)))==rl(x) and gs(ps(gs(x,v)),v)==ps(x) for v in range(1,K+1)):return s
def walks(R):
    seen=set();o=[]
    for a in R:
        if a in seen:continue
        w=[];y=a
        while y in R and y not in seen:seen.add(y);w.append(y);y=gs(y,R[y])
        o.append((w,y==a))
    return o
