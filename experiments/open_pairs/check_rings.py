# Independent check of ring.hpp: the same questions (is there a companion?) put to CP-SAT.  usage: check_rings.py DIR COUNT SEED [WORKERS]
import sys,glob,random,re,itertools
sys.path.insert(0,'docs/n7_restrictions')
import short_companions as s
from ortools.sat.python import cp_model
CODES=['321','312','231','213','132']
P=list(itertools.permutations(range(1,8)));PX={p:i for i,p in enumerate(P)}
C=[p for p in P if p[0]==1]                        # class number c of the C++ programs = place in sorted order
CX={p:i for i,p in enumerate(C)}
def supports():                                    # numbered as build() numbers them
    ix={}
    out=[]
    for x,c in enumerate(C):
        for y in range(1,8):
            for z in range(y+1,8):
                e=[a for a in c if a not in(y,z)];i=e.index(min(e));e=tuple(e[i:]+e[:i])
                if e not in ix:ix[e]=len(out);out.append(set())
                out[ix[e]].add(x)
    return out
def circles():
    seen=set();out=[]
    for p in P:
        if p in seen:continue
        o=set();q=p
        for _ in range(6):seen.add(q);o.add(CX[s.cls(q)]);q=s.rowstep(q)
        out.append(o)
    return out
S=supports();K=circles();assert len(S)==504 and len(K)==840
assert {frozenset(C[i] for i in x) for x in S}==set(s.supports())
def solve(word,sup,loops,t,workers):
    comps=[{CX[c] for c in s.classes_of(s.walk(word)[0])}]
    for piece in [S[i] for i in sup]+[K[i] for i in loops]:
        new=set(piece);keep=[]
        for c in comps:
            k=len(c&piece);assert k<=1
            if k:new|=c
            else:keep.append(c)
        comps=keep+[new]
    where={c:i for i,x in enumerate(comps) for c in x}
    m=cp_model.CpModel();arcs=[];use=[m.NewBoolVar('') for _ in P];J=[];st=[]
    for i,p in enumerate(P):
        arcs.append((i,i,use[i].Not()))
        for k,q in enumerate([s.rowstep(p)]+[s.join(p,c) for c in CODES]):
            v=m.NewBoolVar('');arcs.append((i,PX[q],v));(st if k==0 else J).append(v)
    m.AddCircuit(arcs);by={}
    for i,p in enumerate(P):
        c=CX[s.cls(p)];by.setdefault(('g',where[c]) if c in where else c,[]).append(use[i])
    for v in by.values():m.AddExactlyOne(v)
    m.Add(sum(J)==t)
    # known to be implied: no circle gives more than one row
    z=cp_model.CpSolver();z.parameters.num_workers=workers;z.parameters.max_time_in_seconds=40
    return z.StatusName(z.Solve(m)),len(by),len(comps)
if __name__=='__main__':
    L=[];w=None
    for f in sorted(glob.glob(sys.argv[1]+'/*.txt')):
        for l in open(f):
            if l.startswith('MAIN'):k,w=l.split()[1:]
            elif l.startswith('TRY'):
                g=re.match(r'TRY rows (\d+)((?: \d+){7}) B (\d+)',l);a=[int(x) for x in g[2].split()];b=[]
                if int(g[3]):continue                  # only the searches without a pure loop
                L.append((int(g[1]),k,w,a,b))
    random.seed(int(sys.argv[3]));random.shuffle(L);n=int(sys.argv[2])
    L=sorted(L[:len(L)//2],key=lambda x:-x[0])[:n//2]+L[len(L)//2:][:n-n//2]
    for rows,k,w,a,b in L:print(k,'rows tried',rows,'loops',len(b),*solve(w,a,b,97-int(k.split(':')[0])-len(b),int(sys.argv[4])),flush=True)
