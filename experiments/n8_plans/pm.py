"""Own model of Pantone's n=8 completion (letters 6,7 fixed). Written from the description in
Halfar's words/n8/tools/README.md and model.py docstring. Length = 46085 + Q + J."""
import itertools
K=6; S=6; Z=7; BASE=46085
def canon(x):
    i=x.index(0); return x[i:]+x[:i]
def rot(x,j):
    j%=len(x); return x[j:]+x[:j]
def gstep(x,v):
    if v==K: return x[1:K-1]+(x[0],x[K-1])
    return x[v+1:]+x[:v-1]+(x[v],x[v-1])
STATES=list(itertools.permutations(range(K)))
SIDX={x:i for i,x in enumerate(STATES)}
LOOPS=sorted(set(canon(x) for x in STATES))
LIDX={L:i for i,L in enumerate(LOOPS)}
def spell(b,d,m):
    s=b+(d,)+b
    for t in range(m-1):
        s+=rot(b,t)[:1]+(d,)+rot(b,t+1)
    return "".join(map(str,s))
def option_slices(x,v):
    out=[]
    if v==0:
        for i in range(K): out.append(("r%d"%i,spell(rot(x,i)+(S,),Z,7)))
    else:
        for j in range(K): out.append(("i%d"%j,spell(x[:j]+(Z,)+x[j:],S,v+(1 if j<v else 0))))
        for i in range(v,K): out.append(("r%d"%i,spell(rot(x,i)+(S,),Z,7)))
    return out
def port(v):
    if v==K: return [(j-1)%(K-1) for j in range(K-1)]
    return [j+K-v-1 if j<v else (K-v-2 if j==v else j-v-1) for j in range(K-1)]
def read_sel(path):
    """Read a bundled JSON selection or legacy start/length rows."""
    import json
    with open(path) as f:
        text = f.read()
    if text.lstrip().startswith("{"):
        sel = {tuple(map(int, key)): (tuple(map(int, start)), length)
               for key, (start, length) in json.loads(text).items()}
        if set(sel) != set(LOOPS) or any(start not in SIDX or canon(start) != key
                                       or type(v) is not int or not 0 <= v <= K
                                       for key, (start, v) in sel.items()):
            raise ValueError("invalid plan selection")
        return sel
    sel={}
    for line in text.splitlines():
        line=line.split('#')[0].split()
        if not line: continue
        x=tuple(int(c) for c in line[0]); v=int(line[1])
        L=canon(x); sel[L]=(x,v) if v else (L,0)
    assert len(sel)==120
    return sel
def balanced(sel):
    ch=[x for x,v in sel.values() if v]; im=[gstep(x,v) for x,v in sel.values() if v]
    return sorted(ch)==sorted(im)
def Q(sel): return sum(K-v for x,v in sel.values() if v)
def slices(sel):
    keys,strs=[],[]
    for L in LOOPS:
        x,v=sel[L]
        for n,s in option_slices(x,v): keys.append((L,n)); strs.append(s)
    return keys,strs
def trails(strs):
    pre={}
    for i,s in enumerate(strs): pre.setdefault(s[:5],[]).append(i)
    succ=[]
    for i,s in enumerate(strs):
        js=[j for j in pre.get(s[-5:],()) if j!=i]
        assert len(js)==1,(i,js)
        succ.append(js[0])
    assert sorted(succ)==list(range(len(strs)))
    seen=[0]*len(strs); cyc=[]
    for i in range(len(strs)):
        if seen[i]: continue
        c=[];u=i
        while not seen[u]: seen[u]=1;c.append(u);u=succ[u]
        cyc.append(c)
    return cyc,succ
def ovl(a,b,cap=7):
    for k in range(min(cap,len(a)-1,len(b)-1),0,-1):
        if a[-k:]==b[:k]: return k
    return 0
def is_superperm(w,n=8):
    seen=set()
    for i in range(len(w)-n+1):
        t=w[i:i+n]
        if len(set(t))==n: seen.add(t)
    import math
    return len(seen)==math.factorial(n)
