# tilings without 7-row walks: least Q + 2.8 walks, then many different ones up to CAP. enum.py TAG GROUPNAME SEC WORKERS CAP(0: only the least) SEED
import sys,collections,time,random
from ortools.sat.python import cp_model
from cover import load,write
t,gn,sec,wk,cap,seed=sys.argv[1],sys.argv[2],float(sys.argv[3]),int(sys.argv[4]),float(sys.argv[5]),int(sys.argv[6])
no,h,C=load(t);C=[c for c in C if c[3]!=7]
M=cp_model.CpModel();x=[M.NewBoolVar('') for _ in C];by=collections.defaultdict(list)
for i,c in enumerate(C):
    for o in c[5]:by[o].append(x[i])
if len(by)<no:print(t,'no tiling');sys.exit()
for o in by:M.AddExactlyOne(by[o])
cost=[int(round(10*(q+2.8*w))) for q,w,*_ in C];t0=time.time()
def run(M,s,hint=None):
    S=cp_model.CpSolver();S.parameters.num_workers=wk;S.parameters.max_time_in_seconds=s;S.parameters.random_seed=seed
    st=S.Solve(M);return st,S
if not cap:
    M.Minimize(sum(c*v for c,v in zip(cost,x)));st,S=run(M,sec)
    if st not in(2,4):print(t,S.StatusName(st));sys.exit()
    sel=[C[i] for i in range(len(C)) if S.Value(x[i])];k=collections.Counter()
    for s in sel:k[s[3],s[0]//s[1]]+=s[1]
    print(t,S.StatusName(st),'score %.1f bound %.1f'%(S.ObjectiveValue()/10,S.BestObjectiveBound()/10),'Q',sum(s[0] for s in sel),'walks',sum(k.values()),dict(k),flush=True);write(gn,sel,h,f'co/least_{t}.sel')
else:
    M.Add(sum(c*v for c,v in zip(cost,x))<=int(cap*10));n=0;K=collections.Counter()
    while time.time()-t0<sec:
        random.seed(seed*1000+n);M.ClearObjective() if hasattr(M,'ClearObjective') else None
        M.Minimize(sum(random.randrange(100)*v for v in x));S=cp_model.CpSolver();S.parameters.num_workers=wk;S.parameters.max_time_in_seconds=min(20,max(1,sec-(time.time()-t0)));S.parameters.random_seed=seed+n
        st=S.Solve(M)
        if st not in(2,4):print(t,S.StatusName(st),'after',n);break
        I=[i for i in range(len(C)) if S.Value(x[i])];sel=[C[i] for i in I];M.Add(sum(x[i] for i in I)<=len(I)-1);k=collections.Counter()
        for s in sel:k[s[3],s[0]//s[1]]+=s[1]
        K[sum(s[0] for s in sel),tuple(sorted(k.items()))]+=1;write(gn,sel,h,f'pl/{t}_{seed}_{n}.sel');n+=1
    print(t,n,'plans');[print('  ',a,b) for a,b in K.items()]
