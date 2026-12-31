"""cheapest single join (a round trip over cut points, at most one cut in each base walk) for each number of walks. usage: cyc.py BASE CMAX SEC PART PARTS OUT"""
import sys,time
from cand import *
from ortools.sat.python import cp_model
A=m.read_sel(sys.argv[1]);CM=int(sys.argv[2]);R={x:v for x,v in A.values() if v};W=m.walks(A);w={}
for i,k in enumerate(W):
    for x,v in k:w[x]=i
G=m.gstep;can=m.canon;R.pop(None,None);nxt={h:G(h,v) for h,v in R.items()};mid={can(nxt[h]):h for h in R};land={nxt[nxt[h]]:h for h in R};arc={}
for h,v in R.items():
    for v2 in range(1,9):
        p=G(h,v2);h2=mid.get(can(p))
        if h2 is None or h2==h:continue
        for u in range(1,9):
            if land.get(G(p,u))==h2:
                c=R[h]-v2+R[nxt[h2]]-u
                if c<=CM and (h,h2) not in arc or (h,h2) in arc and c<arc[h,h2][0]:arc[h,h2]=(c,v2,p,u)
if __name__=='__main__':
    # nodes on a round trip only
    N={h for a in arc for h in a}
    while 1:
        o={a for a,b in arc if b in N};i={b for a,b in arc if a in N};k=N&o&i
        if k==N:break
        N=k
    E={a:c for a,c in arc.items() if a[0] in N and a[1] in N};ln=[len(k) for k in W]
    print('cut points',len(N),'arcs',len(E),'by cost',sorted(collections.Counter(c[0] for c in E.values()).items()),'by walk lengths',collections.Counter((ln[w[a]],ln[w[b]]) for a,b in E),flush=True)
    f=open(sys.argv[6],'w');ix={h:i for i,h in enumerate(N)}
    part,parts=int(sys.argv[4]),int(sys.argv[5])
    for n in list(range(3,53))[part::parts]:
        M=cp_model.CpModel();x={a:M.NewBoolVar('') for a in E};s={h:M.NewBoolVar('') for h in N}
        M.AddCircuit([(ix[a],ix[b],x[a,b]) for a,b in E]+[(ix[h],ix[h],s[h]) for h in N])
        d=collections.defaultdict(list)
        for h in N:d[w[h]].append(1-s[h])
        for k in d.values():M.Add(sum(k)<=1)
        M.Add(sum(1-s[h] for h in N)==n);M.Minimize(sum(c[0]*x[a] for a,c in E.items()))
        S=cp_model.CpSolver();S.parameters.num_workers=1;S.parameters.max_time_in_seconds=float(sys.argv[3]);st=S.Solve(M)
        if st in(2,4):
            sol=[a for a in E if S.Value(x[a])];b=dict(A)
            for a,h2 in sol:c,v2,p,u=arc[a,h2];b[can(a)]=(a,v2);b[can(p)]=(p,u)
            ok=m.balanced(b);print(n,'cost',S.ObjectiveValue(),'bound',S.BestObjectiveBound(),'per walk %.2f'%(S.ObjectiveValue()/n),dict(collections.Counter(ln[w[a]] for a,_ in sol)),'walks',len(m.walks(b)) if ok else 'BAD',flush=True)
            if ok:f.write(f'{n} {int(S.ObjectiveValue())} '+' '.join(''.join(map(str,q))+str(v) for q,v in b.values() if A[can(q)]!=(q,v))+'\n');f.flush()
        else:print(n,S.StatusName(st),flush=True)
