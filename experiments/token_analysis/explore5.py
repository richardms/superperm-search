from corpus import corpus, lines, ALL6
from superperm.tokens import *
from collections import Counter
import numpy as np, random, math, lzma, zlib, bz2
c=corpus()
c['6/872 all 45116']=lines(ALL6)
rng=random.Random(7)
def H0(x):
    cn=Counter(x); N=len(x); return -sum(v/N*math.log2(v/N) for v in cn.values())
def Hk(x,k):
    # plug-in conditional entropy H(x_i | previous k)
    ctx=Counter(); full=Counter()
    for i in range(k,len(x)):
        ctx[x[i-k:i]]+=1; full[x[i-k:i+1]]+=1
    N=len(x)-k
    return -sum(v/N*math.log2(v/ctx[g[:-1]]) for g,v in full.items())
def comp(x):
    b=x.encode(); return len(lzma.compress(b,format=lzma.FORMAT_RAW,filters=[{"id":lzma.FILTER_LZMA2,"preset":9|lzma.PRESET_EXTREME}])), len(bz2.compress(b,9))
def rand_letters(L,n,norep):
    out=[rng.randrange(n)]
    while len(out)<L:
        v=rng.randrange(n)
        if norep and v==out[-1]: continue
        out.append(v)
    return "".join(str(v+1) for v in out)
def row(name,strs,n):
    res=[]
    for s in strs:
        t=to_text(encode(s,n)[1])
        res.append([H0(s),Hk(s,1),Hk(s,3),Hk(s,6),*comp(s),H0(t),Hk(t,1),Hk(t,4),Hk(t,8),*comp(t)])
    a=np.mean(res,axis=0)
    print(f"{name:30s} letters: H0 {a[0]:.3f} H|1 {a[1]:.3f} H|3 {a[2]:.3f} H|6 {a[3]:.3f} lzma {a[4]:.0f} bz2 {a[5]:.0f} | tokens: H0 {a[6]:.3f} H|1 {a[7]:.3f} H|4 {a[8]:.3f} H|8 {a[9]:.3f} lzma {a[10]:.0f} bz2 {a[11]:.0f}")
print("bits per symbol (plug-in, within one string) and compressed bytes; means over group")
for k,v in c.items():
    n=int(k[0]); vv=v if len(v)<=150 else random.Random(0).sample(v,150)
    row(k,vv,n)
for n,L in [(7,5905),(6,872),(5,153)]:
    row(f"random letters n={n} L={L}",[rand_letters(L,n,False) for _ in range(30)],n)
    row(f"random no-repeat n={n} L={L}",[rand_letters(L,n,True) for _ in range(30)],n)
    # random with same token frequencies as record: shuffle tokens of a record
    group={7:'7/5905 ours',6:'6/872 all 45116',5:'5/153 all 8'}[n]
    if group not in c: continue        # only with a clone of the public collection, see corpus.py
    base=c[group][0]
    t=list(encode(base,n)[1]); sh=[]
    for _ in range(30):
        u=t[:]; rng.shuffle(u); sh.append(decode(u,None,n))
    row(f"record tokens shuffled n={n}",sh,n)
print("\nMOD-n structure")
for k in ['7/5906 Egan 83','7/5905 Halfar 85','7/5905 ours','7/5908-egan','6/872 all 45116','5/153 all 8']:
    if k not in c: continue
    n=int(k[0]); v=c[k]; vv=v if len(v)<=150 else random.Random(0).sample(v,150)
    posmod=Counter(); gapmod=Counter(); gap=Counter(); auto=np.zeros(30); phase_end=Counter(); m=len(vv)
    for s in vv:
        t=encode(s,n)[1]; idx=np.flatnonzero(t<n-1)+1   # letter positions (0-based) of costly letters
        posmod.update((idx%n).tolist()); g=np.diff(idx); gapmod.update((g%n).tolist()); gap.update(g.tolist())
        a=np.frombuffer(s.encode(),dtype=np.uint8)
        for d in range(1,30): auto[d]+=(a[d:]==a[:-d]).mean()
    print(f"\n{k}")
    print("  costly-letter position mod n:",{a:round(b/m,1) for a,b in sorted(posmod.items())})
    print("  gap between costly letters mod n:",{a:round(b/m,1) for a,b in sorted(gapmod.items())})
    print("  gap sizes:",{a:round(b/m,1) for a,b in sorted(gap.items())})
    print("  P(letter[i]==letter[i+d]) d=1..22:"," ".join(f"{x/m:.2f}" for x in auto[1:23]))
