import sys, time, random, math, heapq
import numpy as np, torch
from w5 import *
_p=None
def expand(a):
    """a = list of (score, words). returns children (score, words, nseen, done_string)"""
    global _p
    if _p is None:
        torch.set_num_threads(1); _p=Policy(); _p.load_state_dict(torch.load('out/policy_n6.pt')); _p.eval()
    out=[]
    for sc0,ws in a:
        b=Builder(N,BUDGET)
        for w in ws: b.push(w)
        cand=[];F=[]
        for u in VOCAB:
            f=feats(b,u)
            if f is not None: cand.append(u); F.append(f)
        if not cand: continue
        with torch.no_grad(): lp=torch.log_softmax(_p(torch.tensor(np.stack(F))),0).tolist()
        for u,l,f in zip(cand,lp,F):
            s=None
            if f[-1]>0: b.push(u); s=b.string(); b.pop()
            out.append((sc0+l, ws+(u,), s))
    return out
if __name__=='__main__':
    width=int(sys.argv[1]); noise=float(sys.argv[2]); seed=int(sys.argv[3]); t=time.time(); r=random.Random(seed)
    beam=[(0.0,(('',5),))]; sols=[]
    with Pool(4) as p:
        for step in range(160):
            chunks=[beam[i::4] for i in range(4)]
            kids=[k for c in p.map(expand,chunks) for k in c]
            done=[k for k in kids if k[2]]; sols+=[k[2] for k in done]
            kids=[k for k in kids if not k[2]]
            if not kids: break
            if noise>0: kids.sort(key=lambda k:-(k[0]+noise*r.gauss(0,1)))
            else: kids.sort(key=lambda k:-k[0])
            beam=[(k[0],k[1]) for k in kids[:width]]
            if step%20==0: print(step,len(kids),f"best {beam[0][0]:.1f} worst kept {beam[-1][0]:.1f}",f"{time.time()-t:.0f}s",flush=True)
    d=set(sols)
    for s in d: assert evaluate(s,N).valid and len(s)<=872
    new=(d&allset)-trainset
    print(f"beam width={width} noise={noise}: last step {step}, solutions {len(sols)} distinct {len(d)} in train {len(d&trainset)} held-out {len(new)} not in list {len(d-allset)} [{time.time()-t:.0f}s]")
    import pickle; pickle.dump(sorted(d),open(f'out/beam_{width}_{noise}_{seed}.pkl','wb'))
