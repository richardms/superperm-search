import sys, time, random, math, pickle
import numpy as np, torch
from w5 import *
from v1 import sfeats, Value, SF
_p=None;_v=None;_thr=None
def dfs(a):
    seed,temp,maxn,margin=a
    global _p,_v,_thr
    if _p is None:
        torch.set_num_threads(1); _p=Policy(); _p.load_state_dict(torch.load('out/policy_n6.pt')); _p.eval()
        ck=torch.load('out/value_n6.pt'); _v=Value(); _v.load_state_dict(ck['state']); _v.eval(); _thr=ck['thr']
    r=random.Random(seed); b=Builder(N,BUDGET); b.push(('',5)); nodes=1; best=len(b.seen); cut=0
    def kids():
        cand=[];F=[]
        for u in VOCAB:
            f=feats(b,u)
            if f is not None: cand.append(u); F.append(f)
        if not cand: return []
        with torch.no_grad(): sc=_p(torch.tensor(np.stack(F))).tolist()
        sc=[s - temp*math.log(-math.log(r.random()+1e-300)+1e-300) for s in sc]
        return [w for _,w in sorted(zip(sc,cand))]
    stack=[kids()]
    while stack and nodes<maxn:
        if stack[-1]:
            w=stack[-1].pop(); b.push(w); nodes+=1
            if b.done: return b.string(),nodes,len(b.seen),cut
            with torch.no_grad(): val=_v(torch.tensor(sfeats(b))[None]).item()
            if val<_thr-margin:
                cut+=1; b.pop(); continue
            best=max(best,len(b.seen))
            stack.append(kids())
        else:
            stack.pop()
            if b.depth>1: b.pop()
            else: break
    return None,nodes,best,cut
if __name__=='__main__':
    trials=int(sys.argv[1]); maxn=int(sys.argv[2]); temp=float(sys.argv[3]); margin=float(sys.argv[4]); t=time.time()
    with Pool(4) as p: res=p.map(dfs,[(s,temp,maxn,margin) for s in range(trials)],chunksize=1)
    sol=[s for s,*_ in res if s]; d=set(sol); bp=sorted(x[2] for x in res); nd=sorted(x[1] for x in res if x[0])
    for s in d: assert evaluate(s,N).valid and len(s)<=872, len(s)
    new=(d&allset)-trainset
    from superperm.tokens import canonical
    newrev={s for s in new if canonical(s[::-1],N) not in trainset}
    print(f"policy+value dfs temp={temp} max_nodes={maxn} margin={margin}: solved {len(sol)}/{trials} distinct {len(d)} in train {len(d&trainset)} held-out {len(new)} (new up to reversal {len(newrev)}) not in list {len(d-allset)} | perms reached median {bp[len(bp)//2]} max {bp[-1]} | nodes to solve median {nd[len(nd)//2] if nd else '-'} | cuts/run {sum(x[3] for x in res)/trials:.0f} [{time.time()-t:.0f}s]",flush=True)
    pickle.dump(sorted(d),open(f'out/pv_{maxn}_{temp}_{margin}.pkl','wb'))
