# exact model of a whole symmetric plan (every closed walk allowed), poor walks cut as they appear. flow11.py GROUP CAPLETTERS SEED SECONDS WORKERS NODESEC OUTDIR
import sys,random,time,collections,os,pickle
from ortools.sat.python import cp_model
from lib11 import *
gf,capl,seed,sec,wk,ns,od=sys.argv[1],sys.argv[2],int(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]),float(sys.argv[6]),sys.argv[7]
os.makedirs(od,exist_ok=True);random.seed(seed);H=sorted(open(gf).read().split());h=len(H);T=[str.maketrans('012345678',g) for g in H];gi={g:i for i,g in enumerate(H)};e=gi['012345678']
import itertools
rep={};reps=[];LO={};lp=[]
for p in itertools.permutations('012345678'):
    x=''.join(p)
    if x in rep:continue
    r=len(reps);reps.append(x)
    for i,t in enumerate(T):rep[x.translate(t)]=(r,i)
    m=min(can(x.translate(t)) for t in T);lp.append(LO.setdefault(m,len(LO)))
R=len(reps);L=len(LO);G=[[None]*10 for _ in range(R)]
for r in range(R):
    for v in range(1,10):G[r][v]=rep[gs(reps[r],v)]
mul=[[gi[''.join(H[i][int(c)] for c in H[j])] for j in range(h)] for i in range(h)];inv=[row.index(e) for row in mul]
ofl=collections.defaultdict(list)
for r in range(R):ofl[lp[r]].append(r)
TP=[]
for l in open('tpl11b'):
    q=[(w[:9],int(w[9]),int(w[19])) for w in l.split()]
    if len(q)<=8 and sum(a[1]-a[2] for a in q)==0:TP.append([(a[0],a[1]) for a in q])
TS=[[[rep[''.join(reps[r][int(c)] for c in q[0])] for q in t] for r in range(R)] for t in TP]
def cycles(P):
    seen=set();o=[]
    for r in P:
        if r in seen:continue
        c=[];g=e;x=r;of={}
        while x not in seen:seen.add(x);of[x]=inv[g];c.append(x);y,k=G[x][P[x]];g=mul[g][k];x=y
        o.append((c,g,of))
    return o
def parts(P,cy=None):
    cy=cy or cycles(P);cl={};n=len(cy)*h;u=list(range(n));of={}
    def fd(a):
        while u[a]!=a:u[a]=u[u[a]];a=u[a]
        return a
    for i,(c,g,o) in enumerate(cy):
        of.update(o)
        for x in c:cl[x]=i
        for k in range(h):
            a,b=fd(i*h+k),fd(i*h+mul[k][g])
            if a!=b:u[a]=b;n-=1
    for t,ts in zip(TP,TS):
        for x in cl:
            if P[x]!=t[0][1]:continue
            s=ts[x]
            if any(P.get(s[i][0])!=t[i][1] for i in range(1,len(t))):continue
            for i in range(1,len(t)):
                y,k=s[i];a0=mul[s[0][1]][of[x]];a1=mul[k][of[y]]
                for g in range(h):
                    a,b=fd(cl[x]*h+mul[g][a0]),fd(cl[y]*h+mul[g][a1])
                    if a!=b:u[a]=b;n-=1
    return n
cost=lambda P:sum(9-v for v in P.values());bad=set();allL=range(L);cap=float(capl);fixok=all(len(set(can(reps[r].translate(t)) for t in T))==h for r in range(R))
def solve(P,F,lim):
    F=set(range(L));M=cp_model.CpModel();y={};out=collections.defaultdict(list);inn=collections.defaultdict(list);by=collections.defaultdict(list);ob=[]
    for l in F:
        for r in ofl[l]:
            for v in range(1,10):
                z=G[r][v][0]
                if lp[z] in F and (z!=r):
                    b=M.NewBoolVar('');y[r,v]=b;out[r].append(b);inn[z].append(b);by[l].append(b);ob.append((9-v,b))
    for l in F:M.AddExactlyOne(by[l])
    for l in F:
        for r in ofl[l]:M.Add(sum(out[r])==sum(inn[r]))
    M.Add(sum(c*b for c,b in ob)<=lim)
    for c in bad:
        t=[y.get(q) for q in c]
        if all(q is not None for q in t):M.Add(sum(t)<=len(t)-1)
    if 0:M.Minimize(sum((8*c+random.randrange(3))*b for c,b in ob) if 0 else sum(random.randrange(2)*b for c,b in ob[:0]) if 1 else 0)
    S=cp_model.CpSolver();S.parameters.num_workers=wk;S.parameters.max_time_in_seconds=ns;S.parameters.random_seed=random.randrange(10**6);S.parameters.stop_after_first_solution=True
    r=S.Solve(M);return r,{k[0]:k[1] for k,b in y.items() if r in(2,4) and S.Value(b)}
for r in range(R): # eight rows of 9 in a circle
    c=[];x=r
    while (x,9) not in c:c.append((x,9));x=G[x][9][0]
    if x==r:bad.add(tuple(sorted(c)))

t0=time.time();it=0;best=1e9;print(gf,'orbits',L,'cap units %.2f'%(cap/h),'free action',fixok,flush=True)
while time.time()-t0<sec:
    it+=1;r,Y=solve(None,None,int(cap/h-1e-9))
    if not Y:print('%.0fs'%(time.time()-t0),'model',{0:'UNKNOWN',3:'INFEASIBLE'}.get(r,r),'after',it,'solutions, cuts',len(bad),flush=True);break
    cz=cycles(Y);p=parts(Y,cz);s=h*cost(Y)+7*p
    if s<best:best=s;print('%.0fs'%(time.time()-t0),'cost',cost(Y),'parts',p,'letters above base about',s,sorted(len(c[0]) for c in cz),flush=True);open(f"{od}/f_{gf.split('/')[-1]}_{seed}.sel",'w').write(''.join(f'{reps[r].translate(t)} {v}\n' for r,v in Y.items() for t in T))
    if s<=cap:print('*** GOOD',s,flush=True);break
    # cut the walks that are worst for their length; at least one
    q=sorted(((sum(9-Y[x] for x in c)+7*parts({x:Y[x] for x in c})/h)/len(c),tuple(sorted((x,Y[x]) for x in c))) for c,g,o in cz);n0=len(bad)
    # exact rule: each closed walk alone, with everything else at the best ratio, must fit: only walks with own parts above the room are cut for good
    room=cap-h*cost(Y)
    for sc,c in q:
        if 7*parts(dict(c))-7>room:bad.add(c)
    if len(bad)==n0:bad.add(tuple(sorted(Y.items())))
print('end best',best,'cuts',len(bad),'%.0fs'%(time.time()-t0),flush=True)
