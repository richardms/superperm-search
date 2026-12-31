import sys,collections,random
from lib11 import *
f,lim=sys.argv[1],int(sys.argv[2]);R=read(f);random.seed(2);n=22
D=collections.defaultdict(list)
for x in R:
    y=x;w=[]
    for _ in range(n):w.append(R[y]);y=gs(y,R[y])
    D[tuple(w)].append(x)
V=collections.Counter();ks=[k for k in D if len(set(k))>1 and len(D[k])>20];random.shuffle(ks)
for w in ks[:1500]:
    x=random.choice(D[w])
    for y in random.sample(D[w],min(200,len(D[w]))):
        g=[0]*K
        for a,b in zip(y,x):g[int(a)]=int(b)
        V[tuple(g)]+=1
G={}
for g,_ in V.most_common(500):
    t=str.maketrans('012345678',''.join(map(str,g)));G[g]=sum(R.get(x.translate(t))==v for x,v in R.items())
S=[g for g,s in G.items() if s>lim];mul=lambda a,b:tuple(a[i] for i in b);H=set(S)|{tuple(range(K))};closed=all(mul(a,b) in H for a in S[:60] for b in S)
print(f,'elements above',lim,len(S),'closed',closed)
if not closed:
    H={tuple(range(K))};fr=list(H);gen=sorted(S,key=lambda g:-G[g])[:12]
    while fr and len(H)<3000:
        h=fr.pop()
        for g in gen:
            k=mul(g,h)
            if k not in H:H.add(k);fr.append(k)
    print('generated',len(H))
H=[''.join(map(str,h)) for h in H];open('H_'+f[1:5],'w').write('\n'.join(sorted(H)));T=[str.maketrans('012345678',h) for h in H]
C=collections.Counter();mn={}
for x,v in R.items():C[min(x.translate(t) for t in T),v]+=1
print('orbit rows',len(C),'full or nearly',collections.Counter(min(c*10//len(H),10) for c in C.values()))
B={};lo={}
# each loop orbit takes its most frequent row orbit
by=collections.defaultdict(list)
for (x,v),c in C.items():by[min(can(x.translate(t)) for t in T)].append((c,x,v))
for o,l in by.items():
    c,x,v=max(l)
    for t in T:B[x.translate(t)]=v
print('loops',len({can(x) for x in B}),'rows',len(B),'orbits',len(by),'balanced',sorted(B)==sorted(gs(x,v) for x,v in B.items()),'Q',sum(K-v for v in B.values()))
W=walks(B);print('walks',len(W));k=collections.Counter()
for w,c in W:
    s=''.join(str(B[y]) for y in w);p=next(d for d in range(1,len(s)+1) if len(s)%d==0 and s[:d]*(len(s)//d)==s);u=min(s[i:p]+s[:i] for i in range(p));k[len(w),c,sum(K-B[y] for y in w),u]+=1
for q in k.items():print(q)
open('b'+f[1:5]+'.sel','w').write(''.join(f'{x} {v}\n' for x,v in B.items()))
