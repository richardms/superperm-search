"""round trips -> joins with all their symmetric images. usage: cyc2lib.py BASE OUT CYCFILE..."""
import sys
from cand import *
A=m.read_sel(sys.argv[1]);H=group();T=str.maketrans;D={};a8=lambda s:tuple(map(int,s))
AA={''.join(map(str,L)):(''.join(map(str,x)),v) for L,(x,v) in A.items()};can=lambda s:s[s.index('0'):]+s[:s.index('0')]
for f in sys.argv[3:]:
    for l in open(f):
        t=l.split();c,n=int(t[0]),int(t[1]);r=[]
        for i in range(n):h,v,p,u=t[2+4*i:6+4*i];r+=[(h,int(v)),(p,int(u))]
        for g in H:
            tr=T('01234567',''.join(map(str,g)));k=frozenset((x.translate(tr),v) for x,v in r)
            if k in D or len({can(x) for x,v in k})!=2*n:continue
            D[k]=(c,2*n)
o=open(sys.argv[2],'w')
for k,(c,n) in D.items():
    q=sum(AA[can(x)][1]-v for x,v in k);assert q==c
    o.write(f'{q} {n} '+' '.join(AA[can(x)][0]+str(AA[can(x)][1])+x+str(v) for x,v in k)+'\n')
print(len(D),sorted(collections.Counter((n//2,c) for c,n in D.values()).items())[:60])
