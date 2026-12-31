# improve a plan by re-tiling: imp.py TAG GROUPNAME PLAN SEC WORKERS PRICE SEVENPRICE(-1 = none allowed) SEED
import sys,collections,itertools
from ortools.sat.python import cp_model
from cover import load,write
t,gn,pl,sec,wk,pr,p7,seed=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),int(sys.argv[5]),float(sys.argv[6]),float(sys.argv[7]),int(sys.argv[8])
no,h,C=load(t)
if p7<0:C=[c for c in C if c[3]!=7]
R={}
for l in open(pl):
    a,v=l.split()
    if v!='0':R[a]=v
g=lambda x,v:x[1:7]+x[0]+x[7] if v=='8' else x[int(v)+1:]+x[:int(v)-1]+x[int(v)]+x[int(v)-1]
def inn(c):
    x=c[2];u=c[4]
    for i in range(c[3]):
        v=u[i%len(u)]
        if R.get(x)!=v:return False
        x=g(x,v)
    return True
M=cp_model.CpModel();x=[M.NewBoolVar('') for _ in C];by=collections.defaultdict(list);cov=set();nh=0;hv=0
cost=[int(round(10*(c[0]+(p7 if c[3]==7 else pr)*c[1]))) for c in C]
for i,c in enumerate(C):
    for o in c[5]:by[o].append(x[i])
    k=not(cov&set(c[5])) and inn(c)
    if k:cov|=set(c[5]);nh+=1;hv+=cost[i]
    M.AddHint(x[i],k)
for o in range(no):M.AddExactlyOne(by[o])
M.Minimize(sum(c*v for c,v in zip(cost,x)));S=cp_model.CpSolver();S.parameters.num_workers=wk;S.parameters.max_time_in_seconds=sec;S.parameters.random_seed=seed
st=S.Solve(M);print(t,pl[-14:],len(C),'hint covers',len(cov),'of',no,hv/10,S.StatusName(st),end=' ')
if st in(2,4):
    sel=[C[i] for i in range(len(C)) if S.Value(x[i])];k=collections.Counter()
    for s in sel:k[s[3],s[0]//s[1]]+=s[1]
    print('->',S.ObjectiveValue()/10,'bound %.0f'%(S.BestObjectiveBound()/10),'Q',sum(s[0] for s in sel),dict(k));write(gn,sel,h,f'pl/imp_{t}_{seed}.sel')
else:print()
