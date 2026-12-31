"""candidate rows: base variants, images of the record's join groups under the base's 48 symmetries, optionally rows of small swaps on the base"""
import json,re
from mot import *
def group():
    import os
    if os.environ.get('GRP'):return [tuple(range(8))] if os.environ['GRP']=='-' else [tuple(map(int,l)) for l in open(os.environ['GRP']).read().split()]
    H=[tuple(map(int,l)) for l in open('g8/gbase').read().split()];return H
SG=(5,4,3,2,1,0,6,7);ps=lambda p:tuple(p[i] for i in SG)
def images(rows,H):
    o=set()
    for x,v in rows:
        q=ps(m.gstep(x,v))
        for h in H:o.add((tuple(h[i] for i in x),v));o.add((tuple(h[i] for i in q),v))
    return o
def candidates(extra=(),smax=-99,files=()):
    H=group();A=[m.read_sel(f'base{i}.sel') for i in range(4)];b=m.read_sel('e0483.sel');R=set()
    for a in A:R|={(x,v) for x,v in a.values()}
    R|=images({(x,v) for x,v in b.values()},H)
    for f in extra:R|=images({(x,v) for x,v in m.read_sel(f).values() if v},H)
    X=set()
    for f in files:
        for l in open(f):
            a,q,x,v=l.split()
            if int(a)<=smax:X.add((tuple(map(int,x)),int(v)))
    R|=images(X,H)
    # drop rows that can never be entered or left
    while 1:
        hd={x for x,v in R};tl={m.gstep(x,v) for x,v in R};R2={(x,v) for x,v in R if x in tl and m.gstep(x,v) in hd}
        if len(R2)==len(R):return R
        R=R2
if __name__=='__main__':
    R=candidates();n=collections.Counter(m.canon(x) for x,v in R);print(len(R),'rows; loops by number of rows',sorted(collections.Counter(n.values()).items()))
