"""Split of the main paths by content: groups of paths linked by a shared stretch of 48 rows. -> mains_split.json"""
import json,collections,math
from multiprocessing import Pool
import leak,numpy as np
from superperm import routes as R
X=[json.loads(l) for q in range(4) for l in open(f"mains_b{q}.jsonl")]
W=sorted({x["route"] for x in X});H=[];I=[]
if __name__=="__main__":
    for i,r in enumerate(W):
        h=leak.hashes(r,[48]).get(48)
        if h is not None: H.append(h);I.append(np.full(len(h),i))
    H=np.concatenate(H);I=np.concatenate(I);o=np.lexsort((I,H));H,I=H[o],I[o];s=H[1:]==H[:-1];par=list(range(len(W)))
    def find(x):
        while par[x]!=x: par[x]=par[par[x]];x=par[x]
        return x
    for a,b in zip(I[1:][s].tolist(),I[:-1][s].tolist()): par[find(a)]=find(b)
    g=collections.defaultdict(list)
    for i,r in enumerate(W): g[find(i)].append(r)
    G=sorted(g.values(),key=lambda v:(-len(v),min(v)));sp={r:"train" for r in G[0]};fam={r:"main_large_group" for r in G[0]}
    for k,v in enumerate(G[1:],1):
        t="test" if k%3 else "val"
        for r in v: sp[r]=t;fam[r]=f"main_group_{k:04d}"
def f(a): return [a[1][i] for i in leak.related(a[0],a[1])]
if __name__=="__main__":
    for h in ("test","val"):
        A=[r for r in W if sp[r]==h];B=[r for r in W if sp[r]=="train" or (h=="test" and sp[r]=="val")];n=math.ceil(len(B)/4)
        with Pool(4) as p: bad=[r for o in p.map(f,[(A,B[i*n:(i+1)*n]) for i in range(4)]) for r in o]
        print(h,len(A),"moved to buffer",len(bad),flush=True)
        for r in bad: sp[r]="buffer"
    c=collections.Counter(sp[x["route"]] for x in X);print(c)
    for t in ("train","val","test"): print(t,"rows",sorted(collections.Counter(x["rows"] for x in X if sp[x["route"]]==t).items()),"companion rows",sorted(collections.Counter(len(R.parse(x["companion"])) for x in X if sp[x["route"]]==t).items()))
    json.dump([sp,fam],open("mains_split.json","w"))
