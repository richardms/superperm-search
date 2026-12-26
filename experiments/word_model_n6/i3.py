import sys, lzma, time, random, pickle
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT)); Path('out').mkdir(exist_ok=True)
from superperm.insertgen import *
from superperm import evaluate
from collections import Counter, defaultdict
from multiprocessing import Pool
N=6
L=[l.strip() for l in lzma.open(ROOT/'data/known/n6_minimal_872_all45116.txt.xz','rt')]
rng=random.Random(2026); idx=list(range(len(L))); rng.shuffle(idx)
res=pickle.load(open('out/skeletons_n6.pkl','rb'))
train_idx=set(idx[:5000]); trainset={L[i] for i in train_idx}; allset=set(L)
train_skel=Counter(res[i][0] for i in train_idx if res[i] and len(res[i])==2)
all_skel=Counter(r[0] for r in res if r and len(r)==2)
def key(p):
    j=p.index(0); return p[j:]+p[:j]
def dfs(a):
    skel,seed,maxn,rule=a
    r=random.Random(seed); g=Grower(string_to_perms(skel,N)); nodes=0; best=g.missing
    def choices():
        o=sorted(g.options()); r.shuffle(o)
        if rule=='any' or not o: return o
        by=defaultdict(list)
        for q in o:
            for k in {key(p) for p in detour(q)[::N]}: by[k].append(q)
        k=min(by,key=lambda k:(len(by[k]),r.random()))
        return by[k]
    stack=[choices()]; path=[]
    while stack and nodes<maxn:
        if stack[-1]:
            q=stack[-1].pop(); g.insert(q); path.append(q); nodes+=1; best=min(best,g.missing)
            if g.missing==0: return g.string(),nodes,best
            stack.append(choices())
        else:
            stack.pop()
            if path: g.remove(path.pop())
    return None,nodes,best
if __name__=='__main__':
    rule=sys.argv[1]; trials=int(sys.argv[2]); maxn=int(sys.argv[3]); nsk=int(sys.argv[4]); t=time.time()
    skels=[k for k,_ in train_skel.most_common(nsk)]
    with Pool(4) as p: r=p.map(dfs,[(sk,s,maxn,rule) for sk in skels for s in range(trials)],chunksize=1)
    sols=[s for s,_,_ in r if s]; d=set(sols); nd=sorted(n for s,n,_ in r if s)
    for s in d: assert evaluate(s,N).valid and len(s)==872
    new=d-trainset
    per=[sum(1 for s,_,_ in r[i*trials:(i+1)*trials] if s) for i in range(len(skels))]
    print(f"insertion dfs rule={rule} max_nodes={maxn} skeletons={len(skels)} x {trials} runs: solved {len(sols)}/{len(r)}, distinct optima {len(d)}, in training {len(d&trainset)}, held-out {len(new)}, not in known list {len(d-allset)}; nodes to solve median {nd[len(nd)//2] if nd else '-'}; skeletons with a solve {sum(1 for x in per if x)}; best missing median {sorted(b for _,_,b in r)[len(r)//2]} [{time.time()-t:.0f}s]",flush=True)
    pickle.dump(sorted(d),open(f'out/insdfs_{rule}_{maxn}_{nsk}.pkl','wb'))
