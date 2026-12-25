"""Leak checks: shared stretches (either direction) and same 1-cycles up to renaming the letters or reversing."""
from where import REPO, SHARED
import sys,math,collections
sys.path.insert(0,REPO)
import numpy as np
from superperm import routes as R
from superperm.kernel import tables
J={};MASK=(1<<61)-1
P1=np.uint64(0x9E3779B97F4A7C15);P2=np.uint64(0xC2B2AE3D27D4EB4F)
def codes(r):
    p=R.parse(r);d=np.array([x for x,_ in p],np.uint64);j=[]
    for _,a in p[:-1]: j.append(J.setdefault(a,len(J)+1))
    return d,np.array(j,np.uint64)
POW=np.array([pow(int(P1),i,1<<64) for i in range(400)],np.uint64)
def mix(x):
    x=(x^(x>>np.uint64(31)))*P2;return x^(x>>np.uint64(29))
def hashes(r,ws):
    """hash of every stretch of w rows, the same for a stretch and its mirror image"""
    out={}
    seqs=[]
    for t in (r,R.mirror(r)):
        d,j=codes(t);s=np.zeros(2*len(d)-1,np.uint64);s[::2]=d;s[1::2]=j+np.uint64(16);s=mix(s+np.uint64(7))
        c=np.concatenate([[np.uint64(0)],np.cumsum(s*POW[:len(s)],dtype=np.uint64)]);seqs.append((len(d),c))
    m=seqs[0][0]
    for w in ws:
        if w>m: break
        i=np.arange(m-w+1);h=[]
        for _,c in seqs: h.append(mix((c[2*i+2*w-1]-c[2*i])*POW[390-2*i]))
        out[w]=np.minimum(h[0],h[1][::-1])
    return out
def related(held,others,frac=2/3,by="held"):
    """indices of `others` that share with some held route a stretch covering `frac` of the held route (by="held") or of itself"""
    need=lambda k:max(1,math.ceil(frac*k-1e-9));acc=collections.defaultdict(list);bad=[]
    want={need(len(R.parse(r))) for r in (held if by=="held" else others)}
    for r in held:
        k=len(R.parse(r))
        for w,h in hashes(r,[need(k)] if by=="held" else sorted(want)).items(): acc[w].append(h)
    tab={w:np.unique(np.concatenate(h)) for w,h in acc.items()}
    for i,r in enumerate(others):
        for w,h in hashes(r,sorted(tab) if by=="held" else [need(len(R.parse(r)))]).items():
            if w in tab and (tab[w][np.minimum(np.searchsorted(tab[w],h),len(tab[w])-1)]==h).any(): bad.append(i);break
    return bad
_N={}
def shape(cycles,n):
    """a fingerprint of a set of 1-cycles that does not change under renaming letters or reversing"""
    if n not in _N:
        tc=tables(n).tc_cycles;at=[[] for _ in range(tables(n).n_cycles)]
        for q,m in enumerate(tc):
            for c in m: at[int(c)].append(q)
        _N[n]=(np.array(tc),np.array(at))
    tc,at=_N[n];x=np.ones(len(at),np.uint64);x[list(cycles)]=np.uint64(5)
    for _ in range(4):
        q=mix(mix(x)[tc].sum(1,dtype=np.uint64)+np.uint64(3));x=mix(x*np.uint64(3)+mix(q)[at].sum(1,dtype=np.uint64))
    return int(np.sort(x)[0])^int(mix(x).sum(dtype=np.uint64))
