import numpy as np
from numba import njit
@njit(cache=True)
def worm(at,val,pre,LP,G,tb,maxlen):
    """at[l]: state of loop l's row or -1; val: its length; pre[y]: state whose row lands on y or -1"""
    tails=np.empty(8,np.int32);heads=np.empty(8,np.int32);nt=0;nh=0
    if np.random.random()<0.35:
        l=np.random.randint(len(at))                      # turn a rowless loop into a row, or move a row
        x=np.random.randint(len(G))
        for _ in range(4000):
            if LP[x]==l: break
            x=np.random.randint(len(G))
        s=at[l]
        if s==x: return False
        if s>=0:
            p=pre[s];t=G[s,val[l]]
            if p==s: pre[s]=-1
            else: tails[nt]=p;nt+=1;pre[s]=-1;heads[nh]=t;nh+=1;pre[t]=-1
        at[l]=x;val[l]=0;tails[nt]=x;nt+=1;heads[nh]=x;nh+=1
    else:
        l=np.random.randint(len(at))
        if at[l]<0: return False
        x=at[l];y=G[x,val[l]];pre[y]=-1;val[l]=0
        tails[0]=x;heads[0]=y;nt=nh=1
    for step in range(maxlen):
        if nt==0: return True
        if np.random.random()<0.25:                   # drop a loose head
            j=np.random.randint(nh);b=heads[j];l=LP[b]
            i=-1
            for q in range(nt):
                if tails[q]==b: i=q
            at[l]=-1
            if i>=0:                                  # its own link is loose too: both ends go
                nt-=1;tails[i]=tails[nt];nh-=1;heads[j]=heads[nh]
            else:
                c=G[b,val[l]];pre[c]=-1;heads[j]=c
            val[l]=0
            continue
        i=np.random.randint(nt);x=tails[i]
        # choose v: straight to a loose head if possible, else by cost
        v=0
        w=np.empty(7);tot=0.0
        for u in range(1,7):
            y=G[x,u];w[u]=np.exp(-(6-u)/tb) if y>=0 else 0.0
            for q in range(nh):
                if heads[q]==y: w[u]*=6
            tot+=w[u]
        r=np.random.random()*tot
        for u in range(1,7):
            r-=w[u]
            if r<=0: v=u;break
        if v==0 or G[x,v]<0: continue
        y=G[x,v];ly=LP[y]
        j=-1
        for q in range(nh):
            if heads[q]==y: j=q
        if j>=0:
            val[LP[x]]=v;pre[y]=x;nt-=1;tails[i]=tails[nt];nh-=1;heads[j]=heads[nh];continue
        s=at[ly]
        if s==y:                                      # already landed on: the old lander is loose now
            p=pre[y]
            val[LP[p]]=0;val[LP[x]]=v;pre[y]=x;tails[i]=p;continue
        if s>=0:                                      # another row sits there: take it out
            if ly==LP[x] or nt>5: continue
            it=-1;ih=-1
            for q in range(nt):
                if tails[q]==s: it=q
            for q in range(nh):
                if heads[q]==s: ih=q
            if ih<0:
                p=pre[s];pre[s]=-1
                if p!=s: val[LP[p]]=0;tails[nt]=p;nt+=1
            else: nh-=1;heads[ih]=heads[nh];p=-1
            if it<0:
                t=G[s,val[ly]]
                if p!=s: pre[t]=-1;heads[nh]=t;nh+=1
            else:
                nt-=1;tails[it]=tails[nt]
                if i==nt: i=it
        at[ly]=y;val[ly]=0;val[LP[x]]=v;pre[y]=x;tails[i]=y
    return False
