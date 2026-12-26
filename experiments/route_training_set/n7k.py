"""settle all graded n=7 kernels again: n7k.py -> n7k.jsonl"""
from where import REPO, SHARED
import sys,json,random,collections,time
sys.path.insert(0,REPO)
from multiprocessing import Pool
from superperm import routes as R
def f(a):
    from superperm.forest import settle
    k,src=a;r=R.from_marks(k);L=R.lay(r);s=settle(r,7,cap=10**7);return [r,src,L.score]+list(s)
if __name__=="__main__":
    D=SHARED+"/experiments/game2p/results/";todo=[];rng=random.Random(5)
    for sc in (15,20):
        d=json.load(open(D+f"cat{sc}_graded.json"));g=collections.defaultdict(list)
        for k,v in d: g[v].append(k)
        for v,ks in g.items():
            if v==0.3: ks=rng.sample(ks,15000)
            todo+=[(k,{1.0:"known",.85:"leaves5",.6:"passes_fast_test",.3:"fails_fast_test"}[v]) for k in ks]
    rng.shuffle(todo);t0=time.time();c=collections.Counter()
    with Pool(4) as p,open("n7k.jsonl","w") as o:
        for r in p.imap_unordered(f,todo,chunksize=50):
            c[r[2],r[1],r[3]]+=1;o.write(json.dumps(r)+"\n")
            if sum(c.values())%16000==0: print(sum(c.values()),len(todo),round(time.time()-t0),flush=True)
    print(sorted(c.items()),round(time.time()-t0))
