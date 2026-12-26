import json,random,itertools
from gapfill import *
c6=ctx(6);out=np.zeros((20000,20),np.int32);rng=random.Random(3)
ks=[json.loads(l) for l in open("k6_0_9.jsonl")];live=[R.from_marks(k[0]) for k in ks if k[1]=="live"]
allk={R.from_marks(k[0]) for k in ks};allk|={R.mirror(k) for k in allk}
def gap(n,c,r,i,j):
    p=R.parse(r);k=R.lay(r,n);L=j-i;seen=np.zeros(R.tables(n).n_cycles,bool)
    for q,row in enumerate(k.rows):
        if not i<=q<j: seen[row]=True
    x0=int(R.tables(n).w1_inv[k.entries[i-1]]) if False else None
    # permutation left by row i-1
    import superperm.kernel as K
    t=R.tables(n);e=k.entries[i-1]
    for _ in range(p[i-1][0]-1): e=int(t.w2[t.w1_inv[e]])
    x0=int(t.w1_inv[e]);end=j==len(p)
    want=sum(d for d,_ in p[i:j])-(n-2)*sum(len(a)-3 for _,a in p[i-1:j] if a)
    m=fills(*c,PEN,x0,-1 if end else k.entries[j],L,want,seen,n-1,out)
    assert m<len(out)
    res=set()
    for o in out[:m]:
        mid=[[int(o[2*q+1]),JC[o[2*q+2]] if q<L-1 else (JC[o[2*L]] if not end else "")] for q in range(L)]
        res.add(R.unparse(p[:i-1]+[(p[i-1][0],JC[o[0]])]+[tuple(x) for x in mid]+p[j:]))
    return res
if __name__=="__main__":
    import re
    for _ in range(300):
        r=rng.choice(live);p=R.parse(r)
        if len(p)<3: continue
        L=rng.randint(1,min(3,len(p)-1));i=rng.randint(1,len(p)-L);a=gap(6,c6,r,i,i+L);assert r in a
        # independent: scan the complete table for the same rows before, same rows after at the same place
        ent=R.lay(r,6).entries;b=set()
        pre=R.unparse(p[:i-1])+str(p[i-1][0]);suf=R.unparse(p[i+L:]);
        for q in allk:
            if q.startswith(pre) and q.endswith(suf):
                z=R.parse(q)
                if len(z)==len(p) and [x[0] for x in z[:i]]==[x[0] for x in p[:i]] and z[:i-1]==p[:i-1] and z[i+L:]==p[i+L:] and (i+L==len(p) or R.lay(q,6).entries[i+L]==ent[i+L]): b.add(q)
        assert a==b,(r,i,L,a^b)
    print("gap filler agrees with the complete n=6 list on 300 gaps")
