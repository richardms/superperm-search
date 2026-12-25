"""Which companions share main paths (same word up to reading direction)? Also writes all mains compactly per companion."""
from where import REPO, SHARED
import glob,re,sys,hashlib,pickle,collections,time
sys.path.insert(0,REPO)
import numpy as np
from multiprocessing import Pool
MC={"321":"321","4321":"4321","312":"312","4312":"4312","132":"213","213":"132","231":"231"}
RX=re.compile(r"([1-6])(?:\[(\d+)\])?")
def mir(w):
    if "[" not in w: return w[::-1]
    r=RX.findall(w);o=[]
    for i in range(len(r)-1,-1,-1):
        o.append(r[i][0]); j=MC[r[i-1][1] or "321"] if i else "321"
        if j!="321": o.append("["+j+"]")
    return "".join(o)
def f(p):
    comp=None;h=[];rec=[];end=False
    for l in open(p):
        if comp is None and l.startswith("companion "): comp=l.split()[1].rstrip(":")
        elif l.startswith("MAIN "):
            d=dict(x.split("=") for x in l.split()[1:]);w=d["word"];c=min(w,mir(w))
            h.append(int.from_bytes(hashlib.blake2b(c.encode(),digest_size=7).digest(),"big"));rec.append((d["target"],d["start"],int(d["alive"]),w))
        elif "complete mains" in l: end=int(re.search(r"complete mains (\d+)",l).group(1))==len(rec)
    return p,comp,np.array(h,np.int64),rec,end
if __name__=="__main__":
    t0=time.time();fs=[p for d in ("short","ten","thirteen","free","day23") for p in glob.glob(f"lists/{d}/out/*.txt")]
    A=collections.defaultdict(set);H=[];C=[];ids={};bad=0;fam={}
    with Pool(4) as po:
        for p,c,h,rec,end in po.imap_unordered(f,fs,chunksize=4):
            bad+=not end
            if c is None: continue
            i=ids.setdefault(c,len(ids));H.append(h);C.append(np.full(len(h),i));A[c].update(rec)
    print("files",len(fs),"without a matching end line",bad,"companions",len(ids),"with mains",sum(bool(A[c]) for c in ids),"distinct (companion, main)",sum(map(len,A.values())),round(time.time()-t0),flush=True)
    H=np.concatenate(H);C=np.concatenate(C);o=np.lexsort((C,H));H,C=H[o],C[o];par=list(range(len(ids)))
    def find(x):
        while par[x]!=x: par[x]=par[par[x]];x=par[x]
        return x
    same=(H[1:]==H[:-1])&(C[1:]!=C[:-1]);pairs=set(zip(C[1:][same].tolist(),C[:-1][same].tolist()))
    for a,b in pairs: par[find(a)]=find(b)
    name={i:c for c,i in ids.items()};g=collections.defaultdict(list)
    for i in name:
        if A[name[i]]: g[find(i)].append(name[i])
    G=sorted(g.values(),key=lambda v:-sum(len(A[c]) for c in v));print("distinct words",len(np.unique(H)),"groups",len(G))
    for v in G[:15]: print(sum(len(A[c]) for c in v),len(v),sorted(v,key=len)[:4])
    pickle.dump((G,{c:sorted(r) for c,r in A.items()}),open("mains.pkl","wb"));print(round(time.time()-t0))
