import sys,collections,itertools;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from pmn import PM
m=PM(10);s=m.read_sel('e0483.sel');R={x:v for x,v in s.values() if v}
gens=[(1,0,6,3,4,5,2,7),(6,0,2,5,3,4,1,7),(6,1,2,4,3,5,0,7)]
mul=lambda a,b:tuple(a[i] for i in b);H={tuple(range(8))};fr=list(H)
while fr:
    h=fr.pop()
    for g in gens:
        k=mul(g,h)
        if k not in H:H.add(k);fr.append(k)
print('order',len(H));open('g8/gbase','w').write('\n'.join(''.join(map(str,h)) for h in sorted(H)))
sg=(5,4,3,2,1,0,6,7);ps=lambda p:tuple(p[i] for i in sg)
C=collections.Counter();mn=lambda x:min(tuple(h[i] for i in x) for h in H)
for x,v in R.items():C[mn(x),v]+=1
B0=[k for k,c in C.items() if c>12];half=[k for k,c in C.items() if c==12]
by=collections.defaultdict(list)
for k in half:by[min(m.canon(tuple(h[i] for i in k[0])) for h in H)].append(k)
print({k:v for k,v in by.items()})
z=0
for ch in itertools.product(*by.values()):
    B={tuple(h[i] for i in o):v for o,v in B0+list(ch) for h in H}
    ok=sorted(B)==sorted(m.gstep(x,v) for x,v in B.items()) and len({m.canon(x) for x in B})==len(B)==5040
    print(len(B),ok,[c[1] for c in ch])
    if ok:
        f=open('base%d.sel'%z,'w');[f.write(''.join(map(str,x))+f' {v}\n') for x,v in B.items()];f.close()
        t=m.read_sel('base%d.sel'%z);print('Q',m.Q(t),collections.Counter(len(w) for w in m.walks(t)));W={len(w):w for w in m.walks(t)}
        for n,w in W.items():print(n,''.join(str(v) for x,v in w)[:260])
        z+=1
