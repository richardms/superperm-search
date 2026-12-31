"""Grow the list of candidate rows by random symmetric families and solve exactly for the cheapest single closed walk each time.
usage: lns.py START SECONDS SEED OUT NFAM SMAX PERSOLVE"""
import sys,time,random,glob
from cand import *
from ortools.sat.python import cp_model
cur=m.read_sel(sys.argv[1]);END=time.time()+float(sys.argv[2]);random.seed(int(sys.argv[3]));out=sys.argv[4];nf=int(sys.argv[5]);smax=int(sys.argv[6]);per=float(sys.argv[7])
H=group();G=m.gstep;can=m.canon
base={(x,v) for i in range(4) for x,v in m.read_sel(f'base{i}.sel').values()}
fam={}
def orbit(r):
    if r not in fam:
        o=frozenset(images([r],H))
        for q in o:fam[q]=o
    return fam[r]
good=set()
for f in ('e0483.sel','al_e0479.sel','al_e0482.sel','one1.sel','one2.sel'):
    for r in m.read_sel(f).values():good.add(orbit(r))
W=[]
seen=set()
for f in sorted(glob.glob('rows?')):
    for l in open(f):
        a,q,x,v=l.split()
        if int(a)<=smax:
            r=(tuple(map(int,x)),int(v))
            if r in fam and fam[r] in seen:continue
            o=orbit(r)
            if o in seen or o in good:continue
            seen.add(o);W.append((o,2.0**(-max(0,int(a))/4)))
good=[g for g in good if not g<=base];print('families: known',len(good),'others',len(W),flush=True)
def solve(R,hint,mx,sec):
    hd={x for x,v in R};tl={G(x,v) for x,v in R}
    while 1:
        R2={(x,v) for x,v in R if x in tl and G(x,v) in hd}
        if len(R2)==len(R):break
        R=R2;hd={x for x,v in R};tl={G(x,v) for x,v in R}
    by=collections.defaultdict(list)
    for r in R:by[can(r[0])].append(r)
    fix={L:r[0] for L,r in by.items() if len(r)==1};fs={r[0] for r in fix.values()}
    M=cp_model.CpModel();z={r:(1 if can(r[0]) in fix else M.NewBoolVar('')) for r in R}
    I=collections.defaultdict(list);O=collections.defaultdict(list)
    for r in R:O[r[0]].append(z[r]);I[G(*r)].append(z[r])
    for s in set(I)|set(O):
        if any(not isinstance(t,int) for t in I[s]+O[s]):M.Add(sum(I[s])==sum(O[s]))
    free=[L for L in by if L not in fix];ix={L:i for i,L in enumerate(free)};arcs=[]
    for L in free:
        M.AddExactlyOne([z[r] for r in by[L]])
        for r in by[L]:
            y=G(*r)
            while y in fs:y=G(*fix[can(y)])
            arcs.append((ix[L],ix[can(y)],z[r]))
    M.AddCircuit(arcs);Q=sum((8-r[1])*z[r] for r in R);M.Add(Q<=mx);M.Minimize(Q)
    if hint:
        for r in R:
            if not isinstance(z[r],int):M.AddHint(z[r],r in hint)
    S=cp_model.CpSolver();S.parameters.num_workers=1;S.parameters.max_time_in_seconds=sec;st=S.Solve(M)
    if st not in(2,4):return st,None,None,len(R),len(free)
    return st,int(S.ObjectiveValue()),{r for r in R if (z[r] if isinstance(z[r],int) else S.Value(z[r]))},len(R),len(free)
if __name__=='__main__':
    c={r for r in cur.values() if r[1]};q=sum(8-v for x,v in c);print('start Q',q);n=0;stat=collections.Counter()
    while time.time()<END:
        R=set(base)|c
        for g in random.sample(good,random.randint(0,len(good))):R|=g
        for g in random.choices([w[0] for w in W],[w[1] for w in W],k=random.randint(1,nf)):R|=g
        t=time.time();st,q2,s,a,b=solve(R,c,q,min(per,END-time.time()+1));n+=1;stat[st]+=1
        if s is None:
            if n<6:print('solve',a,b,'none',st,'%.1fs'%(time.time()-t),flush=True)
            continue
        if n<6 or q2<q:print('solve rows',a,'free',b,'Q',q2,'proved' if st==4 else 'timeout','%.1fs'%(time.time()-t),flush=True)
        if s!=c:stat['moved']+=1
        c=s;q=q2
        with open(out,'w') as f:
            for x,v in c:f.write(''.join(map(str,x))+f' {v}\n')
    print('end Q',q,'pieces',pieces(m.read_sel(out)),dict(stat))
