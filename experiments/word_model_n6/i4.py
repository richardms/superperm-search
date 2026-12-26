"""Model-guided detour insertion on n=6: learn which detour to insert from known optima."""
import sys, lzma, time, random, pickle, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT)); Path('out').mkdir(exist_ok=True)
import numpy as np, torch, torch.nn as nn
from superperm.wordgen import to_words, replay
from superperm.insertgen import *
from superperm import evaluate
from collections import Counter
from itertools import permutations
from multiprocessing import Pool
N=6;BUDGET=147
VOCAB=[('23', 3), ('23', 7), ('234', 2), ('234', 6), ('3', 3), ('3', 6), ('3', 7), ('34', 2), ('34', 3), ('34', 5), ('34', 6), ('4', 1), ('4', 2), ('4', 3), ('4', 4), ('4', 5), ('4', 6)]
L=[l.strip() for l in lzma.open(ROOT/'data/known/n6_minimal_872_all45116.txt.xz','rt')]
rng=random.Random(2026); idx=list(range(len(L))); rng.shuffle(idx)
res=pickle.load(open('out/skeletons_n6.pkl','rb'))
train_idx=idx[:5000]; trainset={L[i] for i in train_idx}; allset=set(L)
train_skel=Counter(res[i][0] for i in train_idx if res[i] and len(res[i])==2)
def key(p):
    j=p.index(0); return p[j:]+p[:j]
DET={q:detour(q) for q in permutations(range(N))}
WK={q:frozenset(key(p) for p in d[::N]) for q,d in DET.items()}
NEWH={q:[p for j,p in enumerate(d) if j%N!=N-1] for q,d in DET.items()}
NF=12
class State:
    def __init__(s,skel):
        s.g=Grower(skel); s.cov={key(p) for p in skel}  # 1-cycles touched
    def options(s): return [q for q in s.g.hosts if not (WK[q]&s.cov)]
    def insert(s,q): s.g.insert(q); s.cov|=WK[q]
    def feats(s,opts):
        cover=Counter()
        for q in opts:
            for k in WK[q]: cover[k]+=1
        nopt=len(opts); unc=120-len(s.cov); F=np.zeros((len(opts),NF),np.float32)
        for i,q in enumerate(opts):
            w=WK[q]; alt=sorted(cover[k]-1 for k in w)
            killed=[o for o in opts if o is not q and (WK[o]&w)]
            cov2=s.cov|w
            newo=[h for h in NEWH[q] if not (WK[h]&cov2)]
            # cycles left with no way in after this move (counting the new options)
            c2=Counter(cover)
            for o in killed+[q]:
                for k in WK[o]: c2[k]-=1
            for h in newo:
                for k in WK[h]: c2[k]+=1
            touched={k for o in killed for k in WK[o]}-w
            stranded=sum(1 for k in touched if c2[k]<=0)
            F[i]=[alt[0]/5,alt[1]/5,alt[2]/5,alt[3]/5,sum(a==0 for a in alt)/4,len(killed)/20,len(newo)/20,stranded/5,(nopt-len(killed)-1+len(newo))/50,nopt/50,unc/100,(len(newo)-len(killed))/20]
        return F
def hosts_of(s):
    ws=to_words(s,N)
    try: replay(ws,N)
    except ValueError: return None
    r=split_levels(ws,N,BUDGET,VOCAB)
    return r
def examples(a):
    s,seed=a; r=hosts_of(s)
    if r is None: return []
    skel,hosts=r; H=set(hosts); st=State(skel); rr=random.Random(seed); out=[]
    while True:
        o=sorted(st.options())
        if not o: break
        y=np.array([q in H for q in o],np.float32)
        if y.sum()==0: break
        if 0<y.sum()<len(o): out.append((st.feats(o),y))
        st.insert(rr.choice([q for q in o if q in H]))
    return out
class Scorer(nn.Module):
    def __init__(s): super().__init__(); s.net=nn.Sequential(nn.Linear(NF,64),nn.ReLU(),nn.Linear(64,64),nn.ReLU(),nn.Linear(64,1))
    def forward(s,x): return s.net(x).squeeze(-1)
_m=None
def grow(a):
    skel,seed,tries,mode,temp=a
    global _m
    if mode=='model' and _m is None:
        torch.set_num_threads(1); _m=Scorer(); _m.load_state_dict(torch.load('out/insert_scorer.pt')); _m.eval()
    r=random.Random(seed); base=string_to_perms(skel,N); sols=[]; miss=[]
    for _ in range(tries):
        st=State(base)
        while True:
            o=sorted(st.options())
            if not o: break
            if mode=='model':
                with torch.no_grad(): sc=_m(torch.tensor(st.feats(o))).tolist()
            elif mode=='rule':      # hand rule, no learning: avoid stranding, take the most constrained
                F=st.feats(o); sc=[-10*f[7]-3*f[0]+f[6] for f in F]
            else: sc=[0.0]*len(o)
            mx=max(sc); p=[math.exp((x-mx)/temp) for x in sc]
            st.insert(r.choices(o,p)[0])
        miss.append(st.g.missing)
        if st.g.missing==0: sols.append(st.g.string())
    return sols,miss
if __name__=='__main__':
    cmd=sys.argv[1]; t=time.time()
    if cmd=='train':
        ntr=int(sys.argv[2])
        with Pool(4) as p: data=[e for es in p.map(examples,[(L[i],i) for i in train_idx[:ntr]],chunksize=8) for e in es]
        print("decision points",len(data),f"[{time.time()-t:.0f}s]",flush=True)
        rng.shuffle(data); nv=len(data)//10; va,tr=data[:nv],data[nv:]
        torch.manual_seed(0); m=Scorer(); opt=torch.optim.Adam(m.parameters(),1e-3)
        def loss_of(F,y):
            lp=torch.log_softmax(m(torch.tensor(F)),0); yy=torch.tensor(y)
            return -torch.logsumexp(lp[yy>0],0)       # probability mass on detours of the true string
        for ep in range(6):
            random.Random(ep).shuffle(tr); tot=0
            for k in range(0,len(tr),32):
                l=sum(loss_of(F,y) for F,y in tr[k:k+32])/32; opt.zero_grad(); l.backward(); opt.step()
            with torch.no_grad():
                lv=np.mean([loss_of(F,y).item() for F,y in va]); base=np.mean([-math.log(y.mean()) for F,y in va])
                top=np.mean([y[int(torch.argmax(m(torch.tensor(F))))] for F,y in va]); rnd=np.mean([y.mean() for F,y in va])
            print(f"epoch {ep+1}: held-out loss {lv:.3f} (random choice {base:.3f}); top pick is in the true string {top:.1%} (random {rnd:.1%})",flush=True)
        torch.save(m.state_dict(),'out/insert_scorer.pt')
    else:
        mode=cmd; tries=int(sys.argv[2]); nsk=int(sys.argv[3]); temp=float(sys.argv[4])
        skels=[k for k,_ in train_skel.most_common(nsk)]
        with Pool(4) as p: r=p.map(grow,[(sk,s,tries,mode,temp) for sk in skels for s in range(4)],chunksize=1)
        sols=[s for o,_ in r for s in o]; miss=[m for _,ms in r for m in ms]; d=set(sols)
        for s in d: assert evaluate(s,N).valid and len(s)==872
        solved_sk=sum(1 for i in range(len(skels)) if any(r[i*4+j][0] for j in range(4)))
        print(f"{mode} temp={temp}: {len(skels)} skeleton(s) x {tries*4} runs: complete {len(sols)}/{len(miss)} ({100*len(sols)/len(miss):.2f}%), distinct optima {len(d)}, in training {len(d&trainset)}, held-out {len((d&allset)-trainset)}, not in known list {len(d-allset)}, skeletons completed {solved_sk}; median missing {sorted(miss)[len(miss)//2]} [{time.time()-t:.0f}s]",flush=True)
        pickle.dump(sorted(d),open(f'out/grow_{mode}_{nsk}_{temp}.pkl','wb'))
