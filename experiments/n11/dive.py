# dives with fresh blocks at every level. dive.py GROUPFILE COLS CAP ML SEED SECONDS OUTDIR [NODES]
import sys,collections,time,subprocess,random,os
from ortools.sat.python import cp_model
from ortools.linear_solver import pywraplp
g,f,cap,ML,seed,sec,od=sys.argv[1],sys.argv[2],float(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),float(sys.argv[6]),sys.argv[7];NODES=int(sys.argv[8]) if len(sys.argv)>8 else 30000000
os.makedirs(od,exist_ok=True);random.seed(seed);tag=f"{od}/{g.split('/')[-1]}_{seed}";F=open(f);no,h=map(int,F.readline().split());C={}
def add(l):
    z=l.split();k=frozenset(map(int,z[5:]));c=(int(z[0])+7*int(z[1])/h,int(z[0]),int(z[1]),z[2],z[4])
    if k not in C or c[0]<C[k][0]-1e-9:C[k]=c;return 1
    return 0
for l in F:add(l)
def lp(X,rest):
    S=pywraplp.Solver.CreateSolver('GLOP');r={o:S.Constraint(1,1) for o in rest};ob=S.Objective();ob.SetMinimization();vs=[]
    for o in rest:v=S.NumVar(0,1,'');ob.SetCoefficient(v,3);r[o].SetCoefficient(v,1)
    for k in X:
        v=S.NumVar(0,S.infinity(),'');vs.append(v);ob.SetCoefficient(v,C[k][0])
        for o in k:r[o].SetCoefficient(v,1)
    S.Solve();return ob.Value(),{o:c.dual_value() for o,c in r.items()},[v.solution_value() for v in vs]
def price(pi,d,nodes):
    open(tag+'.pi','w').write(' '.join('%.7f'%pi.get(o,-1000) for o in range(no)))
    subprocess.run(['./price',g,str(min(ML,len(pi))),str(d),tag+'.pi',tag+'.new','987654321',str(nodes)],capture_output=True)
    return sum(add(l) for l in open(tag+'.new'))
def finish(rest,room,pi,val):
    price(pi,min(room-val+1e-6,4),NODES*2);X=[k for k in C if k<=rest and C[k][0]-sum(pi[o] for o in k)<=room-val+1e-6];by=collections.defaultdict(list);M=cp_model.CpModel();x=[M.NewBoolVar('') for _ in X]
    for v,k in zip(x,X):
        for o in k:by[o].append(v)
    if len(by)<len(rest):return None,len(X),'x'
    for o in rest:M.AddExactlyOne(by[o])
    e=sum(int(1000*C[k][0])*v for k,v in zip(X,x));M.Add(e<=int(1000*room));M.Minimize(e);S=cp_model.CpSolver();S.parameters.num_workers=1;S.parameters.max_time_in_seconds=20;r=S.Solve(M)
    return ([k for k,v in zip(X,x) if S.Value(v)] if r in(2,4) else None),len(X),S.StatusName(r)
t0=time.time();best=cap;nd=0;st=collections.Counter()
while time.time()-t0<sec:
    nd+=1;rest=frozenset(range(no));fx=[];c0=0;log=[]
    while rest:
        P=[k for k in C if k<=rest];val,pi,xs=lp(P,rest)
        for rd in range(3 if fx else 1):
            n=price(pi,-1e-3,NODES if len(rest)>90 else NODES//3)
            if not n:break
            P=[k for k in C if k<=rest];v0=val;val,pi,xs=lp(P,rest)
            if v0-val<.05:break
        log.append('%.1f'%(c0+val))
        if c0+val>best-1e-6:st['bound at %d'%len(fx)]+=1;break
        if len(rest)<=84:
            q,nx,s=finish(rest,best-c0-1e-3,pi,val);st['finish '+s]+=1;log.append(f'{len(rest)} left, {nx} blocks {s}')
            if q is not None:
                fx+=q;sc=sum(C[k][0] for k in fx);best=sc;print('*** FOUND score %.3f'%sc,'letters %.0f'%(sc*h),'cost',sum(C[k][1] for k in fx),'parts',sum(C[k][2] for k in fx),sorted(len(k) for k in fx),'%.0fs'%(time.time()-t0),flush=True);open(f'{tag}_{int(sc*h)}.sol','w').write(''.join(f'{C[k][3]} {C[k][4]}\n' for k in fx))
            break
        # fix a block: by its share in the bound, with some chance
        w=[(x+.02)**2 if x>.01 else 0 for x in xs]
        if sum(w)<=0:st['no block']+=1;break
        k=random.choices(P,w)[0];fx.append(k);c0+=C[k][0];rest=rest-k
    print('dive',nd,'%.0fs'%(time.time()-t0),'fixed',len(fx),' '.join(log),flush=True)
print('end best %.3f'%best,dict(st),'pool',len(C),flush=True)
