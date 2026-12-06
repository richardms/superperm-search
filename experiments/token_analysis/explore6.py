import sys; sys.path.insert(0,'/home/user/work/superperm'); sys.path.insert(0,'.')
from corpus import corpus
from superperm.tokens import *
import numpy as np, random
c=corpus()
K=40
def grams(s):
    out=set()
    for x in (s,s[::-1]):
        t=to_text(encode(x,7)[1]); out|={t[i:i+K] for i in range(len(t)-K+1)}
    return out
def fwd(s):
    t=to_text(encode(s,7)[1]); return [t[i:i+K] for i in range(len(t)-K+1)]
groups={'Egan83':c['7/5906 Egan 83'],'derived':c['7/5906 derived 135'],'Halfar85':c['7/5905 Halfar 85'],'Teo+ours':c['7/5905 Teodorescu+TheoH 9']+c['7/5905 ours'],'5908':c['7/5908-egan'],'5907':c['7/5907-jupiter']}
G={g:[grams(s) for s in v] for g,v in groups.items()}
F={g:[fwd(s) for s in v] for g,v in groups.items()}
print(f"share of a string's {K}-token windows that also occur in (a) one other string, (b) any other string of the group")
for g1,g2 in [('Egan83','Egan83'),('derived','derived'),('Egan83','derived'),('Halfar85','Halfar85'),('Teo+ours','Halfar85'),('Egan83','Halfar85'),('Halfar85','Egan83'),('Egan83','5908'),('Halfar85','5908'),('Egan83','5907')]:
    one=[];anyv=[]
    union_all=None
    for i,f in enumerate(F[g1]):
        others=[x for j,x in enumerate(G[g2]) if not (g1==g2 and j==i)]
        u=set().union(*others)
        anyv.append(np.mean([w in u for w in f]))
        o=random.Random(i).choice(others); one.append(np.mean([w in o for w in f]))
    print(f"{g1:9s} in {g2:9s}: one other {np.mean(one):.2f}   any other {np.mean(anyv):.2f} (min {min(anyv):.2f})")
