"""Annealing over closed tours of all permutations that a relabeling group leaves unchanged.  A state gives every permutation
one successor (1 to 4 letters), so it is a set of closed tours; cost = extra letters + LAM * (tours - 1),
with LAM rising from L0 to L1 while the temperature falls.
usage: tour.py N GROUP L0,L1 T0 T1 STEPS SECONDS SEED      GROUP: cycle types of generators, e.g. 5 or 2.2 or 3.3 or 7; 1 = none"""
import sys,time,json,itertools
import os;sys.path[:0]=[os.environ.get('SUPERPERM_REPO') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')]
import numpy as np
from numba import njit
from superperm.kernel import tables
from superperm.perms import all_perms,perm_index_table
from superperm.route import route_to_string
from superperm.evaluator import is_superpermutation
CODES=["1","21","321","312","132","213","4321","4312"]
def setup(n,G):
    P=all_perms(n).astype(np.int64);place=n**np.arange(n-1,-1,-1);ix=perm_index_table(n);lo=int(P.min())
    S=np.stack([ix[np.concatenate([P[:,len(c):],P[:,[int(z)-1 for z in c]]],1)@place] for c in CODES],1).astype(np.int64)
    gens=[tuple(g) for g in G];e=tuple(range(n));H=[e];i=0
    while i<len(H):
        for g in gens:
            k=tuple(g[z] for z in H[i])
            if k not in H: H.append(k)
        i+=1
    k=len(H);img=np.stack([ix[(np.array(h)[P-lo]+lo)@place] for h in H],1)
    rep=np.full(len(P),-1);who=np.zeros(len(P),np.int64);reps=[]
    for p in range(len(P)):
        if rep[p]<0:
            for j in range(k): rep[img[p,j]]=len(reps);who[img[p,j]]=j
            reps.append(p)
    hid={h:i for i,h in enumerate(H)};mul=np.array([[hid[tuple(a[z] for z in b)] for b in H] for a in H])
    reps=np.array(reps);succ=rep[S[reps]];volt=who[S[reps]]
    order=[]
    for j in range(k):
        o,x=1,j
        while x!=0: x=mul[x,j];o+=1
        order.append(o)
    return dict(P=P,S=S,reps=reps,img=img,rep=rep,who=who,succ=succ,volt=volt,mul=mul,order=np.array(order),k=k,n=n,W=np.array([len(c) for c in CODES]))
@njit(cache=True)
def tours(s,succ,volt,mul,order,k,mark,tk):
    c=0
    for a0 in range(len(s)):
        if mark[a0]==tk: continue
        a=a0;v=0
        while mark[a]!=tk: mark[a]=tk;v=mul[v,volt[a,s[a]]];a=succ[a,s[a]]
        c+=k//order[v]
    return c
@njit(cache=True)
def anneal(succ,volt,mul,order,k,W,lam0,lam1,T0,T1,steps,seed,s,mx):
    np.random.seed(seed);N=len(s);pre=np.empty(N,np.int64)
    for a in range(N): pre[succ[a,s[a]]]=a
    mark=np.zeros(N,np.int64);tk=1;c=tours(s,succ,volt,mul,order,k,mark,tk);x=0;lam=lam0
    for a in range(N): x+=W[s[a]]-1
    cur=k*x+lam*(c-1);best=1e9;bs=s.copy();ca=np.empty(mx,np.int64);co=np.empty(mx,np.int64);M=len(W);pr=np.empty(M);ew=np.empty(M);closed=0;acc=0
    for it in range(steps):
        if it%1000==0: lam=lam0+(lam1-lam0)*it/steps;cur=k*x+lam*(c-1)
        T=T0*(T1/T0)**(it/steps);tb=.35+.6*np.random.random()
        a=np.random.randint(N);goal=succ[a,s[a]];m=0;dx=0;ok=False
        for u in range(M): ew[u]=np.exp(-(W[u]-1)/tb)
        while m<mx:
            tot=0.
            for u in range(M):
                pr[u]=ew[u] if u!=s[a] else 0.
                if m>0 and succ[a,u]==goal and u!=s[a]: pr[u]*=20
                tot+=pr[u]
            r=np.random.random()*tot;u=0
            while u<M-1 and r>=pr[u]: r-=pr[u];u+=1
            if pr[u]==0: break
            ca[m]=a;co[m]=s[a];m+=1;dx+=W[u]-W[s[a]]
            b=succ[a,u];s[a]=u
            if b==goal: pre[b]=a;ok=True;break
            p=pre[b];pre[b]=a;a=p
        if ok:
            closed+=1
            thr=cur-T*np.log(np.random.random()+1e-300)
            if k*(x+dx)+lam*(max(c-k*m,1)-1)>thr:         # m new links join at most k*m tours: too dear whatever the count
                for i in range(m-1,-1,-1): s[ca[i]]=co[i]
                for i in range(m): pre[succ[ca[i],s[ca[i]]]]=ca[i]
                continue
            tk+=1;c2=tours(s,succ,volt,mul,order,k,mark,tk);n2=k*(x+dx)+lam*(c2-1)
            if n2<=thr:
                acc+=1;cur=n2;x+=dx;c=c2
                if k*x+lam1*(c-1)<best-1e-9: best=k*x+lam1*(c-1);bs[:]=s
                continue
        for i in range(m-1,-1,-1): s[ca[i]]=co[i]
        for i in range(m): pre[succ[ca[i],s[ca[i]]]]=ca[i]
        pre[succ[a,s[a]]]=a
    return best,bs,closed,acc
def string(D,s):
    """cut the single tour at its longest step; None if there is more than one tour"""
    n=D['n'];nx=np.empty(len(D['P']),np.int64);w=np.empty(len(nx),np.int64)
    for a in range(len(s)):
        for j in range(D['k']):
            p=D['img'][D['reps'][a],j];nx[p]=D['S'][p,s[a]];w[p]=D['W'][s[a]]
    c=int(np.argmax(w));p=nx[c];r=[p]
    while p!=c: p=nx[p];r.append(p)
    if len(r)!=len(nx): return None
    t=route_to_string(np.array(r),n);return t if is_superpermutation(t,n) else None
def join(D,s,most=8):
    """cheapest way to open every tour once (at a step of 2 letters or more) and chain them; exact over opening places"""
    n=D['n'];P=D['P'];N=len(P);nx=np.empty(N,np.int64);w=np.empty(N,np.int64)
    for a in range(len(s)):
        for j in range(D['k']): p=D['img'][D['reps'][a],j];nx[p]=D['S'][p,s[a]];w[p]=D['W'][s[a]]
    t=np.full(N,-1);c=0
    for a in range(N):
        if t[a]<0:
            while t[a]<0: t[a]=c;a=nx[a]
            c+=1
    if c>most: return None
    cut=np.flatnonzero(w>=2)
    for q in range(c):
        if not (t[cut]==q).any(): cut=np.append(cut,np.flatnonzero(t==q))
    tail,head=P[cut],P[nx[cut]];m=len(cut);J=np.full((m,m),n,np.int64)
    for o in range(1,n): J[(tail[:,None,n-o:]==head[None,:,:o]).all(2)]=n-o
    tc=t[cut];f={(1<<q,q):(np.where(tc==q,-w[cut],10**6),None,None) for q in range(c)}
    for size in range(2,c+1):
        g={}
        for (S,q),fv in f.items():
            v=fv[0]
            if bin(S).count('1')!=size-1: continue
            z=v[:,None]+J;arg=z.argmin(0);val=z[arg,np.arange(m)]-w[cut]
            for r in range(c):
                if S>>r&1: continue
                vv=np.where(tc==r,val,10**6);k=(S|1<<r,r)
                if k not in g: g[k]=(vv.copy(),np.full(m,q),arg.copy())
                else:
                    b=vv<g[k][0];g[k][0][b]=vv[b];g[k][1][b]=q;g[k][2][b]=arg[b]
        f.update(g)
    full=(1<<c)-1;q=min(range(c),key=lambda q:f[full,q][0].min());i=int(f[full,q][0].argmin());S=full;order=[]
    while True:
        order.append(i);e=f[S,q]
        if e[1] is None: break
        S2=S^(1<<q);q,i=int(e[1][i]),int(e[2][i]);S=S2
    route=[]
    for i in order[::-1]:
        p=nx[cut[i]];route.append(p)
        while p!=cut[i]: p=nx[p];route.append(p)
    x=route_to_string(np.array(route),n);return x if is_superpermutation(x,n) else None
def group(n,spec):
    if spec=='1': return []
    G=[]
    for g in spec.split('/'):
        p=list(range(n));i=0
        for l in map(int,g.split('.')):
            for q in range(l): p[i+q]=i+(q+1)%l
            i+=l
        G.append(p)
    return G
if __name__=='__main__':
    n,spec=int(sys.argv[1]),sys.argv[2];lam,lam1=map(float,sys.argv[3].split(','));T0,T1=map(float,sys.argv[4:6]);steps,secs,seed=int(float(sys.argv[6])),float(sys.argv[7]),int(sys.argv[8])
    D=setup(n,group(n,spec));t0=time.time();r=0;L=[]
    while time.time()-t0<secs:
        s=np.zeros(len(D['reps']),np.int64);b,s,cl,ac=anneal(D['succ'],D['volt'],D['mul'],D['order'],D['k'],D['W'],lam,lam1,T0*D['k']**.5,T1*D['k']**.5,steps,seed*1000+r,s,30);r+=1
        assert len(set(D['succ'][np.arange(len(s)),s].tolist()))==len(s)
        c=tours(s,D['succ'],D['volt'],D['mul'],D['order'],D['k'],np.zeros(len(s),np.int64),1);t=string(D,s) if c==1 else None
        L.append((len(t) if t else 9999,round(float(b),1),int(c)));
    print(n,spec,'k',D['k'],lam,T0,T1,steps,'runs',r,'closed',cl,'acc',ac,'best',sorted(L)[:6],f'{time.time()-t0:.0f}s',flush=True)
