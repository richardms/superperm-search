"""Random 2-generator subgroups of S_K, one per (order, cycle types, loops with a stabiliser). usage: groups.py K MAXORDER TRIES OUTDIR"""
import sys,random,os,itertools,collections
K,M,N,out=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4];os.makedirs(out,exist_ok=True);random.seed(1)
mul=lambda a,b:tuple(a[i] for i in b)
def close(gs):
    e=tuple(range(K));H={e};fr=[e]
    while fr:
        n=[]
        for h in fr:
            for g in gs:
                k=mul(g,h)
                if k not in H:
                    H.add(k);n.append(k)
                    if len(H)>M:return None
        fr=n
    return H
def ct(p):
    s=set();r=[]
    for i in range(K):
        if i in s: continue
        c=0;j=i
        while j not in s: s.add(j);j=p[j];c+=1
        r.append(c)
    return tuple(sorted(r))
def orbs(H): return tuple(sorted(len({h[i] for h in H}) for i in range(K)))
D={}
def add(gs):
    H=close(gs)
    if not H: return
    k=(len(H),orbs(H),tuple(sorted(collections.Counter(map(ct,H)).items())))
    if k in D: return
    D[k]=1;name="g%03d_%d"%(len(H),len(D))
    # elements that fix a loop: all cycles of one length d>1
    b=sum(1 for h in H if len(set(ct(h)))==1 and max(ct(h))>1)
    open(f"{out}/{name}","w").write("\n".join("".join(map(str,h)) for h in sorted(H)))
    print(name,orbs(H),"semiregular",b)
for _ in range(N//10):
    p=list(range(K));random.shuffle(p);add([tuple(p)])
for _ in range(N):
    p=list(range(K));q=p[:];random.shuffle(p);random.shuffle(q);p=tuple(p);q=tuple(q)
    for _ in range(random.randrange(3)): p=mul(p,p)
    for _ in range(random.randrange(3)): q=mul(q,q)
    add([p,q])
