import sys, lzma, random, time, pickle, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT)); Path('out').mkdir(exist_ok=True)
import torch
from superperm.wordgen import *
from superperm.wordmodel import *
from superperm.wordsearch import NGramModel
torch.set_num_threads(4); torch.manual_seed(0)
N=6
L=[l.strip() for l in lzma.open(ROOT/'data/known/n6_minimal_872_all45116.txt.xz','rt')]
rng=random.Random(2026); idx=list(range(len(L))); rng.shuffle(idx)
ntrain=int(sys.argv[1]); epochs=int(sys.argv[2]); tag=sys.argv[3]
def seqs_of(strs):
    out=[]
    for s in strs:
        ws=to_words(s,N)
        try: replay(ws,N); out.append(ws)
        except ValueError: pass
    return out
tr=seqs_of([L[i] for i in idx[:ntrain]]); va=seqs_of([L[i] for i in idx[-500:]])
vocab=Vocab([w for s in tr+va for w in s])
m=WordTransformer(vocab.size)
print("params",sum(p.numel() for p in m.parameters()),"train",len(tr),"vocab",vocab.size,flush=True)
# n-gram reference in the same units
for k in (0,1,3,7):
    ng=NGramModel(tr,k); tot=0
    for s in va[:200]:
        for i in range(1,len(s)): tot-=ng(s[:i])[s[i]]/math.log(2) if s[i] in ng.vocab else -20
    print(f"{k+1}-gram held-out bits/string (words after the first) {tot/200:.1f}",flush=True)
t=time.time()
train(m,[vocab.encode(s) for s in tr],epochs,val=[vocab.encode(s) for s in va],log=lambda x:print(x,f"[{time.time()-t:.0f}s]",flush=True))
torch.save({'state':m.state_dict(),'words':vocab.words},f'out/wt_{tag}.pt')
