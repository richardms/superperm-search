import sys, lzma, time, random, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from superperm.wordgen import *
from superperm.wordsearch import *
from superperm import evaluate
from multiprocessing import Pool
N=6; BUDGET=147
L=[l.strip() for l in lzma.open(ROOT/'data/known/n6_minimal_872_all45116.txt.xz','rt')]
rng=random.Random(2026); idx=list(range(len(L))); rng.shuffle(idx)
TRAIN=[L[i] for i in idx[:5000]]; trainset=set(TRAIN); allset=set(L)
seqs=[]
for s in TRAIN:
    ws=to_words(s,N)
    try: replay(ws,N); seqs.append(ws)
    except ValueError: pass
vocab=sorted({w for s in seqs for w in s[1:]})
MODELS={'uniform':lambda:UniformModel(vocab),'unigram':lambda:NGramModel(seqs,0),'2-gram':lambda:NGramModel(seqs,1),'4-gram':lambda:NGramModel(seqs,3),'8-gram':lambda:NGramModel(seqs,7),'16-gram':lambda:NGramModel(seqs,15)}
_m={}
def job(a):
    name,seed,maxn,temp=a
    if name not in _m: _m[name]=MODELS[name]()
    r=random.Random(seed)
    s,nodes,best=search(_m[name],N,BUDGET,('',5),maxn,r,temp)
    return name,s,nodes,best
if __name__=='__main__':
    names=sys.argv[1].split(','); trials=int(sys.argv[2]); maxn=int(sys.argv[3]); temp=float(sys.argv[4])
    print("train seqs",len(seqs),"vocab",len(vocab),vocab)
    with Pool(4) as p:
        res=p.map(job,[(nm,s,maxn,temp) for nm in names for s in range(trials)],chunksize=1)
    for nm in names:
        rs=[r for r in res if r[0]==nm]; sol=[r[1] for r in rs if r[1]]
        for s in sol: assert evaluate(s,N).valid and len(s)==872
        d=set(sol)
        print(f"{nm:8s} solved {len(sol)}/{len(rs)}  distinct {len(d)}  in train {len(d&trainset)}  held-out {len((d&allset)-trainset)}  not in list {len(d-allset)}  median nodes(solved) {sorted(r[2] for r in rs if r[1])[len(sol)//2] if sol else '-'}  mean best perms {sum(r[3] for r in rs)/len(rs):.0f}")
