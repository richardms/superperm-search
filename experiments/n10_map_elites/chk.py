"""independent check of a plan: balance, Q, pieces of the overlap graph built from the slices themselves"""
import sys,collections; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from pmn import PM
m=PM(int(sys.argv[1]))
for f in sys.argv[2:]:
    s=m.read_sel(f); assert m.balanced(s); k=m.K-1
    st=m.slices(s)[1]; p={}
    def fd(a):
        p.setdefault(a,a)
        while p[a]!=a: p[a]=p[p[a]]; a=p[a]
        return a
    d=collections.Counter()
    for w in st: p[fd(w[:k])]=fd(w[-k:]); d[w[:k]]+=1; d[w[-k:]]-=1
    assert not any(d.values())
    print('checked: Q',m.Q(s),'pieces',len({fd(a) for a in list(p)}),'rowless',sum(v==0 for x,v in s.values()),'rows',sorted(collections.Counter(v for x,v in s.values()).items()))
