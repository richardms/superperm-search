import sys; sys.path.insert(0,'/home/user/work/superperm'); sys.path.insert(0,'.')
from corpus import corpus, lines
from superperm.tokens import *
from superperm.perms import parse
from collections import Counter, defaultdict
import numpy as np, random, math
c=corpus()
c['6/872 all 45116']=lines('/home/user/dl/halfar/words/n6/minimal-6-872.txt.xz')
def cycle_segments(s,n):
    a=parse(s,n).tolist(); segs=[]; seen=set()
    for i in range(len(a)-n+1):
        w=a[i:i+n]
        if len(set(w))<n: continue
        j=w.index(0); cid=tuple(w[j:]+w[:j])
        if not segs or segs[-1]!=cid: segs.append(cid)
    return segs
def nesting(segs):
    cnt=Counter(segs); multi={k for k,v in cnt.items() if v>1}
    # crossing check with stack over multi-visited cycles
    left=dict(cnt); st=[]; cross=0; mx=0
    for x in segs:
        if x not in multi: continue
        left[x]-=1
        if x in st:
            while st[-1]!=x:
                y=st.pop()
                if left[y]>0: cross+=1
            if left[x]==0: st.pop()
        else:
            if left[x]>0: st.append(x); mx=max(mx,len(st))
    return len(cnt), Counter(cnt.values()), cross, mx
print("EXACT 1-CYCLE VISITS")
for k,v in c.items():
    n=int(k[0]); vv=v if len(v)<200 else random.Random(0).sample(v,200)
    vis=Counter(); cr=[]; mx=[]
    for s in vv:
        nc,h,cross,m=nesting(cycle_segments(s,n)); vis.update(h); cr.append(cross); mx.append(m)
    m=len(vv)
    print(f"{k:28s} visits/1-cycle {dict((a,round(b/m,1)) for a,b in sorted(vis.items()))} crossings mean {np.mean(cr):.2f} max {max(cr)}  open depth mean {np.mean(mx):.1f} max {max(mx)}")

def ngram_bits(train,test,K,n):
    out={}
    tabs=[defaultdict(Counter) for _ in range(K+1)]
    for t in train:
        t=to_text(t)
        for k in range(K+1):
            for i in range(len(t)):
                if i>=k: tabs[k][t[i-k:i]][t[i]]+=1
    V=n
    for kk in (0,1,2,4,8,12,16,24,32,48):
        if kk>K: break
        tot=0
        for t in test:
            t=to_text(t)
            for i in range(len(t)):
                p=1.0/V
                for k in range(0,min(kk,i)+1):
                    cnt=tabs[k].get(t[i-k:i])
                    if not cnt: break
                    N=sum(cnt.values()); p=(cnt[t[i]]+1.0*p)/(N+1.0)
                tot-=math.log2(p)
        out[kk]=round(tot/len(test))
    return out
print("\nHELD-OUT BITS PER STRING by context length (tokens)")
rng=random.Random(1)
def split(v,ntr,nte):
    v=list(v); rng.shuffle(v); return v[:ntr],v[ntr:ntr+nte]
for k,ntr,nte in [('7/5906 Egan 83',60,23),('7/5906 derived 135',100,34),('7/5905 Halfar 85',60,25),('6/872 all 45116',3000,300),('5/154 tight',30,9)]:
    n=int(k[0]); tr,te=split(c[k],ntr,nte)
    enc=lambda v:[encode(s,n)[1] for s in v]
    print(k, "uniform bits", round((len(tr[0])-1)*math.log2(n-1)), ngram_bits(enc(tr),enc(te),48,n))
# cross-family: train on 5906, test on 5905 and vice versa
e=lambda v:[encode(s,7)[1] for s in v]
print("train Egan83+derived -> test Teodorescu", ngram_bits(e(c['7/5906 Egan 83']+c['7/5906 derived 135']), e(c['7/5905 Teodorescu+TheoH 9']),48,7))
print("train Halfar85 -> test Egan (20)", ngram_bits(e(c['7/5905 Halfar 85']), e(c['7/5906 Egan 83'][::4]),48,7))
