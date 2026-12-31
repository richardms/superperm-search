# exact cover of loop orbits by blocks; score (units of h letters) cost + 7*parts/h. cov11.py COLS CAP SEC WORKERS SEED [OUT]
import sys,collections,time
from ortools.sat.python import cp_model
from ortools.linear_solver import pywraplp
f,cap,sec,wk,seed=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]);out=sys.argv[6] if len(sys.argv)>6 else None
F=open(f);no,h=map(int,F.readline().split());C=[]
for l in F:
    z=l.split();C.append((int(z[0]),int(z[1]),z[2],int(z[3]),z[4],tuple(map(int,z[5:]))))
sc=[1000*c[0]+7000*c[1]//h for c in C];by=collections.defaultdict(list)
for i,c in enumerate(C):
    for o in c[5]:by[o].append(i)
t=time.time();S=pywraplp.Solver.CreateSolver('GLOP');r=[S.Constraint(1,1) for _ in range(no)];ob=S.Objective();ob.SetMinimization()
for i,c in enumerate(C):
    v=S.NumVar(0,1,'');ob.SetCoefficient(v,sc[i]/1000)
    for o in c[5]:r[o].SetCoefficient(v,1)
S.SetTimeLimit(60000);s=S.Solve();print('columns',len(C),'LP',s,'%.2f'%ob.Value(),'%.0fs'%(time.time()-t),flush=True)
if sec>0:
    M=cp_model.CpModel();x=[M.NewBoolVar('') for _ in C]
    for o in range(no):M.AddExactlyOne([x[i] for i in by[o]])
    M.Minimize(sum(s*v for s,v in zip(sc,x)))
    if cap:M.Add(sum(s*v for s,v in zip(sc,x))<=int(cap*1000))
    S=cp_model.CpSolver();S.parameters.num_workers=wk;S.parameters.max_time_in_seconds=sec;S.parameters.random_seed=seed
    r=S.Solve(M);print(S.StatusName(r),end=' ')
    if r in(2,4):
        k=collections.Counter((c[0],c[1],c[3]) for c,v in zip(C,x) if S.Value(v));print('score %.2f'%(S.ObjectiveValue()/1000),'bound %.2f'%(S.BestObjectiveBound()/1000),'cost',sum(a[0]*n for a,n in k.items()),'parts',sum(a[1]*n for a,n in k.items()),dict(k))
        if out:open(out,'w').write('\n'.join(f'{c[2]} {c[4]}' for c,v in zip(C,x) if S.Value(v))+'\n')
    else:print()
