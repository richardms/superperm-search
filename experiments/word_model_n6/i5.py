"""Third level as an unordered set of 2-cycles (fragments may grow apart and join later)."""
import sys, lzma, time, random, pickle, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT)); Path('out').mkdir(exist_ok=True)
from superperm.insertgen import *
from superperm import evaluate
from collections import Counter, defaultdict
from itertools import permutations
from multiprocessing import Pool
N=6
L=[l.strip() for l in lzma.open(ROOT/'data/known/n6_minimal_872_all45116.txt.xz','rt')]
rng=random.Random(2026); idx=list(range(len(L))); rng.shuffle(idx)
res=pickle.load(open('out/skeletons_n6.pkl','rb'))
train_idx=idx[:5000]; trainset={L[i] for i in train_idx}; allset=set(L)
train_skel=Counter(res[i][0] for i in train_idx if res[i] and len(res[i])==2)
all_skel=Counter(r[0] for r in res if r and len(r)==2)
def key(p):
    j=p.index(0); return p[j:]+p[:j]
HOST={}                      # (cycle, two-cycle) -> host perm in that cycle
for q in permutations(range(N)):
    t=frozenset(key(p) for p in detour(q)[::N])|{key(q)}
    HOST[(key(q),t)]=q
TWO=sorted({t for _,t in HOST},key=sorted); BY=defaultdict(list)
for i,t in enumerate(TWO):
    for c in t: BY[c].append(i)
CYC=sorted(BY)
def attempt(skel_perms, r, rule):
    seq=skel_perms; S={key(p) for p in seq}
    okhost={q for i,q in enumerate(seq[:-1]) if seq[i+1]==rot(q)}
    grp={c:c for c in CYC}; root=next(iter(S))
    for c in S: grp[c]=root
    members=defaultdict(set)
    for c in CYC: members[grp[c]].add(c)
    def usable(i):
        t=TWO[i]; gs=[grp[c] for c in t]
        if len(set(gs))<5: return False
        for c in t:
            if c in S and HOST[(c,t)] not in okhost: return False
        return True
    live={i for i in range(len(TWO)) if usable(i)}; chosen=[]
    while len(members)>1:
        if not live: return None,len(members)
        if rule=='random': pick=r.choice(sorted(live))
        else:
            cnt=Counter()
            for i in live:
                for c in TWO[i]: cnt[grp[c]]+=1
            if any(cnt[g]==0 for g in members): return None,len(members)
            g=min(members,key=lambda g:(cnt[g],r.random()))
            pick=r.choice(sorted(i for i in live if any(grp[c]==g for c in TWO[i])))
        t=TWO[pick]; gs=[grp[c] for c in t]; tgt=gs[0]; touched=set()
        for g in gs[1:]:
            for c in members.pop(g): grp[c]=tgt; members[tgt].add(c)
        chosen.append(pick)
        for c in members[tgt]: touched.update(BY[c])
        live-={i for i in touched if i in live and not usable(i)}
        live.discard(pick)
    return chosen,1
def build(skel_perms, chosen):
    g=Grower(skel_perms); todo=[TWO[i] for i in chosen]; cov={key(p) for p in g.seq}
    while todo:
        prog=False
        for t in list(todo):
            inside=[c for c in t if c in cov]
            if len(inside)==1:
                q=HOST[(inside[0],t)]
                if q not in g.hosts: return None
                g.insert(q); cov|=t; todo.remove(t); prog=True
        if not prog: return None
    return g.string()
def work(a):
    skel,seed,tries,rule=a
    r=random.Random(seed); base=string_to_perms(skel,N); sols=[]; left=[]; bad=0
    for _ in range(tries):
        ch,l=attempt(base,r,rule); left.append(l)
        if ch is not None:
            s=build(base,ch)
            if s is None: bad+=1
            else: sols.append(s)
    return sols,left,bad
if __name__=='__main__':
    rule=sys.argv[1]; tries=int(sys.argv[2]); nsk=int(sys.argv[3]); t=time.time()
    print("two-cycles",len(TWO),"1-cycles",len(CYC))
    skels=[k for k,_ in train_skel.most_common(nsk)]
    with Pool(4) as p: r=p.map(work,[(sk,s,tries,rule) for sk in skels for s in range(4)],chunksize=1)
    sols=[s for o,_,_ in r for s in o]; left=[m for _,ms,_ in r for m in ms]; d=set(sols); bad=sum(b for *_,b in r)
    for s in d: assert evaluate(s,N).valid and len(s)==872, len(s)
    solved_sk=sum(1 for i in range(len(skels)) if any(r[i*4+j][0] for j in range(4)))
    cover=sum(all_skel[k] for k in skels)
    print(f"rule={rule}: {len(skels)} skeleton(s) x {tries*4} attempts: complete {len(sols)}/{len(left)} ({100*len(sols)/len(left):.1f}%), build failures {bad}, distinct optima {len(d)}, in training {len(d&trainset)}, held-out {len((d&allset)-trainset)}, not in known list {len(d-allset)}; skeletons completed {solved_sk}/{len(skels)} (these skeletons carry {cover} of the 45,076 optima) [{time.time()-t:.0f}s]",flush=True)
    pickle.dump(sorted(d),open(f'out/set_{rule}_{nsk}_{tries}.pkl','wb'))
