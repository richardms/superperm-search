import sys,collections;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from pmn import PM
m=PM(10)
def comps(a,b):
    """changed rows of a -> b, split into independently balanced groups"""
    ch=[L for L in m.LOOPS if a[L]!=b[L] and (a[L][1] or b[L][1])];par={}
    def fd(x):
        par.setdefault(x,x)
        while par[x]!=x:x=par[x]
        return x
    for L in ch:
        for s in(a,b):
            x,v=s[L]
            if v:par[fd(('s',x))]=fd(L);par[fd(('s',m.gstep(x,v)))]=fd(L)
    C=collections.defaultdict(list)
    for L in ch:C[fd(L)].append(L)
    return list(C.values())
if __name__=='__main__':
    A=[m.read_sel(f'base{i}.sel') for i in range(4)]
    for g in sys.argv[1:]:
        b=m.read_sel(g)
        for i in range(4):
            C=comps(A[i],b);q=lambda s,c:sum(8-s[L][1] if s[L][1] else 0 for L in c)
            print(g,'base',i,'groups',len(C),sorted(collections.Counter((len(c),q(b,c)-q(A[i],c)) for c in C).items()))
