import sys,collections,itertools
from diff import *
def pieces(s):
    # plain count: overlap words, via walks and places
    PI={v:[(j+7-v if j<v else (6-v if j==v else j-v-1)) if v<8 else (j-1 if j else 6) for j in range(7)] for v in range(1,9)}
    p={}
    def fd(a):
        p.setdefault(a,a)
        while p[a]!=a:p[a]=p[p[a]];a=p[a]
        return a
    pr=lambda x:min(x,x[:6]+(x[7],x[6]));T=0
    for x,v in s.values():
        if not v:T+=1;continue
        if v==7:T+=1
        y=pr(m.gstep(x,v));x=pr(x)
        for j in range(7):p[fd((x,j))]=fd((y,PI[v][j]))
    return T+len({fd(a) for a in list(p)})
if __name__=='__main__':
    A=m.read_sel('base2.sel');b=m.read_sel('e0483.sel');wh={}
    for i,w in enumerate(m.walks(A)):
        for x,v in w:wh[m.canon(x)]=(i,len(w))
    print('base',pieces(A),'record',pieces(b))
    for c in sorted(comps(A,b),key=len):
        s=dict(A)
        for L in c:s[L]=b[L]
        t=dict(b)
        for L in c:t[L]=A[L]
        q=lambda s:sum(8-s[L][1] if s[L][1] else 0 for L in c)
        k={wh[L] for L in c};print(len(c),'dQ',q(s)-q(A),'walks touched',len(k),collections.Counter(l for _,l in k),'T alone',pieces(s),'walks',len(m.walks(s)),'| taken out of the record: T',pieces(t),''.join(f' {A[L][1]}{">" if A[L][0]!=b[L][0] else "="}{b[L][1]}' for L in c)[:150])
