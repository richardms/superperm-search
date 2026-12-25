"""All ways to fill a short gap with the same number of rows and the same score (six joints)."""
from where import REPO, SHARED
import sys
sys.path.insert(0,REPO)
import numpy as np
from numba import njit
from superperm import routes as R
from superperm.kernel import tables
JC=["321","4321","312","4312","132","213"];PEN=np.array([0,1,0,1,0,0])
def ctx(n):
    t=tables(n);return np.stack([R.join_table(n,c) for c in JC]).astype(np.int32),t.cyc.astype(np.int32),t.w1_inv.astype(np.int32),t.w2.astype(np.int32)
@njit(cache=True)
def fills(J,cyc,w1i,w2,PEN,x0,target,L,want,seen,dmax,out):
    """x0: permutation left by the row before; target: entry of the row after (-1: free end); want = rings - (n-2)*extra letters"""
    ent=np.zeros(L+1,np.int32);d=np.zeros(L+1,np.int32);ji=np.zeros(L+1,np.int32);j=np.full(L+1,-1,np.int32);ex=np.zeros(L+1,np.int32)
    ring=np.zeros((L+1,7),np.int32);val=np.zeros(L+2,np.int32);tot=0;lev=-1;jj=0;nn=dmax-1
    # level loop: choose join into level lev+1, then lengths
    stackj=np.zeros(L+1,np.int32);lev=0;mode=0
    stackj[0]=-1
    while lev>=0:
        # next join into level lev
        for i in range(d[lev]): seen[ring[lev,i]]=False
        d[lev]=0
        stackj[lev]+=1
        if stackj[lev]>=J.shape[0]:
            stackj[lev]=-1;lev-=1
            if lev<0: break
            # continue extending row lev by one
            go=True
        else:
            a=x0 if lev==0 else ex[lev-1]
            ent[lev]=J[stackj[lev],a];go=True
        while go:
            e=ent[lev] if d[lev]==0 else w2[ex[lev]]
            if d[lev]>=dmax or seen[cyc[e]]: break
            c=cyc[e];seen[c]=True;ring[lev,d[lev]]=c;ex[lev]=w1i[e];d[lev]+=1
            v=(val[lev-1] if lev else 0)+d[lev]-nn*PEN[stackj[lev]]
            val[lev]=v
            if lev==L-1:
                for q in range(J.shape[0] if target>=0 else 1):
                    if target>=0 and J[q,ex[lev]]!=target: continue
                    if v-(nn*PEN[q] if target>=0 else 0)!=want: continue
                    if tot<out.shape[0]:
                        for i in range(L): out[tot,2*i]=stackj[i];out[tot,2*i+1]=d[i]
                        out[tot,2*L]=q if target>=0 else -1
                    tot+=1
            else:
                lev+=1;stackj[lev]=-1;d[lev]=0
                break
    return tot
