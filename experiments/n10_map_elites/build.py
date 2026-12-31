# plan -> word. build.py PLAN OUT [SECONDS] [SEED]
import sys,collections,random,time,math,hashlib;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from pmn import PM
m=PM(10);sel=m.read_sel(sys.argv[1]);assert m.balanced(sel);Q=m.Q(sel);S=m.slices(sel)[1];sec=float(sys.argv[3]) if len(sys.argv)>3 else 60;random.seed(int(sys.argv[4]) if len(sys.argv)>4 else 1)
p={}
def fd(a):
    p.setdefault(a,a)
    while p[a]!=a:p[a]=p[p[a]];a=p[a]
    return a
out=collections.defaultdict(list)
for w in S:p[fd(w[:7])]=fd(w[-7:]);out[w[:7]].append(w)
comp={a:fd(a) for a in p};size=collections.Counter(comp.values());ids={c:i for i,c in enumerate(size)};comp={a:ids[c] for a,c in comp.items()};T=len(ids)
tot=sum(len(w)-7 for w in S);print('Q',Q,'slices',len(S),'pieces',T,'words per piece',sorted(size.values()),'letters in slices',tot,'base+Q-7',4032007+Q-7)
# joining string: consecutive 7-letter windows, one letter at a time, meeting every piece; beam over (missing pieces)
A='0123456789';words=list(comp);best=None;t0=time.time();rar=[1/size[c] for c in ids]
while time.time()-t0<sec and (best is None or len(best)>T):
    B=[(0,random.random(),w,1<<comp[w],(w,)) for w in random.sample(words,3000)]
    for d in range(1,T+16):
        N={}
        for s,_,w,mk,h in B:
            for c in A:
                u=w[1:]+c
                if len(set(u))<7:continue
                q=comp.get(u);k=mk|(1<<q) if q is not None else mk
                if (u,k) not in N:N[u,k]=h+(u,)
        full=(1<<T)-1;L=[]
        for (u,k),h in N.items():
            if k==full:
                if best is None or len(h)<len(best):best=h
            L.append((bin(k).count('1')+.3*sum(1 for i in range(T) if k>>i&1 and size_l[i]<200) if False else bin(k).count('1'),random.random(),u,k,h))
        if best and len(best)<=d+1:break
        L.sort(reverse=True);B=L[:4000]
print('joining string windows',len(best) if best else None,'%.0fs'%(time.time()-t0),flush=True)
if not best:sys.exit(1)
def trail(w0):
    st=[(w0,None)];r=[]
    while st:
        a,s=st[-1]
        if out[a]:
            s2=out[a].pop();st.append((s2[-7:],s2))
        else:
            st.pop()
            if s:r.append(s)
    return r[::-1]
seen=set();o=[best[0]]
for i,w in enumerate(best):
    if i:o.append(w[-1])
    c=comp.get(w)
    if c is not None and c not in seen:
        seen.add(c);cur=w
        for s in trail(w):assert s[:7]==cur;o.append(s[7:]);cur=s[-7:]
        assert cur==w
W=''.join(o);assert not any(out.values());print('length',len(W),'J',len(W)-4032007-Q);open(sys.argv[2],'w').write(W+'\n');print('sha256',hashlib.sha256((W+'\n').encode()).hexdigest())
