"""one closed walk through all loops, least Q, over candidate rows. usage: cps.py HINT SECONDS MAXQ OUT [extra plans]"""
import sys
from cand import *
from ortools.sat.python import cp_model
hint=m.read_sel(sys.argv[1]);sec=float(sys.argv[2]);mx=int(sys.argv[3]);import glob,os;R=candidates(sys.argv[5:],int(os.environ.get('SMAX',-99)),sorted(glob.glob('rows?')))|{(x,v) for x,v in hint.values() if v}
by=collections.defaultdict(list)
for x,v in R:by[m.canon(x)].append((x,v))
fix={L:r[0] for L,r in by.items() if len(r)==1}
M=cp_model.CpModel();z={r:M.NewBoolVar('') for r in R}
for L in fix:M.Add(z[fix[L]]==1)
inn=collections.defaultdict(list);out=collections.defaultdict(list)
for x,v in R:out[x].append(z[x,v]);inn[m.gstep(x,v)].append(z[x,v])
for s in set(inn)|set(out):M.Add(sum(inn[s])==sum(out[s]))
for L in m.LOOPS:M.AddExactlyOne([z[r] for r in by[L]])
# contract chains of fixed loops
nid={};
def end(x):
    while m.canon(x) in fix and fix[m.canon(x)][0]==x:x=m.gstep(*fix[m.canon(x)])
    return x
free=[L for L in m.LOOPS if L not in fix];ix={L:i for i,L in enumerate(free)};arcs=[]
for L in free:
    for x,v in by[L]:arcs.append((ix[L],ix[m.canon(end(m.gstep(x,v)))],z[x,v]))
M.AddCircuit(arcs);Q=sum((8-v)*z[x,v] for x,v in R);M.Add(Q<=mx);M.Minimize(Q)
hs={(x,v) for x,v in hint.values()}
for r in R:M.AddHint(z[r],r in hs)
print('rows',len(R),'free loops',len(free),'arcs',len(arcs),flush=True)
S=cp_model.CpSolver();S.parameters.num_workers=4;S.parameters.max_time_in_seconds=sec
class CB(cp_model.CpSolverSolutionCallback):
    def on_solution_callback(s):
        print('Q',s.ObjectiveValue(),'bound',s.BestObjectiveBound(),'%.0fs'%s.WallTime(),flush=True)
        with open(sys.argv[4],'w') as f:
            for x,v in R:
                if s.Value(z[x,v]):f.write(''.join(map(str,x))+f' {v}\n')
st=S.Solve(M,CB());print(S.StatusName(st),S.ObjectiveValue() if st in(2,4) else '',S.BestObjectiveBound())
