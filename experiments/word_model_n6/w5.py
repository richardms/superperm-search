"""State-aware policy: score each legal word from look-ahead features of the builder state."""
import sys, lzma, time, random, math, pickle
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT)); Path('out').mkdir(exist_ok=True)
import numpy as np, torch, torch.nn as nn
from superperm.wordgen import *
from superperm.wordsearch import *
from superperm import evaluate
from multiprocessing import Pool
N=6; BUDGET=147
L=[l.strip() for l in lzma.open(ROOT/'data/known/n6_minimal_872_all45116.txt.xz','rt')]
rng=random.Random(2026); idx=list(range(len(L))); rng.shuffle(idx)
TRAIN=[L[i] for i in idx[:5000]]; trainset=set(TRAIN); allset=set(L)
VOCAB=[('23', 3), ('23', 7), ('234', 2), ('234', 6), ('3', 3), ('3', 6), ('3', 7), ('34', 2), ('34', 3), ('34', 5), ('34', 6), ('4', 1), ('4', 2), ('4', 3), ('4', 4), ('4', 5), ('4', 6)]
FULL=('4',6)
NF=len(VOCAB)+11
def feats(b, w):
    """features of pushing w from state b (b is left unchanged). None if illegal."""
    openb=sum(1 for v in b.cyc.values() if 0<v<b.n)
    if not b.push(w): return None
    sf=b.entry_shortfall()
    if sf>b.slack and not b.done:
        b.pop(); return None
    k=b._cycle(); left=b.cyc[k]
    mob=0; fullok=0
    for u in VOCAB:
        if b.push(u):
            mob+=1; b.pop()
            if u==FULL: fullok=1
    chain=0
    while chain<5 and b.push(FULL): chain+=1
    for _ in range(chain): b.pop()
    slack=b.budget-b.costly-b.live
    opena=sum(1 for v in b.cyc.values() if 0<v<b.n)
    done=1.0 if b.done else 0.0
    b.pop()
    f=np.zeros(NF,dtype=np.float32); f[VOCAB.index(w)]=1
    f[-11]=sf/5; f[-10]=(slack-sf)/10
    f[-9:]=[mob/8, fullok, chain/5, slack/10, left/6, 1.0 if left==0 else 0.0, opena/10, (opena-openb), done]
    return f
def extract(s):
    ws=to_words(s,N); b=Builder(N,BUDGET); X=[];G=[];Y=[]
    if not b.push(ws[0]): return None
    for g,w in enumerate(ws[1:]):
        row=[];y=-1
        for u in VOCAB:
            f=feats(b,u)
            if f is not None:
                if u==w: y=len(row)
                row.append(f)
        if y<0: return None
        X.append(np.stack(row)); Y.append(y)
        b.push(w)
    return X,Y
class Policy(nn.Module):
    def __init__(s): super().__init__(); s.net=nn.Sequential(nn.Linear(NF,64),nn.ReLU(),nn.Linear(64,64),nn.ReLU(),nn.Linear(64,1))
    def forward(s,x): return s.net(x).squeeze(-1)
_pol=None
def rollout(a):
    seed,temp,mode=a
    global _pol
    if _pol is None:
        torch.set_num_threads(1); _pol=Policy(); _pol.load_state_dict(torch.load('out/policy_n6.pt')); _pol.eval()
    r=random.Random(seed); b=Builder(N,BUDGET); b.push(('',5))
    while not b.done:
        cand=[];F=[]
        for u in VOCAB:
            f=feats(b,u)
            if f is not None: cand.append(u); F.append(f)
        if not cand: break
        if mode=='policy':
            with torch.no_grad(): sc=_pol(torch.tensor(np.stack(F))).tolist()
        elif mode=='mobility':   # hand rule, no learning: prefer words that keep most options open
            sc=[3*f[-9]*8+2*f[-7]*5 for f in F]
        else: sc=[0.0]*len(cand)
        mx=max(sc); p=[math.exp((x-mx)/temp) for x in sc]
        b.push(r.choices(cand,p)[0])
    return (b.string() if b.done else None), len(b.seen)
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='train':
        ntr=int(sys.argv[2]); t=time.time()
        with Pool(4) as p: data=[d for d in p.map(extract,TRAIN[:ntr]+[L[i] for i in idx[-200:]],chunksize=8) if d]
        print("extracted",len(data),f"{time.time()-t:.0f}s",flush=True)
        tr=data[:-200]; va=data[-200:]
        def pack(ds):
            X=[x for d in ds for x in d[0]]; Y=[y for d in ds for y in d[1]]
            m=max(len(x) for x in X); A=np.zeros((len(X),m,NF),np.float32); M=np.zeros((len(X),m),bool)
            for i,x in enumerate(X): A[i,:len(x)]=x; M[i,:len(x)]=True
            return torch.tensor(A),torch.tensor(M),torch.tensor(Y)
        A,M,Y=pack(tr); Av,Mv,Yv=pack(va)
        torch.manual_seed(0); pol=Policy(); opt=torch.optim.Adam(pol.parameters(),1e-3)
        def loss_of(A,M,Y):
            sc=pol(A).masked_fill(~M,-1e9); return nn.functional.cross_entropy(sc,Y)
        for ep in range(12):
            perm=torch.randperm(len(A))
            for k in range(0,len(A),512):
                i=perm[k:k+512]; l=loss_of(A[i],M[i],Y[i]); opt.zero_grad(); l.backward(); opt.step()
            with torch.no_grad():
                lv=loss_of(Av,Mv,Yv).item(); acc=(pol(Av).masked_fill(~Mv,-1e9).argmax(1)==Yv).float().mean().item()
                # uniform-over-legal reference
                ref=torch.log(Mv.float().sum(1)).mean().item()
            print(f"epoch {ep+1} held-out bits/string {lv/math.log(2)*len(Av)/200:.1f} (uniform over legal words {ref/math.log(2)*len(Av)/200:.1f})  top-1 {acc:.3f}",flush=True)
        torch.save(pol.state_dict(),'out/policy_n6.pt')
    else:
        mode=cmd; trials=int(sys.argv[2]); temp=float(sys.argv[3]); t=time.time()
        with Pool(4) as p: res=p.map(rollout,[(s,temp,mode) for s in range(trials)],chunksize=1)
        sol=[s for s,_ in res if s]; d=set(sol); bp=sorted(x for _,x in res)
        for s in d: assert evaluate(s,N).valid and len(s)<=872
        print(f"{mode} temp={temp}: solved {len(sol)}/{trials} distinct {len(d)} in train {len(d&trainset)} held-out {len((d&allset)-trainset)} not in list {len(d-allset)} | perms reached median {bp[len(bp)//2]} max {bp[-1]} [{time.time()-t:.0f}s]",flush=True)
