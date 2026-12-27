"""Exact openings for a fixed trail order (DP), simulated annealing over the order. Openings at weight >= wmin."""
import sys, time, math, random; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np, numba as nb
from pm import *
from price2 import cyclic_words, openings
def setup(sel, wmin=2):
    Cs=cyclic_words(sel); T=len(Cs)
    nodes=[]; start=[0]
    for t,C in enumerate(Cs):
        ops=openings(C,wmin)
        # dedupe by (first7,last7,w)
        seen={}
        for w,run in ops:
            key=(run[:7],run[-7:])
            if key not in seen or seen[key][0]<w: seen[key]=(w,run)
        for w,run in seen.values(): nodes.append((t,w,run))
        start.append(len(nodes))
    n=len(nodes)
    P=np.array([[ord(c) for c in r[:7]] for t,w,r in nodes],np.int8)
    S=np.array([[ord(c) for c in r[-7:]] for t,w,r in nodes],np.int8)
    ov=ovmat(S,P)
    extra=np.array([3-w for t,w,r in nodes],np.int64)
    return Cs,nodes,np.array(start,np.int64),ov,extra
@nb.njit(parallel=True,cache=True)
def ovmat(S,P):
    n=S.shape[0]; M=np.zeros((n,n),np.int8)
    for i in nb.prange(n):
        for j in range(n):
            for k in range(7,0,-1):
                ok=True
                for a in range(k):
                    if S[i,7-k+a]!=P[j,a]: ok=False; break
                if ok: M[i,j]=k; break
    return M
@nb.njit(cache=True)
def dp(order,start,ov,extra,back):
    T=len(order); INF=10**9
    t0=order[0]; a0=start[t0]; b0=start[t0+1]
    f=extra[a0:b0].copy()
    for s in range(1,T):
        t=order[s]; a=start[t]; b=start[t+1]; tp=order[s-1]; ap=start[tp]; bp=start[tp+1]
        g=np.full(b-a,INF,np.int64)
        for j in range(a,b):
            best=INF; arg=-1
            for i in range(ap,bp):
                c=f[i-ap]+5-ov[i,j]
                if c<best: best=c; arg=i
            g[j-a]=best+extra[j]; back[s,j-a]=arg
        f=g
    return f.min(), np.argmin(f)
def anneal(Cs,nodes,start,ov,extra,iters=20000,T0=1.0,seed=0,order=None):
    rnd=random.Random(seed); T=len(Cs)
    maxw=int(max(start[i+1]-start[i] for i in range(T)))
    back=np.zeros((T,maxw),np.int64)
    order=np.array(order if order is not None else rnd.sample(range(T),T),np.int64)
    cur,_=dp(order,start,ov,extra,back); best=cur; bo=order.copy()
    if T<2: return best,bo                     # a single trail: nothing to order, only where to open it
    for it in range(iters):
        temp=T0*(1-it/iters)+1e-3
        o=order.copy(); i,j=sorted(rnd.sample(range(T),2))
        r=rnd.random()
        if r<0.4: o[i],o[j]=o[j],o[i]
        elif r<0.8:
            x=o[i]; o=np.delete(o,i); o=np.insert(o,j,x)
        else: o[i:j+1]=o[i:j+1][::-1].copy()
        c,_=dp(o,start,ov,extra,back)
        if c<=cur or rnd.random()<math.exp((cur-c)/temp):
            order=o; cur=c
            if c<best: best=c; bo=o.copy()
    return best,bo
def build(order,Cs,nodes,start,ov,extra):
    T=len(order); maxw=int(max(start[i+1]-start[i] for i in range(T)))
    back=np.zeros((T,maxw),np.int64)
    c,last=dp(np.array(order,np.int64),start,ov,extra,back)
    picks=[0]*T; j=start[order[-1]]+last
    for s in range(T-1,-1,-1):
        picks[s]=j
        if s: j=back[s,j-start[order[s]]]
    w=nodes[picks[0]][2]
    for s in range(1,T):
        k=int(ov[picks[s-1],picks[s]]); w+=nodes[picks[s]][2][k:]
    return c,w,picks
def price3(sel,iters=20000,restarts=4,wmin=2,seed=0):
    Cs,nodes,start,ov,extra=setup(sel,wmin)
    best=None
    for r in range(restarts):
        b,o=anneal(Cs,nodes,start,ov,extra,iters,seed=seed+r)
        if best is None or b<best[0]: best=(b,o)
    J=best[0]-5+0  # dp cost counts (5-ov) per join and extra per opening; first run has no join
    c,w,picks=build(best[1],Cs,nodes,start,ov,extra)
    return dict(T=len(Cs),Q=Q(sel),cost=int(c),len=len(w),opens2=sum(1 for p in picks if nodes[p][1]==2)), w
if __name__=='__main__':
    sel=read_sel(sys.argv[1]); t=time.time()
    r,w=price3(sel,int(sys.argv[2]),int(sys.argv[3]))
    print(r,'superperm',is_superperm(w),'%.0fs'%(time.time()-t))
