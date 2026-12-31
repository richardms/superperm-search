import sys,collections;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from pmn import PM
m=PM(10)
def comps(f):
    sel=m.read_sel(f);S=m.slices(sel)[1];p={}
    def fd(a):
        p.setdefault(a,a)
        while p[a]!=a:p[a]=p[p[a]];a=p[a]
        return a
    for w in S:p[fd(w[:7])]=fd(w[-7:])
    c={a:fd(a) for a in p};size=collections.Counter(c.values());ids={k:i for i,(k,_) in enumerate(sorted(size.items(),key=lambda t:t[1]))}
    return {a:ids[k] for a,k in c.items()},sorted(size.values())
if __name__=='__main__':
    for f in sys.argv[1:]:
        c,sz=comps(f);T=len(sz);E=collections.Counter();n1=collections.Counter()
        for w,a in c.items():
            for x in '0123456789':
                u=w[1:]+x
                if u in c:
                    if c[u]!=a:E[a,c[u]]+=1
                elif len(set(u))==7:n1[a]+=1
        print(f,T,sz);s=[i for i in range(T) if sz[i]<200]
        print('small->small',{k:v for k,v in E.items() if k[0] in s and k[1] in s})
        for a in s[:7]:print(a,'out',{b:E[a,b] for b in range(T) if E[a,b]},'in',{b:E[b,a] for b in range(T) if E[b,a]},'to words outside',n1[a])
        print('big',{k:v for k,v in E.items() if k[0] not in s and k[1] not in s})
