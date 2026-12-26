import sys, lzma, time, random, pickle
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT)); Path('out').mkdir(exist_ok=True)
from superperm.insertgen import *
from superperm.tokens import canonical
from superperm import evaluate
from collections import Counter
from multiprocessing import Pool
N=6
L=[l.strip() for l in lzma.open(ROOT/'data/known/n6_minimal_872_all45116.txt.xz','rt')]
rng=random.Random(2026); idx=list(range(len(L))); rng.shuffle(idx)
res=pickle.load(open('out/skeletons_n6.pkl','rb'))
train_idx=set(idx[:5000]); trainset={L[i] for i in train_idx}; allset=set(L)
train_skel=Counter(res[i][0] for i in train_idx if res[i] and len(res[i])==2)
all_skel=Counter(r[0] for r in res if r and len(r)==2)
def greedy(a):
    skel,seed,tries=a
    r=random.Random(seed); base=string_to_perms(skel,N); out=[]; miss=[]
    for _ in range(tries):
        g=Grower(base)
        while True:
            o=g.options()
            if not o: break
            g.insert(r.choice(sorted(o)))
        miss.append(g.missing)
        if g.missing==0: out.append(g.string())
    return out,miss
if __name__=='__main__':
    t=time.time()
    print("skeletons in the 5,000 training strings:",len(train_skel),"; share of ALL optima whose skeleton is among them: %.1f%%"%(100*sum(v for k,v in all_skel.items() if k in train_skel)/sum(all_skel.values())))
    top=train_skel.most_common(1)[0][0]; print("commonest skeleton:",len(top),"letters,",len(string_to_perms(top,N)),"permutations;",all_skel[top],"optima use it")
    tries=int(sys.argv[1])
    with Pool(4) as p: r=p.map(greedy,[(top,s,tries//8) for s in range(8)])
    sols=[s for o,_ in r for s in o]; miss=[m for _,ms in r for m in ms]; d=set(sols)
    for s in list(d)[:200]: assert evaluate(s,N).valid and len(s)==872
    new=d-trainset
    print(f"unguided random insertion on that skeleton: {len(sols)}/{len(miss)} runs complete ({100*len(sols)/len(miss):.1f}%), distinct optima {len(d)}, in training set {len(d&trainset)}, held-out {len(new)}, not in the known list {len(d-allset)}; permutations missing at stall: {sorted(Counter(miss).items())[:8]} [{time.time()-t:.0f}s]")
    pickle.dump(sorted(d),open('out/insert_top.pkl','wb'))
