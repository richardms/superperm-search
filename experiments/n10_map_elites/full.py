# all walk classes at once: is there any tiling with score Q + 2.8 walks (10 for a 7-row walk) <= CAP that is not made of the known pair only? full.py GROUP CAP SEC
import sys,collections,time
from ortools.sat.python import cp_model
from cover import load,write
gn,cap,sec=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]);no,h,C=load('m_'+gn);t0=time.time()
R={(112,56),(63,42)};key=lambda c:(c[3],c[0]//c[1])
pen=lambda c:c[0]+(10 if c[3]==7 else 2.8)*c[1]
by=collections.defaultdict(list)
for i,c in enumerate(C):
    for o in c[5]:by[o].append(i)
if len(by)<no:print(gn,'UNCOVERABLE');sys.exit()
M=cp_model.CpModel();x=[M.NewBoolVar('') for _ in C]
for o in by:M.AddExactlyOne([x[i] for i in by[o]])
M.Add(sum(int(round(10*pen(c)))*v for c,v in zip(C,x))<=int(cap*10))
M.Add(sum(v for c,v in zip(C,x) if key(c) not in R)>=1)
S=cp_model.CpSolver();S.parameters.num_workers=1;S.parameters.max_time_in_seconds=sec;r=S.Solve(M)
print(gn,'orbits',no,'columns',len(C),'classes',len(set(map(key,C))),'cap',cap,S.StatusName(r),'%.0fs'%(time.time()-t0),flush=True)
if r in(2,4):
    sel=[C[i] for i in range(len(C)) if S.Value(x[i])];k=collections.Counter()
    for s in sel:k[key(s)]+=s[1]
    q=sum(s[0] for s in sel);write(gn,sel,h,f'pl/full_{gn}_{int(cap)}.sel');print('  score %.1f'%sum(map(pen,sel)),'Q',q,'walks',sum(k.values()),dict(k),flush=True)
