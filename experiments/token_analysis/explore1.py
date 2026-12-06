import sys; sys.path.insert(0,'/home/user/work/superperm'); sys.path.insert(0,'.')
from corpus import corpus, lines
from superperm.tokens import *
from collections import Counter
c=corpus()
c['6/872 all 45116']=lines('/home/user/dl/halfar/words/n6/minimal-6-872.txt.xz')
for k,v in c.items():
    n=int(k[0]); tc=Counter(); wc=Counter(); L=len(v[0])
    for s in v:
        lab,t=encode(s,n); tc.update(t.tolist()); wc.update(runs(t,n))
    m=len(v)
    print(f"\n== {k} x{m} L={L}")
    print("  tokens/string:", {a:round(b/m,2) for a,b in sorted(tc.items())})
    print("  words/string:", {f"{h}|{r}":round(b/m,2) for (h,r),b in wc.most_common(14)})
