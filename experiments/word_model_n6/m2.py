import sys, lzma, time, random, math, pickle
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT)); Path('out').mkdir(exist_ok=True)
from superperm.wordgen import *
from superperm.macrogen import *
from superperm.tokens import canonical
from superperm import evaluate
from collections import Counter
from multiprocessing import Pool
N=6;BUDGET=147
VOCAB=[('23', 3), ('23', 7), ('234', 2), ('234', 6), ('3', 3), ('3', 6), ('3', 7), ('34', 2), ('34', 3), ('34', 5), ('34', 6), ('4', 1), ('4', 2), ('4', 3), ('4', 4), ('4', 5), ('4', 6)]
L=[l.strip() for l in lzma.open(ROOT/'data/known/n6_minimal_872_all45116.txt.xz','rt')]
rng=random.Random(2026); idx=list(range(len(L))); rng.shuffle(idx)
TRAIN=[L[i] for i in idx[:5000]]; trainset=set(TRAIN); allset=set(L)
def prior_table(nstr=400):
    """action frequencies by situation (in a promise or not), from training strings"""
    c={True:Counter(),False:Counter()}
    for s in TRAIN[:nstr]:
        ws=to_words(s,N)
        try: replay(ws,N)
        except ValueError: continue
        a=parse(ws,N,BUDGET,VOCAB)
        if not a: continue
        m=MacroBuilder(N,BUDGET,VOCAB)
        for x in a:
            if m.b.depth>0:
                inf=bool(m.frames)
                key=(x[0],x[1],x[2]) if not inf else ('full' if not x[2] else 'detour')
                c[inf][key]+=1
            m.push(x)
    return c
_prior=None
def run(a):
    seed,mode,maxn,temp=a
    global _prior
    if mode=='prior' and _prior is None: _prior=pickle.load(open('out/macro_prior.pkl','rb'))
    r=random.Random(seed); m=MacroBuilder(N,BUDGET,VOCAB); m.push(('',5,False)); nodes=1; best=len(m.b.seen)
    def kids():
        c=m.candidates()
        if mode=='prior':
            inf=bool(m.frames); tab=_prior[inf]; tot=sum(tab.values())
            if inf:
                nd=max(1,len(c)-1)
                sc=[math.log((tab['full'] if not x[2] else tab['detour']/nd)/tot+1e-6) for x in c]
            else: sc=[math.log(tab.get(x,0)/tot+1e-4) for x in c]
        else: sc=[0.0]*len(c)
        sc=[s-temp*math.log(-math.log(r.random()+1e-300)+1e-300) for s in sc]
        return [x for _,x in sorted(zip(sc,c))]
    stack=[kids()]
    while stack and nodes<maxn:
        pushed=False
        while stack[-1]:
            x=stack[-1].pop()
            if m.push(x): pushed=True; break
        if pushed:
            nodes+=1; best=max(best,len(m.b.seen))
            if m.done: return m.string(),nodes,best
            stack.append(kids())
        else:
            stack.pop()
            if m.b.depth>1: m.pop()
            else: break
    return None,nodes,best
if __name__=='__main__':
    mode=sys.argv[1]; trials=int(sys.argv[2]); maxn=int(sys.argv[3]); temp=float(sys.argv[4]); t=time.time()
    if mode=='prior':
        import os
        if not os.path.exists('out/macro_prior.pkl'): pickle.dump(prior_table(),open('out/macro_prior.pkl','wb'))
    with Pool(4) as p: res=p.map(run,[(s,mode,maxn,temp) for s in range(trials)],chunksize=1)
    sol=[s for s,_,_ in res if s]; d=set(sol); bp=sorted(x for _,_,x in res); nd=sorted(n for s,n,_ in res if s)
    for s in d: assert evaluate(s,N).valid and len(s)==872, len(s)
    new=(d&allset)-trainset; newrev={s for s in new if canonical(s[::-1],N) not in trainset}
    print(f"macro dfs {mode} temp={temp} max_nodes={maxn}: solved {len(sol)}/{trials} distinct {len(d)} in train {len(d&trainset)} held-out {len(new)} (new up to reversal {len(newrev)}) not in list {len(d-allset)} | perms reached median {bp[len(bp)//2]} max {bp[-1]} | nodes to solve median {nd[len(nd)//2] if nd else '-'} [{time.time()-t:.0f}s]",flush=True)
    pickle.dump(sorted(d),open(f'out/macro_{mode}_{maxn}_{temp}.pkl','wb'))
