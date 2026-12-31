# split search for an exact cover by blocks: score cost + 7*parts/h <= CAP. Resumable. split11.py COLS CAP NODESEC TOTALSEC STATE [SEED]
import sys,collections,time,json,os,random
from ortools.sat.python import cp_model
f,cap,ns,tot,sf=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),sys.argv[5];random.seed(int(sys.argv[6]) if len(sys.argv)>6 else 1)
F=open(f);no,h=map(int,F.readline().split());C=[]
for l in F:z=l.split();C.append((int(z[0]),int(z[1]),z[2],int(z[3]),z[4],tuple(map(int,z[5:]))))
cost=[int(1000*c[0]+(9000 if set(c[4])-{'9'} else 11000)*c[1]/h) for c in C];O=[frozenset(c[5]) for c in C];t0=time.time();CAP=int(cap*1000)
S=json.load(open(sf)) if os.path.exists(sf) else {'open':[[1.0,[]]],'done':0.0,'nodes':0,'found':[],'sec':0.0}
def save(e):S['sec']+=e;open(sf+'.tmp','w').write(json.dumps(S));os.replace(sf+'.tmp',sf)
last=time.time()
if S['found']:CAP=min(CAP,int(1000*min(a[0] for a in S['found']))-1)
while S['open'] and time.time()-t0<tot:
    S['open'].sort(key=lambda z:z[0]);w,fx=S['open'].pop() if random.random()<.5 else S['open'].pop(random.randrange(len(S['open'])));S['nodes']+=1
    cov=set().union(*[O[i] for i in fx]) if fx else set();left=CAP-sum(cost[i] for i in fx)
    X=[i for i in range(len(C)) if cost[i]<=left and not(O[i]&cov)];by=collections.defaultdict(list)
    for i in X:
        for o in O[i]:by[o].append(i)
    rest=[o for o in range(no) if o not in cov];sol=[]
    if left<0 or any(o not in by for o in rest):r=3
    elif not rest:r=4
    else:
        M=cp_model.CpModel();x={i:M.NewBoolVar('') for i in X}
        for o in rest:M.AddExactlyOne([x[i] for i in by[o]])
        M.Add(sum(cost[i]*x[i] for i in X)<=left);s=cp_model.CpSolver();s.parameters.num_workers=1;s.parameters.max_time_in_seconds=ns;s.parameters.random_seed=random.randrange(10**6);r=s.Solve(M)
        if r in(2,4):sol=[i for i in X if s.Value(x[i])]
    if r==3:S['done']+=w
    elif r in(2,4):
        q=fx+sol;sc=sum(cost[i] for i in q)/1000;S['found'].append([sc,sum(C[i][0] for i in q),sum(C[i][1] for i in q),[len(C[i][4]) for i in q]]);open(sf+f'.sol{len(S["found"])}','w').write(''.join(f'{C[i][2]} {C[i][4]}\n' for i in q))
        print('*** FOUND score %.3f'%sc,'letters %.0f'%(sc*h),S['found'][-1][1:],'%.0fs'%(time.time()-t0),flush=True);CAP=int(sc*1000)-1;S['open'].append([w,fx])
    else:
        o=min(rest,key=lambda o:len(by[o]))
        for i in by[o]:S['open'].append([w/len(by[o]),fx+[i]])
    if time.time()-last>20:save(time.time()-last);last=time.time()
save(time.time()-last);print(f,'cap %.3f'%(CAP/1000),'done %.3f%%'%(100*S['done']),'open',len(S['open']),'nodes',S['nodes'],'sec %.0f'%S['sec'],'SETTLED' if not S['open'] else '',flush=True)
