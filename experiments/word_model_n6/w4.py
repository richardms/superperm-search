import sys, lzma, time, random, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
import torch
from superperm.wordgen import *
from superperm.wordsearch import *
from superperm.wordmodel import *
from superperm import evaluate
from multiprocessing import Pool
N=6; BUDGET=147
L=[l.strip() for l in lzma.open(ROOT/'data/known/n6_minimal_872_all45116.txt.xz','rt')]
rng=random.Random(2026); idx=list(range(len(L))); rng.shuffle(idx)
TRAIN=[L[i] for i in idx[:5000]]; trainset=set(TRAIN); allset=set(L)
def canon_rev(s):
    from superperm.tokens import canonical
    return canonical(s[::-1],N)
seqs=[]
for s in TRAIN:
    ws=to_words(s,N)
    try: replay(ws,N); seqs.append(ws)
    except ValueError: pass
vocab=sorted({w for s in seqs for w in s[1:]})
class TModel:
    def __init__(self,path):
        torch.set_num_threads(1)
        ck=torch.load(path); self.v=Vocab(ck['words']); self.m=WordTransformer(self.v.size); self.m.load_state_dict(ck['state']); self.m.eval()
        self.cands=[w for w in self.v.words if w[0]!='']
        self.ids=torch.tensor([self.v.index[w] for w in self.cands])
    @torch.no_grad()
    def __call__(self,hist):
        x=torch.tensor([[self.v.index[w] for w in hist]])
        lp=torch.log_softmax(self.m(x)[0,-1],-1)[self.ids].tolist()
        return dict(zip(self.cands,lp))
MODELS={'uniform':lambda:UniformModel(vocab),'unigram':lambda:NGramModel(seqs,0),'4-gram':lambda:NGramModel(seqs,3),'8-gram':lambda:NGramModel(seqs,7),'12-gram':lambda:NGramModel(seqs,11),'transformer':lambda:TModel('out/wt_n6_5k.pt')}
_m={}
def job(a):
    name,seed,maxn,temp,mode=a
    if name not in _m: _m[name]=MODELS[name]()
    r=random.Random(seed)
    if mode=='dfs':
        s,nodes,best=search(_m[name],N,BUDGET,('',5),maxn,r,temp)
    else:   # pure rollout: sample among legal words, stop at first dead end
        b=Builder(N,BUDGET); b.push(('',5)); hist=[('',5)]; nodes=1
        while not b.done:
            lp=_m[name](hist); legal=[]
            for w,l in lp.items():
                if b.push(w): b.pop(); legal.append((w,l))
            if not legal: break
            mx=max(l for _,l in legal); ws=[math.exp((l-mx)/temp) for _,l in legal]
            w=r.choices([w for w,_ in legal],ws)[0]; b.push(w); hist.append(w); nodes+=1
        s=b.string() if b.done else None; best=len(b.seen)
    return name,s,nodes,best
if __name__=='__main__':
    mode=sys.argv[1]; names=sys.argv[2].split(','); trials=int(sys.argv[3]); maxn=int(sys.argv[4]); temp=float(sys.argv[5])
    t=time.time()
    with Pool(4) as p:
        res=p.map(job,[(nm,s,maxn,temp,mode) for nm in names for s in range(trials)],chunksize=1)
    print(f"mode={mode} trials={trials} max_nodes={maxn} temp={temp}  [{time.time()-t:.0f}s]")
    for nm in names:
        rs=[r for r in res if r[0]==nm]; sol=[r[1] for r in rs if r[1]]
        for s in sol: assert evaluate(s,N).valid and len(s)<=872
        d=set(sol); new=d-trainset; newrev={s for s in new if canon_rev(s) not in trainset}
        bp=sorted(r[3] for r in rs)
        print(f"{nm:12s} solved {len(sol)}/{len(rs)}  distinct {len(d)}  in train {len(d&trainset)}  held-out {len(new)} (also new up to reversal {len(newrev)})  not in list {len(d-allset)}  perms reached: median {bp[len(bp)//2]} max {bp[-1]}  nodes median {sorted(r[2] for r in rs)[len(rs)//2]}",flush=True)
