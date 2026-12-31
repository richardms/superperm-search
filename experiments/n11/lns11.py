# re-solve part of a symmetric plan exactly at the level of loop orbits. lns11.py GROUP PLAN SEED SECONDS FREE(orbits) NODESEC OUTDIR
import sys,random,time,collections,os,pickle
from ortools.sat.python import cp_model
from lib11 import *
gf,pf,seed,sec,free,ns,od=sys.argv[1],sys.argv[2],int(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]),float(sys.argv[6]),sys.argv[7]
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
P0={}
for x,v in read(pf).items():
    r,g=rep[x]
    if g==e or r not in P0:P0[r]=v
assert len(P0)==L
cost=lambda P:sum(9-v for v in P.values());score=lambda P:cost(P)+7*parts(P)/h
bad=set() # cycles not worth having
def solve(P,F,lim):
    F=set(F);M=cp_model.CpModel();y={};out=collections.defaultdict(list);inn=collections.defaultdict(list);by=collections.defaultdict(list);ob=[]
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
    M.Minimize(sum((8*c+random.randrange(3))*b for c,b in ob) if 0 else sum(random.randrange(4)*b for c,b in ob))
    S=cp_model.CpSolver();S.parameters.num_workers=1;S.parameters.max_time_in_seconds=ns;S.parameters.random_seed=random.randrange(10**6);S.parameters.stop_after_first_solution=True
    r=S.Solve(M);return r,{k[0]:k[1] for k,b in y.items() if r in(2,4) and S.Value(b)}
for r in range(R): # eight rows of 9 in a circle
    c=[];x=r
    while (x,9) not in c:c.append((x,9));x=G[x][9][0]
    if x==r:bad.add(tuple(sorted(c)))
cur=P0;sc=score(cur);best=sc;t0=time.time();st=collections.Counter();n=0;print(pf,'orbits',L,'cost',cost(cur),'parts',parts(cur),'score %.2f'%sc,flush=True)
while time.time()-t0<sec:
    cy=cycles(cur);random.shuffle(cy);F=[];
    for c,g,o in cy:
        if len(F)+len(c)<=free:F+=[lp[x] for x in c]
    cF=sum(9-v for r,v in cur.items() if lp[r] in set(F));tgt=cF-1 if random.random()<.6 else cF
    for tr in range(12):
        r,Y=solve(cur,F,tgt);st[tgt-cF,{0:'?',2:'found',3:'none',4:'found'}[r]]+=1
        if not Y:break
        N={k:v for k,v in cur.items() if lp[k] not in set(F)};N.update(Y);cz=cycles(N);s=cost(N)+7*parts(N,cz)/h
        if s<=sc+.35*random.random()**2:
            if s<best-1e-9:best=s;print('%.0fs'%(time.time()-t0),'BEST score %.2f'%s,'cost',cost(N),'parts',parts(N),sorted(len(c[0]) for c in cz),flush=True)
            if s<=best+.1:
                n+=1;open(f'{od}/p_{seed}_{n%40}.sel','w').write(''.join(f'{reps[r].translate(t)} {v}\n' for r,v in N.items() for t in T)) if s<125 else 0
            cur,sc=N,s;break
        w=0
        for c,g,o in cz:
            if lp[c[0]] in set(F):
                p=parts({x:N[x] for x in c})
                if (sum(9-N[x] for x in c)+7*p/h)/len(c)>.75 or p>=56:bad.add(tuple(sorted((x,N[x]) for x in c)));w=1
        if not w:break
print('end best %.2f'%best,'current %.2f'%sc,dict(st),'cuts',len(bad),flush=True)
