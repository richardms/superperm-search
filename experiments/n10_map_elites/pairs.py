import glob,itertools,os,sys
mul=lambda a,b:tuple(a[i] for i in b)
def inv(h):
    r=[0]*8
    for i,x in enumerate(h):r[x]=i
    return tuple(r)
def ct(p):
    s=set();r=[]
    for i in range(8):
        if i in s:continue
        c=0;j=i
        while j not in s:s.add(j);j=p[j];c+=1
        r.append(c)
    return tuple(sorted(r))
A=list(itertools.permutations(range(8)));o=open('pairs.txt','w');n=0
for f in sorted(glob.glob('g8/g[0-9]*')):
    H=[tuple(map(int,l)) for l in open(f).read().split()];Hs=set(H)
    if len(H)<int(sys.argv[1]):continue
    if any(len(set(ct(h)))==1 and max(ct(h))>1 for h in H):continue
    gen=[];
    N=[g for g in A if all(mul(mul(g,h),inv(g)) in Hs for h in H)]
    seen=set();k=0;print(f,'-',file=o)
    for g in N:
        if mul(g,g) not in Hs or g in seen:continue
        k+=1
        for x in N:
            y=mul(mul(x,g),inv(x))
            for h in H:seen.add(mul(y,h))
        print(f,''.join(map(str,g)),file=o)
    n+=k;print(os.path.basename(f),len(H),'normaliser',len(N),'reversals',k,flush=True)
print(n)
