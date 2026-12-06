import numpy as np, time, sys
from superperm.kernel import *
from superperm import route_to_string, evaluate
def dfs_complete(kernel, rng, node_limit=20000):
    t=tables(kernel.n); members=t.tc_cycles; n=kernel.n
    group0=np.arange(t.n_cycles); group0[kernel.cycles]=kernel.cycles[0]
    allowed0=np.ones(t.n_two_cycles,bool); allowed0[kernel.forbidden]=False
    nodes=0; best=10**9
    target_groups=1
    stack=[(group0,allowed0,[],t.n_cycles-len(kernel.cycles)+1,None)]
    # iterative DFS: each frame holds remaining options lazily
    def expand(group,allowed,left):
        g=np.sort(group[members],axis=1)
        live=allowed&(g[:,1:]!=g[:,:-1]).all(axis=1)
        if not live.any(): return None,live
        counts=np.bincount(group[members[live]].ravel(),minlength=t.n_cycles)
        present=np.bincount(group,minlength=t.n_cycles)>0
        if (counts[present]==0).any(): return None,live
        key=np.where(present,counts+rng.random(t.n_cycles)*0.5,np.inf)
        target=int(np.argmin(key))
        opts=np.flatnonzero(live&(group[members]==target).any(axis=1))
        rng.shuffle(opts)
        return list(opts),live
    frames=[]
    group,allowed,chosen,left=group0,allowed0,[],t.n_cycles-len(kernel.cycles)+1
    opts,live=expand(group,allowed,left)
    frames.append([group,allowed,chosen,left,opts or []])
    while frames and nodes<node_limit:
        f=frames[-1]
        if not f[4]:
            frames.pop(); continue
        pick=int(f[4].pop()); nodes+=1
        group=f[0].copy(); allowed=f[1].copy()
        merged=group[members[pick]]; group[np.isin(group,merged)]=merged[0]
        allowed[pick]=False
        # also: sibling options tried earlier at this frame stay excluded below (pick is "not used" in later siblings)
        f[1][pick]=False
        chosen=f[2]+[pick]; left=f[3]-(n-2)
        best=min(best,left)
        if left==1: return chosen,nodes,best
        opts,live=expand(group,allowed,left)
        if opts: frames.append([group,allowed,chosen,left,opts])
    return None,nodes,best
if __name__=="__main__":
    n=int(sys.argv[1]); dig=sys.argv[2]; lim=int(sys.argv[3])
    k=make_kernel(dig,0,n); rng=np.random.default_rng(int(sys.argv[4]) if len(sys.argv)>4 else 0)
    t0=time.time(); ch,nodes,best=dfs_complete(k,rng,lim)
    out=None
    if ch:
        r=build_route(k,ch); s=route_to_string(r,n) if r is not None else None
        out=(len(s),evaluate(s,n).valid) if s else "route failed"
    print(n,dig,"nodes",nodes,"best left",best,out,round(time.time()-t0,1),"s",flush=True)
