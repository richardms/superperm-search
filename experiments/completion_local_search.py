import numpy as np, time, sys
from superperm.kernel import *
from superperm import route_to_string, evaluate
def local_search(kernel, rng, seconds=120, T0=0.6, sample=6, init=None, verbose=True):
    t=tables(kernel.n); n=kernel.n; C=t.n_cycles; NT=t.n_two_cycles; mem=t.tc_cycles
    m=(C-len(kernel.cycles))//(n-2)
    allowed=np.ones(NT,bool); allowed[kernel.forbidden]=False
    kc=kernel.cycles
    cyc_tcs=[[] for _ in range(C)]
    for i in range(NT):
        if allowed[i]:
            for c in mem[i]: cyc_tcs[int(c)].append(i)
    krows=np.r_[kc, mem.ravel()*0][:len(kc)]
    memL=mem.tolist(); kcl=kc.tolist()
    def comps(Tarr):
        parent=list(range(C+1))
        def find(a):
            while parent[a]!=a:
                parent[a]=parent[parent[a]]; a=parent[a]
            return a
        for c in kcl: parent[find(c)]=C
        k=C-len(kcl)+1
        for ti in Tarr.tolist():
            g=memL[ti]; r=find(g[0])
            for c in g[1:]:
                rc=find(c)
                if rc!=r:
                    if rc==C: parent[r]=C; r=C
                    else: parent[rc]=r
                    k-=1
        lab=np.fromiter((find(c) for c in range(C+1)),dtype=np.int64,count=C+1)
        return k, lab
    inT=np.zeros(NT,bool)
    if init is None:
        from superperm.complete import try_complete
        ch,_=try_complete(kernel,rng); 
    else: ch=list(init)
    inT[ch]=True
    # fill up to m with random allowed
    while inT.sum()<m:
        c=int(rng.choice(np.flatnonzero(allowed&~inT))); inT[c]=True
    Tarr=np.flatnonzero(inT); E,lab=comps(Tarr); E-=1
    best=E; t0=time.time(); it=0; last=t0
    while E>0 and time.time()-t0<seconds:
        it+=1
        temp=T0*(1-(time.time()-t0)/seconds)+0.05
        main=lab[C]
        off=np.flatnonzero(lab[:C]!=main)
        u=int(rng.choice(off))
        opts=[x for x in cyc_tcs[u] if not inT[x]]
        if not opts: continue
        add=int(opts[rng.integers(len(opts))])
        cand=rng.choice(Tarr,size=min(sample,len(Tarr)),replace=False)
        bestE=None
        for rem in cand:
            T2=np.append(Tarr[Tarr!=rem],add)
            e2,l2=comps(T2); e2-=1
            if bestE is None or e2<bestE: bestE,bestT,bestL=e2,T2,l2; brem=rem
        d=bestE-E
        if d<=0 or rng.random()<np.exp(-d/temp):
            inT[brem]=False; inT[add]=True; Tarr=np.sort(bestT); E=bestE
            E,lab=comps(Tarr); E-=1
            if E<best: best=E
        if verbose and time.time()-last>30:
            last=time.time(); print("  t",round(last-t0),"it",it,"E",E,"best",best,flush=True)
    return (Tarr if E==0 else None), best, it
if __name__=="__main__":
    n=int(sys.argv[1]); dig=sys.argv[2]; secs=float(sys.argv[3]); seed=int(sys.argv[4])
    k=make_kernel(dig,0,n); rng=np.random.default_rng(seed)
    T,best,it=local_search(k,rng,secs,T0=float(sys.argv[5]) if len(sys.argv)>5 else 0.6)
    out=None
    if T is not None:
        r=build_route(k,T.tolist()); s=route_to_string(r,n) if r is not None else None
        out=(len(s),evaluate(s,n).valid) if s else "route failed"
        if s: open(f"/tmp/found_{n}_{dig}_{seed}.txt","w").write(s+"\n")
    print(n,dig,"best E",best,"iters",it,out,flush=True)
