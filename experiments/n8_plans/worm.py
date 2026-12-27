"""Annealing over complete n=8 plans with a worm move: undo one row's link, repair at the loose ends until closed again.
Objective Q + A*E. E = letters needed to join the closed trails, estimated as 2 for each trail of 6 slices and 1 for
each longer one, less 1 (fitted on 14 plans that were joined exactly: 24 estimated 27, 1 estimated 1, 21 estimated 18).  usage: worm.py START.json|none A T0 T1 SECONDS SEED OUT.jsonl"""
import sys,time,json
import numpy as np
from numba import njit
from pm import *
IDS={}
def pid(s): return IDS.setdefault(s,len(IDS))
NX=len(STATES);LP=np.array([LIDX[canon(x)] for x in STATES],np.int32)
G=np.full((NX,7),-1,np.int32)
for i,x in enumerate(STATES):
    for v in range(1,7): G[i,v]=SIDX[gstep(x,v)]
def table():
    A=np.full((NX,7,12,2),-1,np.int32)
    for i,x in enumerate(STATES):
        for v in range(7):
            for k,(_,s) in enumerate(option_slices(x,v)): A[i,v,k]=pid(s[:5]),pid(s[-5:])
    return A
SL=table();NP=len(IDS);HEAD=np.array([SIDX[L] for L in LOOPS],np.int32)
@njit(cache=True)
def joins_n(at,val,SL,HEAD,nxt,mark,tk):
    ps=np.empty(1400,np.int32);m=0
    for l in range(120):
        x=at[l];v=val[l] if x>=0 else 0
        if x<0: x=HEAD[l]
        for k in range(12):
            a=SL[x,v,k,0]
            if a<0: break
            nxt[a]=SL[x,v,k,1];ps[m]=a;m+=1
    c=0
    for i in range(m):
        a=ps[i]
        if mark[a]==tk: continue
        k=0
        while mark[a]!=tk: mark[a]=tk;a=nxt[a];k+=1
        c+=2 if k<=6 else 1
    return c-1
@njit(cache=True)
def worm(at,val,pre,LP,G,tb,maxlen):
    """at[l]: state of loop l's row or -1; val: its length; pre[y]: state whose row lands on y or -1"""
    tails=np.empty(8,np.int32);heads=np.empty(8,np.int32);nt=0;nh=0
    if np.random.random()<0.35:
        l=np.random.randint(120)                      # turn a rowless loop into a row, or move a row
        x=np.random.randint(720)
        for _ in range(4000):
            if LP[x]==l: break
            x=np.random.randint(720)
        s=at[l]
        if s==x: return False
        if s>=0:
            p=pre[s];t=G[s,val[l]]
            if p==s: pre[s]=-1
            else: tails[nt]=p;nt+=1;pre[s]=-1;heads[nh]=t;nh+=1;pre[t]=-1
        at[l]=x;val[l]=0;tails[nt]=x;nt+=1;heads[nh]=x;nh+=1
    else:
        l=np.random.randint(120)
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
            y=G[x,u];w[u]=np.exp(-(6-u)/tb)
            for q in range(nh):
                if heads[q]==y: w[u]*=6
            tot+=w[u]
        r=np.random.random()*tot
        for u in range(1,7):
            r-=w[u]
            if r<=0: v=u;break
        if v==0: v=6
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
@njit(cache=True)
def cost(at,val):
    q=0
    for l in range(120):
        if at[l]>=0: q+=6-val[l]
    return q
def arrays(sel):
    at=np.full(120,-1,np.int32);val=np.zeros(120,np.int32);pre=np.full(NX,-1,np.int32)
    for L,(x,v) in sel.items():
        if v: at[LIDX[L]]=SIDX[x];val[LIDX[L]]=v;pre[SIDX[gstep(x,v)]]=SIDX[x]
    return at,val,pre
def sel_of(at,val): return {L:((STATES[at[i]],int(val[i])) if at[i]>=0 else (L,0)) for i,L in enumerate(LOOPS)}
