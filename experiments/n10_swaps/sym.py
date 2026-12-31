import sys,collections,itertools,random;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from pmn import PM
m=PM(10);K=8
# reversal: position map sg with loop(psi(y))=reverse loop(x), G(psi(y),v)=psi(x)
x=tuple(range(8));ok=[]
rl=lambda x:m.canon(x[::-1])
for sg in itertools.permutations(range(8)):
    ps=lambda p:tuple(p[i] for i in sg)
    good=True
    for v in (8,6,4,5,3,2,7,1):
        y=m.gstep(x,v)
        if m.canon(ps(y))!=rl(x) or m.gstep(ps(y),v)!=ps(x): good=False;break
    if good: ok.append(sg)
print('reversal maps',ok)
def score(R,g,rev):
    c=0
    for x,v in R.items():
        p=ps(m.gstep(x,v)) if rev else x
        if R.get(tuple(g[i] for i in p))==v:c+=1
    return c
if ok:
    sg=ok[0];ps=lambda p:tuple(p[i] for i in sg)
for f in sys.argv[1:]:
    s=m.read_sel(f);R={x:v for x,v in s.values() if v};Rr={ps(m.gstep(x,v)):v for x,v in R.items()}
    n=24;out={}
    def win(R):
        D={}
        for x in R:
            y=x;w=[]
            for _ in range(n):w.append(R[y]);y=m.gstep(y,R[y])
            D.setdefault(tuple(w),[]).append(x)
        return D
    A,B=win(R),win(Rr);votes=collections.Counter();random.seed(1)
    for w,xs in A.items():
        for x in random.sample(xs,min(3,len(xs))):
            for src,rev in((xs,0),(B.get(w,[]),1)):
                for y in src: # g maps y -> x
                    g=[0]*8
                    for a,b in zip(y,x):g[a]=b
                    votes[tuple(g),rev]+=1
    top=[(score(R,g,rev),g,rev) for (g,rev),k in votes.most_common(150)];top.sort(reverse=True)
    print(f,len(R));[print(t) for t in top[:60]]
