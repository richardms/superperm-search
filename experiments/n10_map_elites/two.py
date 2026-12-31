# all pairs (and single) of walk classes (length, Q): exact tilings with Q + 2.8 walks <= CAP. two.py GROUPNAME CAP SEC
import sys,collections,time,itertools,numpy as np
from ortools.sat.python import cp_model
from cover import load,write
gn,cap,sec=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]);no,h,C=load('m_'+gn);t0=time.time()
D=collections.defaultdict(list)
for c in C:D[c[3],c[0]//c[1]].append(c)
K=[k for k in D if k[0]>=30 and k[0]!=7]
sc={k:(k[1]+2.8)/k[0] for k in K};L=5040
def ok(ks):
    # some mix of counts reaching the cap and covering all
    if len(ks)==1:return sc[ks[0]]*L<=cap
    return min(sc[k] for k in ks)*L<=cap
jobs=[(sc[k],(k,)) for k in K if ok((k,))]+[(sc[a]+sc[b],(a,b)) for a,b in itertools.combinations(K,2) if ok((a,b))];jobs.sort()
st=collections.Counter();n=0
for _,ks in jobs:
    if time.time()-t0>sec:st['not tried']+=1;continue
    X=[c for k in ks for c in D[k]];by=collections.defaultdict(list)
    for i,c in enumerate(X):
        for o in c[5]:by[o].append(i)
    if len(by)<no:st['uncoverable']+=1;continue
    if len(ks)==2 and False:pass
    M=cp_model.CpModel();x=[M.NewBoolVar('') for _ in X]
    for o in by:M.AddExactlyOne([x[i] for i in by[o]])
    M.Add(sum(int(round(10*(c[0]+2.8*c[1])))*v for c,v in zip(X,x))<=int(cap*10))
    S=cp_model.CpSolver();S.parameters.num_workers=1;S.parameters.max_time_in_seconds=4;r=S.Solve(M);st[S.StatusName(r)]+=1
    if r in(2,4):
        sel=[X[i] for i in range(len(X)) if S.Value(x[i])];k=collections.Counter()
        for s in sel:k[s[3],s[0]//s[1]]+=s[1]
        q=sum(s[0] for s in sel);w=sum(k.values());write(gn,sel,h,f'pl/two_{gn}_{n}.sel');n+=1;print('  %.1f'%(q+2.8*w),gn,'Q',q,'walks',w,dict(k),flush=True)
print(gn,'pairs',len(jobs),dict(st),'%.0fs'%(time.time()-t0),flush=True)
