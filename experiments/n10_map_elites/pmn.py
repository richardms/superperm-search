"""Pantone-type completion model for any n (two fixed letters S = n-2, Z = n-1), after our n=8 model pm.py.
Loops = cyclic orders of 0..K-1 (K = n-2).  A selection gives each loop a row (state x, v in 1..K, cost K-v)
or no row.  Length of a word = BASE + Q + J,  BASE = (n! + (n-1)! + (n-2)! + (n-3)! + n-3) - (n-3)!."""
import itertools, math
class PM:
    def __init__(s, n):
        s.n=n; s.K=K=n-2; s.S=K; s.Z=K+1
        s.BASE=math.factorial(n)+math.factorial(n-1)+math.factorial(n-2)+n-3
        s.STATES=list(itertools.permutations(range(K)))
        s.LOOPS=sorted(set(s.canon(x) for x in s.STATES))
    @staticmethod
    def canon(x):
        i=x.index(0); return x[i:]+x[:i]
    @staticmethod
    def rot(x,j):
        j%=len(x); return x[j:]+x[:j]
    def gstep(s,x,v):
        K=s.K
        if v==K: return x[1:K-1]+(x[0],x[K-1])
        return x[v+1:]+x[:v-1]+(x[v],x[v-1])
    def spell(s,b,d,m):
        w=b+(d,)+b
        for t in range(m-1): w+=s.rot(b,t)[:1]+(d,)+s.rot(b,t+1)
        return "".join(map(str,w))
    def option_slices(s,x,v):
        K=s.K; out=[]
        if v==0:
            for i in range(K): out.append(("r%d"%i,s.spell(s.rot(x,i)+(s.S,),s.Z,s.n-1)))
        else:
            for j in range(K): out.append(("i%d"%j,s.spell(x[:j]+(s.Z,)+x[j:],s.S,v+(1 if j<v else 0))))
            for i in range(v,K): out.append(("r%d"%i,s.spell(s.rot(x,i)+(s.S,),s.Z,s.n-1)))
        return out
    def balanced(s,sel):
        ch=[x for x,v in sel.values() if v]; im=[s.gstep(x,v) for x,v in sel.values() if v]
        return sorted(ch)==sorted(im)
    def Q(s,sel): return sum(s.K-v for x,v in sel.values() if v)
    def slices(s,sel):
        keys,strs=[],[]
        for L in s.LOOPS:
            x,v=sel[L]
            for nm,w in s.option_slices(x,v): keys.append((L,nm)); strs.append(w)
        return keys,strs
    def trails(s,strs):
        k=s.K-1; pre={}
        for i,w in enumerate(strs): pre.setdefault(w[:k],[]).append(i)
        succ=[]
        for i,w in enumerate(strs):
            js=[j for j in pre.get(w[-k:],()) if j!=i]
            if len(js)!=1: return None,None
            succ.append(js[0])
        if sorted(succ)!=list(range(len(strs))): return None,None
        seen=[0]*len(strs); cyc=[]
        for i in range(len(strs)):
            if seen[i]: continue
            c=[];u=i
            while not seen[u]: seen[u]=1;c.append(u);u=succ[u]
            cyc.append(c)
        return cyc,succ
    def walks(s,sel):
        nxt={x:s.gstep(x,v) for x,v in sel.values() if v}; vof={x:v for x,v in sel.values() if v}
        seen=set(); out=[]
        for x0 in sorted(nxt):
            if x0 in seen: continue
            w=[];u=x0
            while u not in seen: seen.add(u); w.append((u,vof[u])); u=nxt[u]
            out.append(w)
        return out
    def is_superperm(s,w):
        n=s.n; seen=set()
        for i in range(len(w)-n+1):
            t=w[i:i+n]
            if len(set(t))==n: seen.add(t)
        return len(seen)==math.factorial(n)
    def rowless(s): return {L:(L,0) for L in s.LOOPS}
    def read_sel(s,path):
        sel={}
        for line in open(path):
            line=line.split('#')[0].split()
            if not line: continue
            x=tuple(int(c) for c in line[0]); v=int(line[1])
            L=s.canon(x); sel[L]=(x,v) if v else (L,0)
        assert len(sel)==len(s.LOOPS)
        return sel
def ovl(a,b,cap):
    for k in range(min(cap,len(a)-1,len(b)-1),0,-1):
        if a[-k:]==b[:k]: return k
    return 0
