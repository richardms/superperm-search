"""n=6 score-0 kernels of exactly 10..12 rows: a fixed random sample of each length, settled exactly"""
import sys,json,random,collections,time
from multiprocessing import Pool
from solve6 import *
from enum6 import count,cyc,w1i,w2
if __name__=="__main__":
    S,R,K=map(int,sys.argv[1:4]);JJ=J.astype(np.int32);t0=time.time()
    c,tot,_=count(JJ,cyc,w1i,w2,6,R,S,S,np.zeros((1,2),np.int8),np.zeros(1,np.int32),False)
    out=np.zeros((tot,2*R),np.int8);on=np.zeros(tot,np.int32);count(JJ,cyc,w1i,w2,6,R,S,S,out,on,True)
    rng=random.Random(1);pick=[]
    for m in range(10,R+1):
        ix=np.nonzero(on==m)[0];
        ks={gk.unparse([(int(out[i][2*q]),int(out[i][2*q+1])) for q in range(m)]) for i in rng.sample(list(map(int,ix)),min(len(ix),2*K))}
        ks=sorted({min(k,mirror(k)) for k in ks});rng.shuffle(ks);pick+=ks[:K];print(m,"rows:",len(ix),"kernels, sampled",len(ks[:K]),flush=True)
    res=collections.Counter()
    with Pool(2) as p,open(f"k6s_{S}_{R}.jsonl","w") as f:
        for r in p.imap_unordered(work,pick,chunksize=20):
            res[len(gk.parse(r[0])),r[1]]+=1;f.write(json.dumps(r)+"\n")
    print(sorted(res.items()),round(time.time()-t0))
