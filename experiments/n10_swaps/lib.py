"""library of independent joins on base2: groups of rows by which symmetric images of good plans differ from it. usage: lib.py OUT PLAN..."""
import sys
from cand import *
A=m.read_sel("base2.sel");H=group();D={}
for f in sys.argv[2:]:
    b=[(x,v) for x,v in m.read_sel(f).values()];n0=len(D)
    if any(v==0 for x,v in b):print(f,'has loops without a row, skipped');continue
    for rev in (0,1):
        for h in H:
            s={}
            for x,v in b:
                y=ps(m.gstep(x,v)) if rev else x
                y=tuple(h[i] for i in y);s[m.canon(y)]=(y,v)
            for c in comps(A,s):
                if len(c)<=60:D[frozenset((s[L]) for L in c)]=[(A[L],s[L]) for L in c]
    print(f,'new joins',len(D)-n0)
with open(sys.argv[1],'w') as o:
    for u in D.values():
        q=sum(a[1]-b[1] for a,b in u);o.write(f'{q} {len(u)} '+' '.join(''.join(map(str,a[0]))+str(a[1])+''.join(map(str,b[0]))+str(b[1]) for a,b in u)+'\n')
print(sorted(collections.Counter((sum(a[1]-b[1] for a,b in u),len(u)) for u in D.values()).items()))
