"""Learned choice of 2-cycles (set formulation) vs the most-constrained hand rule, n=6."""
import sys, time, random, pickle, math
import numpy as np, torch, torch.nn as nn
from i5 import *
from superperm.wordgen import to_words, replay
BUDGET=147
VOCAB=[('23', 3), ('23', 7), ('234', 2), ('234', 6), ('3', 3), ('3', 6), ('3', 7), ('34', 2), ('34', 3), ('34', 5), ('34', 6), ('4', 1), ('4', 2), ('4', 3), ('4', 4), ('4', 5), ('4', 6)]
TIDX={t:i for i,t in enumerate(TWO)}
NF=14
class S:
    def __init__(s,seq):
        s.S={key(p) for p in seq}; s.okhost={q for i,q in enumerate(seq[:-1]) if seq[i+1]==rot(q)}
        s.grp={c:c for c in CYC}; root=next(iter(s.S))
        for c in s.S: s.grp[c]=root
        s.members=defaultdict(set)
        for c in CYC: s.members[s.grp[c]].add(c)
        s.live={i for i in range(len(TWO)) if s.usable(i)}; s.chosen=[]
    def usable(s,i):
        t=TWO[i]
        if len({s.grp[c] for c in t})<5: return False
        return all(HOST[(c,t)] in s.okhost for c in t if c in s.S)
    def pick(s,i):
        t=TWO[i]; gs=[s.grp[c] for c in t]; tgt=gs[0]; touched=set()
        for g in gs[1:]:
            for c in s.members.pop(g): s.grp[c]=tgt; s.members[tgt].add(c)
        s.chosen.append(i)
        for c in s.members[tgt]: touched.update(BY[c])
        s.live-={j for j in touched if j in s.live and not s.usable(j)}; s.live.discard(i)
    def feats(s,opts):
        cnt=Counter()
        for i in opts:
            for c in TWO[i]: cnt[s.grp[c]]+=1
        ng=len(s.members); zero=sum(1 for g in s.members if cnt[g]==0)
        F=np.zeros((len(opts),NF),np.float32)
        for k,i in enumerate(opts):
            gs=[s.grp[c] for c in TWO[i]]
            a=sorted(cnt[g] for g in gs); sz=sorted(len(s.members[g]) for g in gs)
            F[k]=[a[0]/6,a[1]/6,a[2]/6,a[3]/6,a[4]/6, sz[0]/20,sz[1]/20,sz[2]/20,sz[3]/20,sz[4]/100, sum(x==1 for x in a)/5, len(opts)/100, ng/100, zero/5]
        return F
def true_set(s):
    ws=to_words(s,N)
    try: replay(ws,N)
    except ValueError: return None
    r=split_levels(ws,N,BUDGET,VOCAB)
    if r is None: return None
    skel,hosts=r
    return skel,{TIDX[frozenset(key(p) for p in detour(q)[::N])|{key(q)}] for q in hosts}
def examples(a):
    s,seed=a; r=true_set(s)
    if r is None: return []
    skel,H=r; st=S(skel); rr=random.Random(seed); out=[]
    while len(st.members)>1:
        o=sorted(st.live); y=np.array([i in H for i in o],np.float32)
        if y.sum()==0: break
        if y.sum()<len(o): out.append((st.feats(o),y))
        st.pick(rr.choice([i for i in o if i in H]))
    return out
class Scorer(nn.Module):
    def __init__(s): super().__init__(); s.net=nn.Sequential(nn.Linear(NF,64),nn.ReLU(),nn.Linear(64,64),nn.ReLU(),nn.Linear(64,1))
    def forward(s,x): return s.net(x).squeeze(-1)
_m=None
def work2(a):
    skel,seed,tries,temp=a
    global _m
    if _m is None:
        torch.set_num_threads(1); _m=Scorer(); _m.load_state_dict(torch.load('out/set_scorer.pt')); _m.eval()
    r=random.Random(seed); base=string_to_perms(skel,N); sols=[]; left=[]
    for _ in range(tries):
        st=S(base)
        while len(st.members)>1 and st.live:
            o=sorted(st.live)
            with torch.no_grad(): sc=_m(torch.tensor(st.feats(o))).tolist()
            mx=max(sc); p=[math.exp((x-mx)/temp) for x in sc]
            st.pick(r.choices(o,p)[0])
        left.append(len(st.members))
        if len(st.members)==1:
            s=build(base,st.chosen)
            if s: sols.append(s)
    return sols,left,0
if __name__=='__main__':
    cmd=sys.argv[1]; t=time.time()
    if cmd=='train':
        ntr=int(sys.argv[2])
        with Pool(4) as p: data=[e for es in p.map(examples,[(L[i],i) for i in train_idx[:ntr]],chunksize=8) for e in es]
        print("decision points",len(data),f"[{time.time()-t:.0f}s]",flush=True)
        random.Random(0).shuffle(data); nv=len(data)//10; va,tr=data[:nv],data[nv:]
        torch.manual_seed(0); m=Scorer(); opt=torch.optim.Adam(m.parameters(),1e-3)
        def loss_of(F,y):
            lp=torch.log_softmax(m(torch.tensor(F)),0); return -torch.logsumexp(lp[torch.tensor(y)>0],0)
        for ep in range(5):
            random.Random(ep).shuffle(tr)
            for k in range(0,len(tr),32):
                l=sum(loss_of(F,y) for F,y in tr[k:k+32])/32; opt.zero_grad(); l.backward(); opt.step()
            with torch.no_grad():
                top=np.mean([y[int(torch.argmax(m(torch.tensor(F))))] for F,y in va]); rnd=np.mean([y.mean() for F,y in va])
            print(f"epoch {ep+1}: top pick is in the true set {top:.1%} (random pick {rnd:.1%})",flush=True)
        torch.save(m.state_dict(),'out/set_scorer.pt')
    else:
        tries=int(sys.argv[2]); nsk=int(sys.argv[3]); temp=float(sys.argv[4])
        skels=[k for k,_ in train_skel.most_common(nsk)]
        with Pool(4) as p: r=p.map(work2,[(sk,s,tries,temp) for sk in skels for s in range(4)],chunksize=1)
        sols=[s for o,_,_ in r for s in o]; left=[m for _,ms,_ in r for m in ms]; d=set(sols)
        for s in d: assert evaluate(s,N).valid and len(s)==872
        solved_sk=sum(1 for i in range(len(skels)) if any(r[i*4+j][0] for j in range(4)))
        print(f"model temp={temp}: {len(skels)} skeleton(s) x {tries*4} attempts: complete {len(sols)}/{len(left)} ({100*len(sols)/len(left):.1f}%), distinct optima {len(d)}, in training {len(d&trainset)}, held-out {len((d&allset)-trainset)}, not in known list {len(d-allset)}; skeletons completed {solved_sk}/{len(skels)} [{time.time()-t:.0f}s]",flush=True)
        pickle.dump(sorted(d),open(f'out/setmodel_{nsk}_{tries}_{temp}.pkl','wb'))
