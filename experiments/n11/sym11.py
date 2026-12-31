import sys,collections,random
from lib11 import *
sg=revmap();print('reversal map',sg);ps=lambda p:''.join(p[i] for i in sg);random.seed(1)
for f in sys.argv[1:]:
    R=read(f);W=walks(R);bad=[w for w,c in W if not c];print(f,'rows',len(R),'Q',sum(K-v for v in R.values()),'walks',len(W),'open',len(bad),sorted((len(w) for w,c in W),reverse=True)[:20])
    Rr={ps(gs(x,v)):v for x,v in R.items()};n=22
    def win(R):
        D=collections.defaultdict(list)
        for x in R:
            y=x;w=[]
            for _ in range(n):
                if y not in R:break
                w.append(R[y]);y=gs(y,R[y])
            else:D[tuple(w)].append(x)
        return D
    A,B=win(R),win(Rr);V=collections.Counter();ks=[k for k in A if len(set(k))>1];random.shuffle(ks)
    for w in ks[:1500]:
        for x in random.sample(A[w],min(2,len(A[w]))):
            for src,rev in((A[w],0),(B.get(w,[]),1)):
                for y in random.sample(src,min(200,len(src))):
                    g=[0]*K
                    for a,b in zip(y,x):g[int(a)]=int(b)
                    V[tuple(g),rev]+=1
    out=[]
    for (g,rev),_ in V.most_common(400):
        t=str.maketrans('012345678',''.join(map(str,g)))
        out.append((sum(R.get((ps(gs(x,v)) if rev else x).translate(t))==v for x,v in R.items()),''.join(map(str,g)),rev))
    out.sort(reverse=True);print(' top',out[:12]);print(' counts above half the rows',sum(o[0]>20000 for o in out),'above a third',sum(o[0]>13400 for o in out),[o[0] for o in out[::12]][:30])
