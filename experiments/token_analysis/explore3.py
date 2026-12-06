import sys; sys.path.insert(0,'/home/user/work/superperm'); sys.path.insert(0,'.')
from corpus import corpus, lines
from superperm.tokens import *
from collections import Counter
import lzma, numpy as np
c=corpus()
c['6/872 all 45116']=lines('/home/user/dl/halfar/words/n6/minimal-6-872.txt.xz')
def brackets(ws,n):
    """partial words (run<n, head single top-1) as brackets: push r, pop when top + r == n. returns (unmatched, maxdepth, pairs)"""
    st=[];mx=0;pairs=0;odd=0
    for h,r in ws[1:]:
        if r>=n: 
            if r>n: odd+=1
            continue
        if st and st[-1]+r==n: st.pop(); pairs+=1
        else: st.append(r); mx=max(mx,len(st))
    return len(st),mx,pairs,odd
for k,v in c.items():
    n=int(k[0]); res=[]; heads=Counter(); selfrev=0; sizes=[]; nw=[]; fullruns=Counter(); n3=Counter()
    for s in v[:3000] if len(v)<40000 else v[::15]:
        lab,t=encode(s,n); ws=runs(t,n); res.append(brackets(ws,n)); nw.append(len(ws))
        heads.update(h for h,r in ws)
        tr=encode(s[::-1],n)[1]
        selfrev+= np.array_equal(t,tr)
        sizes.append(len(lzma.compress(to_text(t).encode(),preset=9))-60)
        k_=0
        for h,r in ws[1:]:
            if h==str(n-2) and r==n: k_+=1
            else:
                fullruns[k_]+=1; k_=0
        n3[int((t<n-2).sum())]+=1
    m=len(res); a=np.array(res)
    print(f"\n== {k} (x{m})  words/string {np.mean(nw):.1f}")
    print("  bracket parse: unmatched mean %.2f max %d | max depth mean %.1f max %d | pairs %.1f | long-run words %.2f"%(a[:,0].mean(),a[:,0].max(),a[:,1].mean(),a[:,1].max(),a[:,2].mean(),a[:,3].mean()))
    print("  heads:",{h:round(x/m,2) for h,x in heads.most_common(8)})
    print("  equal to own reversal (tokens):",selfrev,"of",m,"| lzma bytes of token text: mean %.0f min %d max %d"%(np.mean(sizes),min(sizes),max(sizes)))
    print("  full-cycle run lengths between other words:",{a_:round(b/m,1) for a_,b in sorted(fullruns.items())})
    print("  tokens below top-1 per string, histogram:",dict(sorted(n3.items())))
