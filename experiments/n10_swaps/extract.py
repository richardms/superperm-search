"""word -> plan. usage: extract.py WORD OUT   (also reports steps, coverage; tries both directions and every pair of fixed letters)"""
import sys,collections
def slices(w,n):
    """maximal runs of 1-cycles joined by weight-2 steps that keep the same extra letter d: (b,d,m)"""
    N=len(w); last={}; dist=0; run=0; pos=[]
    seen={}; lo=0; perm=bytearray(N)
    for i,c in enumerate(w):
        if c in seen and seen[c]>=lo: lo=seen[c]+1
        seen[c]=i
        if i-lo+1>=n and i>=n-1: pos.append(i-n+1)
    return pos
def main(word,out):
    w=''.join(open(word).read().split()); al=sorted(set(w)); n=len(al); w=w.translate(str.maketrans(''.join(al),'0123456789'[:n]))
    pos=slices(w,n); s={w[p:p+n] for p in pos}; import math
    print('letters',len(w),'permutations',len(s),'of',math.factorial(n),'windows',len(pos)); assert len(s)==math.factorial(n)
    print('steps',sorted(collections.Counter(b-a for a,b in zip(pos,pos[1:])).items())); best=None
    for rev in (0,1):
        u=w[::-1] if rev else w; pp=slices(u,n); sl=[]; i=0; cyc=[]
        # 1-cycles: maximal runs of step 1
        j=0
        while j<len(pp):
            k=j
            while k+1<len(pp) and pp[k+1]==pp[k]+1: k+=1
            cyc.append((pp[j],pp[k])); j=k+1
        cur=None
        for a,b in cyc:
            x=u[a:a+n]
            if cur and a-cur[2]==2 and x[-1]==cur[1]: cur[3]+=1; cur[2]=b
            else:
                if cur: sl.append((cur[0],cur[1],cur[3]))
                cur=[x[:-1],x[-1],b,1]
        sl.append((cur[0],cur[1],cur[3]))
        cnt=collections.Counter(d for b,d,m in sl)
        for S in al and '0123456789'[:n]:
            for Z in '0123456789'[:n]:
                if S==Z: continue
                vote=collections.defaultdict(collections.Counter)
                for b,d,m in sl:
                    if d!=S or Z not in b: continue
                    j=b.index(Z); x=b[:j]+b[j+1:]
                    for v in (m,m-1):
                        if v>=1 and v<=n-2 and m==v+(1 if j<v else 0):
                            i0=min(range(n-2),key=lambda t:x[t:]+x[:t]); vote[x[i0:]+x[:i0]][(x,v)]+=1
                sc=sum(1 for c in vote.values() if c.most_common(1)[0][1]>=n-4)
                if best is None or sc>best[0]: best=(sc,rev,S,Z,vote)
    sc,rev,S,Z,vote=best; print('reversed',rev,'fixed letters',S,Z,'loops with a clear row',sc)
    rest=[c for c in '0123456789'[:n] if c not in (S,Z)]; tr=str.maketrans(''.join(rest),''.join(map(str,range(n-2))))
    import itertools; rows=0; f=open(out,'w'); weak=0
    for q in itertools.permutations(rest[1:]):
        L=rest[0]+''.join(q); c=vote.get(L)
        if c:
            (x,v),k=c.most_common(1)[0]
            if k>=3: f.write(x.translate(tr)+f' {v}\n'); rows+=1; weak+=k<n-3; continue
        f.write(L.translate(tr)+' 0\n')
    f.close(); print('rows',rows,'weak',weak)
main(*sys.argv[1:3])
