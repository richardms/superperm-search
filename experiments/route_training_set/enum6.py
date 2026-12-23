"""count n=6 kernels by rows and score, canonical up to mirror"""
from where import REPO, SHARED
import sys,time
sys.path[:0]=[SHARED+"/experiments/refill",REPO]
import numpy as np, gk
from numba import njit
from superperm.kernel import tables
N=6
t=tables(N); J=gk.joint_tables(N).astype(np.int32)
cyc=t.cyc.astype(np.int32); w1i=t.w1_inv.astype(np.int32); w2=t.w2.astype(np.int32)
@njit(cache=True)
def count(J,cyc,w1i,w2,nj,Rmax,smin,smax,out,outn,store):
    # DFS over rows; score = rings - 4*(rows+w4)
    M=Rmax
    seen=np.zeros(120,np.bool_)
    ent=np.zeros(M+1,np.int32); d=np.zeros(M+1,np.int8); jt=np.full(M+1,-1,np.int8); ex=np.zeros(M+1,np.int32)
    ring=np.zeros((M+1,5),np.int32); sc=np.zeros(M+2,np.int32)
    cnt=np.zeros((M+1,40),np.int64); tot=0
    lev=0; ent[0]=0; d[0]=0; nodes=0
    while lev>=0:
        # extend row by one ring, or if fail, pop
        # state: row lev has d[lev] rings, jt[lev] next joint to try
        if jt[lev]==-1:
            # try add ring
            if d[lev]<5:
                e=ent[lev] if d[lev]==0 else w2[ex[lev]]
                c=cyc[e]
                if not seen[c]:
                    seen[c]=True; ring[lev,d[lev]]=c; ex[lev]=w1i[e]; d[lev]+=1; nodes+=1
                    s=sc[lev]+d[lev]-4
                    if smin<=s<=smax:
                        cnt[lev+1,s+20]+=1
                        if store and tot<out.shape[0]:
                            for i in range(lev+1):
                                out[tot,2*i]=d[i]; out[tot,2*i+1]=jt[i] if i<lev else -1
                            outn[tot]=lev+1
                        tot+=1
                    jt[lev]=0
                    continue
            # cannot add: remove all rings of row, pop
            for i in range(d[lev]): seen[ring[lev,i]]=False
            d[lev]=0
            lev-=1
            if lev>=0: jt[lev]+=1
            continue
        j=jt[lev]
        if j>=nj or lev+1>=M:
            jt[lev]=-1; continue
        ns=sc[lev]+d[lev]-4-(4 if (j==1 or j==3) else 0)
        # best future: each row gains <=1
        if ns+(M-lev-1)<smin or seen[cyc[J[j,ex[lev]]]]:
            jt[lev]+=1; continue
        lev+=1; sc[lev]=ns; ent[lev]=J[j,ex[lev-1]]; d[lev]=0; jt[lev]=-1
    return cnt,tot,nodes
if __name__=="__main__":
    nj=int(sys.argv[1]);smin=int(sys.argv[3])
    for R in range(4,int(sys.argv[2])+1):
        t0=time.time()
        c,tot,nodes=count(J,cyc,w1i,w2,nj,R,smin,8,np.zeros((1,2),np.int8),np.zeros(1,np.int32),False)
        print(R,"nodes",nodes,{s-20:int(c[:,s].sum()) for s in range(40) if c[:,s].any()},round(time.time()-t0,1),flush=True)
