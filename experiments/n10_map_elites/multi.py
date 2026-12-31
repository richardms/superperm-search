# tilings that mix several walk classes (length, Q): random sets of SIZE classes, score Q + 2.8 walks <= CAP. multi.py GROUP CAP SEC SIZE SEED
import sys,collections,time,random
from ortools.sat.python import cp_model
from cover import load,write
gn,cap,sec,size,seed=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]);no,h,C=load('m_'+gn);t0=time.time();random.seed(seed)
D=collections.defaultdict(list)
for c in C:D[c[3],c[0]//c[1]].append(c)
K=[k for k in D if k[0]>=30];sc={k:(k[1]+2.8)/k[0] for k in K};R=(112,56),(63,42)
st=collections.Counter();n=0;tri=set()
import itertools
while time.time()-t0<sec:
    w=[2.718**(-(sc[k]-.5)/.06) if sc[k]>.5 else 1 for k in K];ks=set()
    while len(ks)<min(size,len(K)):ks.add(random.choices(K,w)[0])
    if R[0] in ks and R[1] in ks:ks.discard(random.choice(R))
    if min(sc[k] for k in ks)*5040>cap:continue
    X=[c for k in ks for c in D[k]];by=collections.defaultdict(list)
    for i,c in enumerate(X):
        for o in c[5]:by[o].append(i)
    if len(by)<no:st['uncoverable']+=1;tri|=set(itertools.combinations(sorted(ks),3));continue
    M=cp_model.CpModel();x=[M.NewBoolVar('') for _ in X]
    for o in by:M.AddExactlyOne([x[i] for i in by[o]])
    M.Add(sum(int(round(10*(c[0]+2.8*c[1])))*v for c,v in zip(X,x))<=int(cap*10))
    S=cp_model.CpSolver();S.parameters.num_workers=1;S.parameters.max_time_in_seconds=12;r=S.Solve(M);st[S.StatusName(r)]+=1
    if r==3:tri|=set(itertools.combinations(sorted(ks),3))
    if r in(2,4):
        sel=[X[i] for i in range(len(X)) if S.Value(x[i])];k=collections.Counter()
        for s in sel:k[s[3],s[0]//s[1]]+=s[1]
        q=sum(s[0] for s in sel);w=sum(k.values());write(gn,sel,h,f'pl/multi_{gn}_{seed}_{n}.sel');n+=1;print('  %.1f'%(q+2.8*w),gn,'Q',q,'walks',w,dict(k),flush=True)
print(gn,'classes',len(K),'size',size,dict(st),'triples excluded',len(tri),'of',len(K)*(len(K)-1)*(len(K)-2)//6,'%.0fs'%(time.time()-t0),flush=True)
