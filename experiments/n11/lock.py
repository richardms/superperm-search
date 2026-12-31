# choose concrete, disjoint joins for a cheapest connection. lock.py JOINS(all images) CONN_OUTPUT OUT [TRIES]
import sys,random,collections
can=lambda x:x[x.index('0'):]+x[:x.index('0')]
want=[]
for l in open(sys.argv[2]):
    if l.startswith('jj') or ':' in l:continue
    z=list(map(int,l.split()));want.append((z[0],frozenset(z[1:])))
D=collections.defaultdict(list)
for l in open(sys.argv[1]):
    if '|' not in l:continue
    a,b=l.rstrip('\n').split(' |');z=a.split();D[int(z[0]),frozenset(map(int,b.split()))].append((frozenset(can(t[:9]) for t in z[2:]),l))
print('joins wanted',len(want),'images each',[len(D[w]) for w in want]);best=0
for tr in range(4000):
    random.seed(tr);u=set();o=[]
    for w in sorted(want,key=lambda w:(len(D[w]),random.random())):
        c=[q for q in D[w] if not q[0]&u]
        if not c:break
        q=random.choice(c);u|=q[0];o.append(q[1])
    if len(o)>best:best=len(o)
    if len(o)==len(want):open(sys.argv[3],'w').write(''.join(o));print('placed all',len(o),'loops used',len(u),'try',tr);break
else:print('could not place all, most',best)
