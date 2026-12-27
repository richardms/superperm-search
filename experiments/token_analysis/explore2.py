from corpus import corpus
from superperm.tokens import *
from collections import Counter
import re
c=corpus()
def wordstr(s,n):
    t=encode(s,n)[1]; return runs(t,n)
def compact(ws,n):
    # collapse consecutive (str(n-2), n) words into a count
    out=[];k=0
    for h,r in ws:
        if h==str(n-2) and r==n: k+=1
        else:
            if k: out.append(str(k)); k=0
            out.append(f"[{h}|{r}]")
    if k: out.append(str(k))
    return " ".join(out)
for k,i in [('7/5906 Egan 83',0),('7/5905 Halfar 85',0),('7/5905 ours',0),('7/5908-egan',0),('6/872 folder',0),('5/153 all 8',0),('5/153 all 8',3)]:
    if k not in c: continue        # only with a clone of the public collection, see corpus.py
    n=int(k[0]); print("\n==",k,i); print(compact(wordstr(c[k][i],n),n)[:1800])
