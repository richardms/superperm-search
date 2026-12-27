import sys, time, random, math
import numpy as np, torch
import w5
from w5 import *
_p=None
def dfs(a):
    seed,temp,mode,maxn=a
    global _p
    if _p is None:
        torch.set_num_threads(1); _p=Policy(); _p.load_state_dict(torch.load('out/policy_n6.pt')); _p.eval()
    r=random.Random(seed); b=Builder(N,BUDGET); b.push(('',5)); nodes=1; best=len(b.seen)
    def kids():
        cand=[];F=[]
        for u in VOCAB:
            f=feats(b,u)
            if f is not None: cand.append(u); F.append(f)
        if not cand: return []
        if mode=='policy':
            with torch.no_grad(): sc=_p(torch.tensor(np.stack(F))).tolist()
        elif mode=='mobility': sc=[3*f[-9]*8+2*f[-7]*5 for f in F]
        else: sc=[0.0]*len(cand)
        sc=[s - temp*math.log(-math.log(r.random()+1e-300)+1e-300) for s in sc]
        return [w for _,w in sorted(zip(sc,cand))]
    stack=[kids()]
    while stack and nodes<maxn:
        if stack[-1]:
            w=stack[-1].pop(); b.push(w); nodes+=1; best=max(best,len(b.seen))
            if b.done: return b.string(),nodes,best
            stack.append(kids())
        else:
            stack.pop()
            if b.depth>1: b.pop()
            else: break
    return None,nodes,best
if __name__=='__main__':
    mode=sys.argv[1]; trials=int(sys.argv[2]); maxn=int(sys.argv[3]); temp=float(sys.argv[4]); t=time.time()
    with Pool(4) as p: res=p.map(dfs,[(s,temp,mode,maxn) for s in range(trials)],chunksize=1)
    sol=[s for s,_,_ in res if s]; d=set(sol); bp=sorted(x for _,_,x in res); nd=sorted(n for s,n,_ in res if s)
    for s in d: assert evaluate(s,N).valid and len(s)<=872
    new=(d&allset)-trainset
    from superperm.tokens import canonical
    newrev={s for s in new if canonical(s[::-1],N) not in trainset}
    print(f"dfs {mode} temp={temp} max_nodes={maxn}: solved {len(sol)}/{trials} distinct {len(d)} in train {len(d&trainset)} held-out {len(new)} (new up to reversal {len(newrev)}) not in list {len(d-allset)} | perms reached median {bp[len(bp)//2]} max {bp[-1]} | nodes to solve median {nd[len(nd)//2] if nd else '-'} total nodes {sum(n for _,n,_ in res)} [{time.time()-t:.0f}s]",flush=True)
    import pickle; pickle.dump(sorted(d),open(f'out/sol_{mode}_{maxn}_{temp}.pkl','wb'))
