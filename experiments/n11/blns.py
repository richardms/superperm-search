# free some blocks of a symmetric plan and cover their orbits again by fresh blocks (column generation). blns.py GROUP PLAN SEED SECONDS FREE NODES OUTDIR [COLS]
import sys,random,time,collections,os,pickle
from ortools.sat.python import cp_model
from lib11 import *
gf,pf,seed,sec,free,NODES,od=sys.argv[1],sys.argv[2],int(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]),sys.argv[7]
os.makedirs(od,exist_ok=True);random.seed(seed);H=sorted(open(gf).read().split());h=len(H);T=[str.maketrans('012345678',g) for g in H];gi={g:i for i,g in enumerate(H)};e=gi['012345678']
import itertools
rep={};reps=[];LO={};lp0=[]
for p in itertools.permutations('012345678'):
    x=''.join(p)
    if x in rep:continue
    r=len(reps);reps.append(x)
    for i,t in enumerate(T):rep[x.translate(t)]=(r,i)
    m=min(can(x.translate(t)) for t in T);lp0.append(LO.setdefault(m,len(LO)))
R=len(reps);L=len(LO);G=[[None]*10 for _ in range(R)]
for r in range(R):
    for v in range(1,10):G[r][v]=rep[gs(reps[r],v)]
mul=[[gi[''.join(H[i][int(c)] for c in H[j])] for j in range(h)] for i in range(h)];inv=[row.index(e) for row in mul]
ofl=collections.defaultdict(list)
for r in range(R):ofl[lp0[r]].append(r)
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
P0={}
for x,v in read(pf).items():
    r,g=rep[x]
    if g==e or r not in P0:P0[r]=v
assert len(P0)==L,(len(P0),L)
cost=lambda P:sum(9-v for v in P.values());score=lambda P:cost(P)+(9*parts(P)+3*sum(h//len({c0 for c0 in [1]}) and 0 for c in ())+2*h*sum(1 for c in cycles(P) if all(P[x]==9 for x in c[0])))/h
PP=lambda w:9 if set(w)-{'9'} else 11
bad=set() # cycles not worth having

from ortools.linear_solver import pywraplp
import subprocess
C={};no=L;tag=f'{od}/b_{seed}'
def add(l):
    z=l.split();k=frozenset(map(int,z[5:]));c=(int(z[0])+PP(z[4])*int(z[1])/h,int(z[0]),int(z[1]),z[2],z[4])
    if k not in C or c[0]<C[k][0]-1e-9:C[k]=c;return 1
    return 0
def lp(X,rest):
    S=pywraplp.Solver.CreateSolver('GLOP');r={o:S.Constraint(1,1) for o in rest};ob=S.Objective();ob.SetMinimization();vs=[]
    for o in rest:v=S.NumVar(0,1,'');ob.SetCoefficient(v,3);r[o].SetCoefficient(v,1)
    for k in X:
        v=S.NumVar(0,S.infinity(),'');vs.append(v);ob.SetCoefficient(v,C[k][0])
        for o in k:r[o].SetCoefficient(v,1)
    S.Solve();return ob.Value(),{o:c.dual_value() for o,c in r.items()},[v.solution_value() for v in vs]
def price(pi,d,nodes):
    open(tag+'.pi','w').write(' '.join('%.7f'%pi.get(o,-1000) for o in range(no)))
    subprocess.run(['./price',gf,str(min(60,len(pi))),str(d),tag+'.pi',tag+'.new','987654321',str(nodes)],capture_output=True)
    return sum(add(l) for l in open(tag+'.new'))

if len(sys.argv)>8:
    F=open(sys.argv[8]);F.readline()
    for l in F:add(l)
def blocks(P):
    o=[]
    for c,g,of in cycles(P):
        k=frozenset(lp0[x] for x in c);p=parts({x:P[x] for x in c});s=(sum(9-P[x] for x in c)+PP(''.join(str(P[x]) for x in c))*p/h,sum(9-P[x] for x in c),p,reps[c[0]],''.join(str(P[x]) for x in c));o.append(k)
        if k not in C or s[0]<C[k][0]-1e-9:C[k]=s
    return o
def expand(ks):
    P={}
    for k in ks:
        x=rep[C[k][3]][0]
        for ch in C[k][4]:P[x]=int(ch);x=G[x][int(ch)][0]
    return P
P=P0;B=blocks(P);sc=score(P);best=sc;print(pf,'blocks',sorted((len(k),C[k][1],C[k][2]) for k in B),'cost',cost(P),'parts',parts(P),'score %.2f'%sc,flush=True)
t0=time.time();st=collections.Counter();n=0;gap=[]
while time.time()-t0<sec:
    random.shuffle(B);F=[];m=0;lo=random.randint(free*2//3,free)
    for k in B:
        if m+len(k)<=lo:F.append(k);m+=len(k)
    rest=frozenset().union(*F);cF=sum(C[k][0] for k in F)
    if len(F)<2:continue
    for rd in range(12):
        X=[k for k in C if k<=rest];val,pi,xs=lp(X,rest)
        if rd==11 or not (price(pi,-1e-3,NODES) or price(pi,-1e-3,NODES*12)):break
    gap.append(cF-val);room=cF-val+.02
    if room<.03:st['tight']+=1;continue
    price(pi,min(room,3.5),NODES*2);X=[k for k in C if k<=rest and C[k][0]-sum(pi[o] for o in k)<=room+1e-6]
    by=collections.defaultdict(list);M=cp_model.CpModel();x=[M.NewBoolVar('') for _ in X];old=set(F)
    for v,k in zip(x,X):
        for o in k:by[o].append(v)
    for o in rest:M.AddExactlyOne(by[o])
    ee=sum(int(1000*C[k][0])*v for k,v in zip(X,x));deep=random.random()<.7
    M.Add(ee<=int(1000*(cF-.9 if deep else cF+.02)));M.Minimize(sum(random.randrange(50)*v for v in x) if not deep else ee)
    if not deep:M.Add(sum(v for k,v in zip(X,x) if k in old)<=len(old)-1)
    S=cp_model.CpSolver();S.parameters.num_workers=1;S.parameters.max_time_in_seconds=15;r=S.Solve(M);st[('lower ' if deep else 'same ')+S.StatusName(r)]+=1
    if r in(2,4):
        N=[k for k in B if k not in old]+[k for k,v in zip(X,x) if S.Value(v)];Q=expand(N);assert len(Q)==L;s=score(Q)
        if s<best-1e-6:best=s;print('%.0fs *** BETTER score %.3f'%(time.time()-t0,s),'letters %.0f'%(h*s),'cost',cost(Q),'parts',parts(Q),sorted(len(k) for k in N),flush=True);open(f'{tag}_{int(h*s)}.sel','w').write(''.join(f'{reps[r].translate(t)} {v}\n' for r,v in Q.items() for t in T))
        if s<=sc+.25:B=N;sc=s;blocks(Q)
print('end best %.3f'%best,'now %.3f'%sc,dict(st),'areas',len(gap),'mean room in the bound %.2f'%(sum(gap)/max(1,len(gap))),'pool',len(C),flush=True)
