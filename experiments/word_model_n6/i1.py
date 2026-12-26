import sys, lzma, time, random, pickle
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT)); Path('out').mkdir(exist_ok=True)
from superperm.wordgen import *
from superperm.insertgen import *
from superperm import evaluate
from collections import Counter
from multiprocessing import Pool
N=6;BUDGET=147
VOCAB=[('23', 3), ('23', 7), ('234', 2), ('234', 6), ('3', 3), ('3', 6), ('3', 7), ('34', 2), ('34', 3), ('34', 5), ('34', 6), ('4', 1), ('4', 2), ('4', 3), ('4', 4), ('4', 5), ('4', 6)]
L=[l.strip() for l in lzma.open(ROOT/'data/known/n6_minimal_872_all45116.txt.xz','rt')]
def sk(s):
    ws=to_words(s,N)
    try: replay(ws,N)
    except ValueError: return None
    r=split_levels(ws,N,BUDGET,VOCAB)
    if r is None: return None
    skel,hosts=r
    g=Grower(skel)
    for q in hosts:
        if not g.free(q): return ('bad',)
        g.insert(q)
    if g.string()!=s: return ('mismatch',)
    return perms_to_string(skel), len(hosts)
if __name__=='__main__':
    t=time.time()
    with Pool(4) as p: res=p.map(sk,L,chunksize=200)
    pickle.dump(res,open('out/skeletons_n6.pkl','wb'))
    good=[r for r in res if r and len(r)==2]
    print(f"{len(good)}/{len(L)} strings rebuilt exactly as skeleton + detours [{time.time()-t:.0f}s]; other:",Counter(('none' if r is None else r[0]) for r in res if not (r and len(r)==2)))
    c=Counter(r[0] for r in good); print("distinct skeletons:",len(c)," skeleton lengths:",sorted(Counter(len(k) for k in c).items()))
    print("strings per skeleton: top",[v for _,v in c.most_common(10)],"singletons",sum(1 for v in c.values() if v==1))
    print("detours per string:",sorted(Counter(r[1] for r in good).items()))
