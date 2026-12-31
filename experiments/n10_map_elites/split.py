# full.py in parts: split on the loop orbit with the fewest possible walks until each part is decided. Resumable.
# split.py GROUP CAP NODESEC TOTALSEC STATEDIR        weight = share of the search tree (each split divides its parent's share equally)
import sys,collections,time,json,os
from ortools.sat.python import cp_model
from cover import load,write
gn,cap,ns,tot,sd=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),sys.argv[5];no,h,C=load('m_'+gn);t0=time.time()
R=set() if os.environ.get('PAIR') else {(112,56),(63,42)};new=[(c[3],c[0]//c[1]) not in R for c in C];cost=[int(round(10*(c[0]+(10 if c[3]==7 else 2.8)*c[1]))) for c in C];O=[frozenset(c[5]) for c in C]
f=f'{sd}/{gn}_{int(cap)}.json'
S=json.load(open(f)) if os.path.exists(f) else {'open':[[1.0,[],ns]],'done':0.0,'nodes':0,'found':[],'sec':0.0}
def save(e=0):
    S['sec']+=e
    open(f+'.tmp','w').write(json.dumps(S));os.replace(f+'.tmp',f)
last=t1=time.time()
while S['open'] and time.time()-t0<tot:
    S['open'].sort(key=lambda z:(z[0],-len(z[1])));w,fx,lim=S['open'].pop()   # largest share first
    cov=set().union(*[O[i] for i in fx]) if fx else set();c0=sum(cost[i] for i in fx);left=int(cap*10)-c0;S['nodes']+=1
    X=[i for i in range(len(C)) if cost[i]<=left and not(O[i]&cov)] if left>0 else []
    by=collections.defaultdict(list)
    for i in X:
        for o in O[i]:by[o].append(i)
    rest=[o for o in range(no) if o not in cov];hasnew=any(new[i] for i in fx)
    if any(o not in by for o in rest):r=3
    elif not rest:r=4 if hasnew else 3;sol=[]
    else:
        M=cp_model.CpModel();x={i:M.NewBoolVar('') for i in X}
        for o in rest:M.AddExactlyOne([x[i] for i in by[o]])
        M.Add(sum(cost[i]*x[i] for i in X)<=left)
        if not hasnew:M.Add(sum(x[i] for i in X if new[i])>=1)
        s=cp_model.CpSolver();s.parameters.num_workers=1;s.parameters.max_time_in_seconds=lim;r=s.Solve(M)
        if r in(2,4):sol=[i for i in X if s.Value(x[i])]
    if r==3:S['done']+=w
    elif r in(2,4):
        sel=[C[i] for i in fx+sol];k=collections.Counter()
        for c in sel:k[str((c[3],c[0]//c[1]))]+=c[1]
        n=len(S['found']);sc=sum(cost[i] for i in fx+sol)/10;write(gn,sel,h,f'{sd}/plan_{gn}_{n}.sel');S['found'].append([sc,dict(k)]);print('*** FOUND',gn,sc,dict(k),flush=True)
        S['open'].append([w,fx,lim]);save();print(gn,'stopped at a find; rerun with a changed rule to go on',flush=True);sys.exit()
    else:
        o=min(rest,key=lambda o:len(by[o]))
        for i in by[o]:S['open'].append([w/len(by[o]),fx+[i],lim])
    if time.time()-last>30:
        n=time.time();save(n-t1);t1=last=n
save(time.time()-t1)
print(gn,'cap',cap,'done %.2f%%'%(100*S['done']),'open',len(S['open']),'nodes',S['nodes'],'total sec %.0f'%S['sec'],'found',S['found'],'SETTLED' if not S['open'] else '',flush=True)
