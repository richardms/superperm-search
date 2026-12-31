"""dedupe raw moves up to relabelling. reads raw move files, writes templates: n then n x (old state, old v, new state, new v), first old row = identity"""
import sys,collections
D=collections.Counter()
def canon(rows):
    best=None
    for x,v,y,u in rows:
        r=str.maketrans(x,'01234567')
        k=tuple(sorted((a.translate(r),b,c.translate(r),d) for a,b,c,d in rows))
        if best is None or k<best: best=k
    return best
def norm(x,v): # a loop without a row: start at the smallest letter
    return x
seen=set()
for f in sys.argv[2:]:
    for l in open(f):
        t=l.split()
        if not t or any(len(w)!=18 for w in t) or not l.endswith('\n'): continue
        rows=[]
        for w in t:
            x,v,y,u=w[:8],w[8],w[9:17],w[17]
            if v=='0': x=min(y[i:]+y[:i] for i in range(8)) if 0 else y
            if u=='0': y=x
            rows.append((x,v,y,u))
        key=frozenset(rows)
        if key in seen: continue
        seen.add(key); c=canon(rows)
        D[c]+=1; D[canon([(c_,d,a,b) for a,b,c_,d in rows])]+=0
with open(sys.argv[1],'w') as g:
    for c,k in D.items(): g.write(' '.join(''.join(r) for r in c)+'\n')
print('raw',len(seen),'templates',len(D),sorted(collections.Counter(len(c) for c in D).items()))
