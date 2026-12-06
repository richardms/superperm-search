"""Value model: is this partial string still completable? Data = prefixes of optima (yes) and
subtrees the policy DFS exhausted (proven no)."""
import sys, time, random, math, pickle
import numpy as np, torch, torch.nn as nn
from w5 import *
from superperm.wordgen import _pred_table
SF=22
def sfeats(b):
    pred=_pred_table(b.n); cur=b._code(); seen=b.seen
    zero={}; best={}
    for p,(k,entries) in pred.items():
        if p in seen: continue
        z=zero.get(k,0); m=best.get(k,99)
        for q,extra in entries:
            if q==cur or q not in seen:
                if extra==0: z+=1
                if extra<m: m=extra
        zero[k]=z; best[k]=m
    live=len(zero) or 1
    zc=np.bincount(np.minimum(list(zero.values()) or [0],4),minlength=5)[:5]/live
    left=np.bincount([v for v in b.cyc.values()]+[b.n]*(b.total//b.n-len(b.cyc)),minlength=b.n+1)/ (b.total//b.n)
    short=sum(best.values()); slack=b.slack
    mob=0;full=0
    for u in VOCAB:
        if b.push(u):
            mob+=1; b.pop()
            if u==FULL: full=1
    f=np.zeros(SF,np.float32)
    f[:5]=zc; f[5:12]=left; f[12:]=[len(seen)/b.total, slack/10, short/5, (slack-short)/10, mob/8, full, min(zero.values() or [0])/3, sum(1 for v in zero.values() if v<=1)/10, b.depth/150, live/120]
    return f
_p=None
def collect(a):
    seed,maxn=a
    global _p
    if _p is None:
        torch.set_num_threads(1); _p=Policy(); _p.load_state_dict(torch.load('out/policy_n6.pt')); _p.eval()
    r=random.Random(seed); b=Builder(N,BUDGET); b.push(('',5)); nodes=1
    def kids():
        cand=[];F=[]
        for u in VOCAB:
            f=feats(b,u)
            if f is not None: cand.append(u); F.append(f)
        if not cand: return []
        with torch.no_grad(): sc=_p(torch.tensor(np.stack(F))).tolist()
        sc=[s - 0.5*math.log(-math.log(r.random()+1e-300)+1e-300) for s in sc]
        return [w for _,w in sorted(zip(sc,cand))]
    stack=[kids()]; fstack=[sfeats(b)]; dead=[]; size=[1]
    while stack and nodes<maxn:
        if stack[-1]:
            w=stack[-1].pop(); b.push(w); nodes+=1
            if b.done: break
            stack.append(kids()); fstack.append(sfeats(b)); size.append(1)
        else:
            stack.pop(); f=fstack.pop(); sz=size.pop()
            if size: size[-1]+=sz
            dead.append((f,sz,b.depth))
            if b.depth>1: b.pop()
            else: break
    return dead
def positives(s):
    ws=to_words(s,N); b=Builder(N,BUDGET); out=[]
    for w in ws:
        if not b.push(w): return []
        if not b.done: out.append(sfeats(b))
    return out
class Value(nn.Module):
    def __init__(s): super().__init__(); s.net=nn.Sequential(nn.Linear(SF,64),nn.ReLU(),nn.Linear(64,64),nn.ReLU(),nn.Linear(64,1))
    def forward(s,x): return s.net(x).squeeze(-1)
if __name__=='__main__':
    t=time.time()
    with Pool(4) as p:
        dead=[d for ds in p.map(collect,[(1000+s,4000) for s in range(160)],chunksize=1) for d in ds]
        pos=[f for fs in p.map(positives,TRAIN[1000:1600],chunksize=8) for f in fs]
    print("dead states",len(dead),"positives",len(pos),f"{time.time()-t:.0f}s")
    import collections
    print("dead subtree sizes:",sorted(collections.Counter(min(sz,50)//10*10 for _,sz,_ in dead).items()))
    print("dead depth quantiles:",np.percentile([d for _,_,d in dead],[1,10,50,90]))
    pickle.dump((dead,pos),open('out/value_data.pkl','wb'))
    Xd=np.stack([f for f,_,_ in dead]); Xp=np.stack(pos)
    X=torch.tensor(np.concatenate([Xd,Xp])); Y=torch.tensor(np.concatenate([np.zeros(len(Xd)),np.ones(len(Xp))]).astype(np.float32))
    perm=torch.randperm(len(X),generator=torch.Generator().manual_seed(0)); X=X[perm];Y=Y[perm]; nv=len(X)//10
    Xv,Yv,Xt,Yt=X[:nv],Y[:nv],X[nv:],Y[nv:]
    pw=torch.tensor(len(Xd)/len(Xp)); torch.manual_seed(0); v=Value(); opt=torch.optim.Adam(v.parameters(),1e-3)
    for ep in range(15):
        pr=torch.randperm(len(Xt))
        for k in range(0,len(Xt),512):
            i=pr[k:k+512]; l=nn.functional.binary_cross_entropy_with_logits(v(Xt[i]),Yt[i],pos_weight=pw); opt.zero_grad(); l.backward(); opt.step()
        with torch.no_grad():
            s=v(Xv); 
            # ranking quality + how many dead states can be cut while keeping 99.5% of true positions
            thr=torch.quantile(s[Yv==1],0.005); cut=(s[Yv==0]<thr).float().mean().item()
        if ep%3==2: print(f"epoch {ep+1}: at a threshold keeping 99.5% of true positions, {cut:.1%} of proven dead states are cut (thr {thr:.2f})",flush=True)
    torch.save({'state':v.state_dict(),'thr':float(thr)},'out/value_n6.pt')
