"""Enumerate n=6 kernels (six joints), one per mirror pair, and settle each exactly.
usage: solve6.py SCORE RMAX PROCS -> k6_SCORE_RMAX.jsonl  [kernel, status, loops|null, nodes]"""
from where import REPO, SHARED
import sys,time,json,collections
sys.path[:0]=[SHARED+"/experiments/refill",REPO]
import numpy as np, gk
from numba import njit
from multiprocessing import Pool
from superperm.kernel import tables
from superperm.route import route_to_string
from superperm.evaluator import is_superpermutation
N=6;NR=120;B5=4
t=tables(N);TC=t.tc_cycles.astype(np.int32);NQ=len(TC);J=gk.joint_tables(N)
@njit(cache=True)
def fs(oa,orr,ro,rn,onk,prio,cap,sol,NB):
    NR=onk.shape[0];no=oa.shape[0]
    cov=onk.copy();kill=np.zeros(no,np.int32);cn=np.zeros(NR,np.int32);par=np.full(NR,-1,np.int32);rem=0
    for r in range(NR):
        if not onk[r]: rem+=1;cn[r]=rn[r]
    D=rem//NB+2;sr=np.zeros(D,np.int32);si=np.zeros(D,np.int32);so=np.zeros(D,np.int32);dep=0;nodes=0;sel=True
    while True:
        if sel:
            if rem==0:
                for i in range(dep): sol[i]=so[i]
                return dep,nodes
            best=-1;bc=1<<30;bp=0
            for r in range(NR):
                if cov[r]: continue
                c=cn[r]
                if c<bc or (c==bc and prio[r]<bp):
                    best=r;bc=c;bp=prio[r]
                    if c==0: break
            sr[dep]=best;si[dep]=-1;sel=False
        r=sr[dep];found=-1;i=si[dep]+1
        while i<rn[r]:
            o=ro[r,i]
            if kill[o]==0:
                x=oa[o]
                while (not onk[x]) and cov[x]: x=par[x]
                ok=True
                if not onk[x]:
                    for b in range(NB):
                        if orr[o,b]==x: ok=False
                if ok: found=o;break
            i+=1
        si[dep]=i
        if found<0:
            dep-=1
            if dep<0: return -1,nodes
            o=so[dep]
            for b in range(NB-1,-1,-1):
                c=orr[o,b]
                for j in range(rn[c]):
                    o2=ro[c,j];kill[o2]-=1
                    if kill[o2]==0:
                        for b2 in range(NB): cn[orr[o2,b2]]+=1
                cov[c]=False;par[c]=-1
            rem+=NB;continue
        o=found;nodes+=1
        if nodes>cap: return -2,nodes
        for b in range(NB):
            c=orr[o,b];cov[c]=True;par[c]=oa[o]
            for j in range(rn[c]):
                o2=ro[c,j];kill[o2]+=1
                if kill[o2]==1:
                    for b2 in range(NB): cn[orr[o2,b2]]-=1
        rem-=NB;so[dep]=o;dep+=1;sel=True
def settle(ks,cap=3*10**7,seed=0):
    k=gk.gkernel(ks,0,N,J); onk=np.zeros(NR,bool);onk[k.cycles]=True
    if (NR-len(k.cycles))%B5: return "dead",None,0
    cnt=onk[TC].sum(1);cnt[k.forbidden]+=2
    oa=[];orr=[];oq=[]
    for q in range(NQ):
        if cnt[q]>=2: continue
        m=[int(r) for r in TC[q]]
        for a in ([r for r in m if onk[r]] or m): oa.append(a);orr.append([r for r in m if r!=a]);oq.append(q)
    if not oa: return ("live",[],0) if onk.all() else ("dead",None,0)
    oa=np.array(oa,np.int32);orr=np.array(orr,np.int32)
    lst=[[] for _ in range(NR)]
    for o in range(len(oa)):
        for r in orr[o]: lst[r].append(o)
    rn=np.array([len(x) for x in lst],np.int32);ro=np.full((NR,max(rn.max(),1)),-1,np.int32)
    rng=np.random.default_rng(seed)
    for r in range(NR):
        ro[r,:rn[r]]=rng.permutation(lst[r]) if lst[r] else []
    sol=np.zeros(200,np.int32)
    total=0
    for it,cp in enumerate((3000,30000,300000,cap)):
        prio=rng.permutation(NR).astype(np.int32)
        d,nd=fs(oa,orr,ro,rn,onk,prio,cp,sol,B5);total+=int(nd)
        if d!=-2: break
    if d==-1: return "dead",None,total
    if d==-2: return "open",None,total
    ch=sorted(int(oq[o]) for o in sol[:d]); route=gk.build_route_g(k,ch)
    assert route is not None and is_superpermutation(route_to_string(route,N),N),ks
    return "live",ch,total
def mirror(ks):
    rows=gk.parse(ks);ds=[d for d,j in rows][::-1];js=[gk.MIRROR[j] for d,j in rows[:-1]][::-1]
    return "".join(str(d)+(gk.MARK[js[i]] if i<len(js) else "") for i,d in enumerate(ds))
def work(ks): return (ks,)+settle(ks)
if __name__=="__main__":
    from enum6 import count,cyc,w1i,w2
    S,R,P=map(int,sys.argv[1:4]);t0=time.time();JJ=J.astype(np.int32)
    c,tot,_=count(JJ,cyc,w1i,w2,6,R,S,S,np.zeros((1,2),np.int8),np.zeros(1,np.int32),False)
    out=np.zeros((tot,2*R),np.int8);on=np.zeros(tot,np.int32)
    count(JJ,cyc,w1i,w2,6,R,S,S,out,on,True)
    ks=[gk.unparse([(int(o[2*i]),int(o[2*i+1])) for i in range(m)]) for o,m in zip(out,on)]
    can=sorted({min(k,mirror(k)) for k in ks});print("score",S,"rows<=",R,"kernels",tot,"up to mirror",len(can),round(time.time()-t0,1),flush=True)
    res=collections.Counter()
    with Pool(P) as p, open(f"k6_{S}_{R}.jsonl","w") as f:
        for r in p.imap_unordered(work,can,chunksize=50):
            res[r[1]]+=1;f.write(json.dumps(r)+"\n")
    print("score",S,dict(res),round(time.time()-t0,1),flush=True)
