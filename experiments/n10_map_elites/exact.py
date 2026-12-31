"""cheapest symmetric plan with a price per walk: min Q + p*walks, exact by adding the walks met so far.
negative PRICE -L: forbid every walk met that is shorter than L instead of pricing it; needs LIMIT on time per solve (env STEP).
usage: exact.py GROUPFILE|- RHO|- PRICE SECONDS WORKERS TAG [rows, default 68]"""
import sys,itertools,time,collections
from ortools.sat.python import cp_model
gf,rho,p,SEC,WK,tag=sys.argv[1:7];p=float(p);FB=0
if p<0:FB=int(-p);p=4.0
SEC=float(SEC);WK=int(WK);VS=[int(c) for c in (sys.argv[7] if len(sys.argv)>7 else '68')];K=8
H=[tuple(map(int,l)) for l in open(gf).read().split()] if gf!='-' else [tuple(range(8))]
def g(x,v):return x[1:7]+x[:1]+x[7:] if v==8 else x[v+1:]+x[:v-1]+(x[v],x[v-1])
def loop(x):i=x.index(0);return x[i:]+x[:i]
import os;STEP=float(os.environ.get('STEP','1e9'));t0=time.time();S=list(itertools.permutations(range(8)));rep={}
for x in S:
    if x not in rep:
        for h in H:rep[tuple(h[i] for i in x)]=x
reps=sorted(set(rep.values()));LR={}
for x in reps:LR[x]=min(loop(tuple(h[i] for i in x)) for h in H)
n=len(H);good={x for x in reps if len({loop(tuple(h[i] for i in x)) for h in H})==n}
bad=[x for x in reps if x not in good]
if bad:print(tag,'loops with a stabiliser: not handled');sys.exit()
if rho!='-':
    G0=tuple(map(int,rho));R={x:rep[tuple(G0[x[i]] for i in (5,4,3,2,1,0,6,7))] for x in reps}
    if any(R[R[x]]!=x for x in reps):print(tag,'bad reversal');sys.exit()
nx={(x,v):rep[g(x,v)] for x in reps for v in VS}
key={}
for (x,v),y in nx.items():
    k=(x,v)
    if rho!='-':k=min(k,(R[y],v))
    key[x,v]=k
M=cp_model.CpModel();V={k:M.NewBoolVar('') for k in set(key.values())};X={a:V[k] for a,k in key.items()}
byl=collections.defaultdict(set)
for (x,v) in nx:byl[LR[x]].add((x,v))
for l,a in byl.items():M.Add(sum(X[q] for q in a)==1)
inn=collections.defaultdict(list)
for (x,v),y in nx.items():inn[y].append(X[x,v])
for x in reps:M.Add(sum(X[x,v] for v in VS)==sum(inn[x]))
cost=collections.Counter()
for (x,v) in nx:cost[key[x,v]]+=(8-v)*n
obj=[c*V[k] for k,c in cost.items() if c];Z={};PR=[]
def walks(sel): # full-space walks as quotient cycles with multiplicity
    s={x:v for x,v in sel};seen=set();o=[]
    for x in s:
        if x in seen:continue
        # follow in the full space from the representative until back to itself
        y=x;c=0;qs=set()
        while 1:
            r=rep[y];qs.add(r);y=g(y,s[r]);c+=1
            if y==x:break
        seen|=qs;o.append((len(qs)*n//c,c,frozenset((q,s[q]) for q in qs)))
    return o
def price(w):
    k=frozenset(key[a] for a in w[2])
    if k in Z:return
    if FB:
        if w[1]<FB:
            Z[k]=1;U={LR[a[0]] for a in w[2]};M.Add(sum(V[a] for a in k)<=len(k)-1)
            M.AddBoolOr([V[key[a]] for l in U for a in byl[l] if LR[nx[a]] not in U])
        return
    z=M.NewBoolVar('');Z[k]=z;M.Add(z>=sum(V[a] for a in k)-len(k)+1)
    # the mirror walk is another one unless it is the same set
    mir=1
    if rho!='-':
        ms=frozenset((R[nx[a]],a[1]) for a in w[2]);mir=1 if ms==w[2] else 2
    PR.append(int(round(p*w[0]*mir*10))*z)
# all-8 walks at once
done=set()
for x in reps:
    if x in done or 8 not in VS:continue
    y=x;q=set();c=0
    while 1:
        r=rep[y];q.add((r,8));y=g(y,8);c+=1
        if y==x:break
    done|={a for a,_ in q};price((len(q)*n//c,c,frozenset(q)))
print(tag,'order',n,'variables',len(V),'loops',len(byl),'%.0fs'%(time.time()-t0),flush=True);best=None;hint=None
while time.time()-t0<SEC:
    M.Minimize(sum(10*o for o in obj)+sum(PR));Sv=cp_model.CpSolver();Sv.parameters.num_workers=WK;Sv.parameters.max_time_in_seconds=min(STEP,max(5,SEC-(time.time()-t0)));Sv.parameters.random_seed=1
    M.ClearHints()
    if hint:
        for k in V:M.AddHint(V[k],k in hint)
    st=Sv.Solve(M)
    if st not in(2,4):print(tag,Sv.StatusName(st),flush=True);break
    sel=[a for a in X if Sv.Value(X[a])];hint={key[a] for a in sel};W=walks(sel);Q=sum((8-v)*n for _,v in sel);w=sum(k[0] for k in W);tot=Q+p*w
    new=[k for k in W if frozenset(key[a] for a in k[2]) not in Z]
    if best is None or tot<best-1e-9 or FB:
        best=tot if best is None else min(best,tot);open('ex/'+tag+(f'_{Q}_{w}' if FB else ''),'w').write(''.join(''.join(str(h[i]) for i in x)+f' {v}\n' for x,v in sel for h in H))
        print(tag,'Q',Q,'walks',w,'total %.1f'%tot,'bound %.1f'%(Sv.BestObjectiveBound()/10),dict(collections.Counter((k[1]) for k in W for _ in range(k[0]))),'%.0fs'%(time.time()-t0),'priced',len(Z),flush=True)
    for k in new:price(k)
    if FB:
        if not any(k[1]<FB for k in new):print(tag,'no short walk left');break
        continue
    if Sv.BestObjectiveBound()/10>=best-1e-6:print(tag,'OPTIMAL %.1f'%best,'%.0fs'%(time.time()-t0));break
