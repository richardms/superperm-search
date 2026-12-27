"""Plans invariant under a group of relabelings of the six symbols: worm search on the quotient."""
import sys,time,json,itertools
from worm import *
from sworm_core import worm as qworm
P6=list(itertools.permutations(range(6)))
mul=lambda a,b: tuple(a[i] for i in b)
def close(gens):
    e=tuple(range(6));H={e};fr=[e]
    while fr:
        n=[]
        for h in fr:
            for g in gens:
                k=mul(g,h)
                if k not in H: H.add(k);n.append(k)
        fr=n
    return frozenset(H)
def classes():
    """one group from each conjugacy class of subgroups of S6 with at most 120 elements"""
    inv={p:tuple(p.index(i) for i in range(6)) for p in P6};gen={}
    for a in P6: gen.setdefault(close([a]),a)
    out=[];seen=set();fr=[close([])]
    while fr:
        n=[]
        for H in fr:
            if H in seen: continue
            out.append(H)
            for p in P6: seen.add(frozenset(mul(mul(p,h),inv[p]) for h in H))
            if len(H)<=24:
                for c,g in gen.items():
                    if g not in H:
                        K=close(list(H)+[g])
                        if len(K)<=120 and K not in seen: n.append(K)
        fr=list(set(n))
    return sorted(out,key=lambda h:(len(h),sorted(h)))
def load_classes(path='groups.json'):
    import os
    if not os.path.exists(path): json.dump([sorted(H) for H in classes()],open(path,'w'))
    return [frozenset(map(tuple,H)) for H in json.load(open(path))]
def quotient(H):
    rep=np.full(720,-1);reps=[];orb=[]
    for i,x in enumerate(STATES):
        if rep[i]<0:
            o=[SIDX[tuple(h[c] for c in x)] for h in H]
            assert len(set(o))==len(H)
            for j in o: rep[j]=len(reps)
            reps.append(i);orb.append(o)
    good=[len({int(LP[j]) for j in o})==len(H) for o in orb]
    lid={};lp=np.full(len(reps),-1,np.int32)
    for i,o in enumerate(orb):
        if good[i]: lp[i]=lid.setdefault(min(int(LP[j]) for j in o),len(lid))
    g=np.full((len(reps),7),-1,np.int32)
    for i,r in enumerate(reps):
        if good[i]:
            for v in range(1,7):
                y=rep[G[r,v]]
                if good[y]: g[i,v]=y
    return np.array(orb,np.int32),lp,g,len(lid)
@njit(cache=True)
def expand(at,val,orb,LP,fa,fv):
    fa[:]=-1;fv[:]=0
    for l in range(len(at)):
        if at[l]>=0:
            for z in orb[at[l]]: fa[LP[z]]=z;fv[LP[z]]=val[l]
@njit(cache=True)
def sanneal(at,val,pre,lp,g,orb,LP,SL,HEAD,NP,A,T0,T1,steps,seed,keep10):
    np.random.seed(seed);nxt=np.zeros(NP,np.int32);mark=np.zeros(NP,np.int64);tk=1
    fa=np.full(120,-1,np.int32);fv=np.zeros(120,np.int32);expand(at,val,orb,LP,fa,fv)
    q=cost(fa,fv);t=joins_n(fa,fv,SL,HEAD,nxt,mark,tk);cur=q+A*t;h=orb.shape[1]
    a2=at.copy();v2=val.copy();p2=pre.copy();out=np.full((3000,242),-9,np.int32);no=0;bq=q;bt=t
    for it in range(steps):
        T=h**0.7*T0*(T1/T0)**(it/steps)
        a2[:]=at;v2[:]=val;p2[:]=pre
        if not qworm(a2,v2,p2,lp,g,0.5+1.5*np.random.random(),40): continue
        tk+=1;expand(a2,v2,orb,LP,fa,fv);q2=cost(fa,fv);t2=joins_n(fa,fv,SL,HEAD,nxt,mark,tk);c=q2+A*t2
        if c<=cur or np.random.random()<np.exp((cur-c)/T):
            if (a2!=at).any() or (v2!=val).any():
                if q2+A*t2<bq+A*bt: bq=q2;bt=t2
                if 10*(q2+t2)<=keep10 and no<3000: out[no,0]=q2;out[no,1]=t2;out[no,2:122]=fa;out[no,122:]=fv;no+=1
            at[:]=a2;val[:]=v2;pre[:]=p2;cur=c;q=q2;t=t2
    return bq,bt,out[:no]
