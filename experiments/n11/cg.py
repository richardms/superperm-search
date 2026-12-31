# column generation for exact covers by blocks. cg.py GROUPFILE COLS0 CAPUNITS ML NODES ROUNDS DELTA SEC WORKERS OUT
import sys,collections,time,subprocess
from ortools.sat.python import cp_model
from ortools.linear_solver import pywraplp
g,f,cap,ML,nodes,rounds,delta,sec,wk,out=sys.argv[1],sys.argv[2],float(sys.argv[3]),sys.argv[4],sys.argv[5],int(sys.argv[6]),float(sys.argv[7]),float(sys.argv[8]),int(sys.argv[9]),sys.argv[10]
F=open(f);no,h=map(int,F.readline().split());C={}
def add(l):
    z=l.split();k=tuple(map(int,z[5:]));c=(int(z[0])+7*int(z[1])/h,int(z[0]),int(z[1]),z[2],int(z[3]),z[4])
    if k not in C or c[0]<C[k][0]-1e-9:C[k]=c;return 1
    return 0
for l in F:add(l)
def lp(X):
    S=pywraplp.Solver.CreateSolver('GLOP');r=[S.Constraint(1,1) for _ in range(no)];ob=S.Objective();ob.SetMinimization()
    for o in range(no):v=S.NumVar(0,1,'');ob.SetCoefficient(v,20);r[o].SetCoefficient(v,1)
    for k in X:
        v=S.NumVar(0,S.infinity(),'');ob.SetCoefficient(v,C[k][0])
        for o in k:r[o].SetCoefficient(v,1)
    S.Solve();return ob.Value(),[c.dual_value() for c in r]
rc=lambda k,p:C[k][0]-sum(p[o] for o in k)
t=time.time();val,pi=lp(C);print(g,'columns',len(C),'LP %.3f'%val,flush=True)
for i in range(rounds):
    open(out+'.pi','w').write(' '.join('%.7f'%x for x in pi));d=-1e-4 if i<rounds-1 else delta
    r=subprocess.run(['./price',g,ML,str(d),out+'.pi',out+'.new','987654321',nodes],capture_output=True,text=True).stdout.split('|')[0]
    n=0;neg=0
    for l in open(out+'.new'):
        n+=add(l)
    neg=sum(1 for l in ())
    v0=val;val,pi2=lp([k for k in C if rc(k,pi)<2.5]);print(' round',i,r.strip()[:150],'added',n,'LP %.3f'%val,'%.0fs'%(time.time()-t),flush=True);pi=pi2
    if n==0 and i<rounds-1:rounds_left=0
X=[k for k in C if rc(k,pi)<=cap-val+1e-6];X.sort(key=lambda k:rc(k,pi));print('columns that could be used',len(X),'gap %.2f'%(cap-val),flush=True)
open(out+'.cols','w').write(f'{no} {h}\n'+''.join(f'{C[k][1]} {C[k][2]} {C[k][3]} {C[k][4]} {C[k][5]} {" ".join(map(str,k))}\n' for k in X))
if sec>0 and val<=cap:
    by=collections.defaultdict(list);M=cp_model.CpModel();x=[M.NewBoolVar('') for _ in X]
    for i,k in enumerate(X):
        for o in k:by[o].append(x[i])
    if len(by)<no:print('cannot cover');sys.exit()
    for o in by:M.AddExactlyOne(by[o])
    M.Add(sum(int(1000*C[k][0])*v for k,v in zip(X,x))<=int(cap*1000));M.Minimize(sum(int(1000*C[k][0])*v for k,v in zip(X,x)))
    S=cp_model.CpSolver();S.parameters.num_workers=wk;S.parameters.max_time_in_seconds=sec;r=S.Solve(M);print(S.StatusName(r),end=' ')
    if r in(2,4):
        q=[k for k,v in zip(X,x) if S.Value(v)];print('*** score %.3f'%(S.ObjectiveValue()/1000),'letters %.0f'%(h*S.ObjectiveValue()/1000),collections.Counter(C[k][1:3]+(len(k),) for k in q))
        open(out+'.sol','w').write(''.join(f'{C[k][3]} {C[k][5]}\n' for k in q))
    else:print()
