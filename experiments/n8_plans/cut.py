import sys,json,collections
from pm import *
def load(p):
    d=json.load(open(p)); return {tuple(map(int,L)):(tuple(map(int,x)),v) for L,(x,v) in d.items()}
def walks(sel):
    left={x:v for x,v in sel.values() if v}; out=[]
    while left:
        x=min(left); w=[]
        while x in left: v=left.pop(x); w.append((x,v)); x=gstep(x,v)
        out.append(w)
    return out
def fills(a,b,free,rows,cost,cap=200000):
    """all row sequences from state a to state b, exactly `rows` rows, total cost exactly `cost`, one row per free loop"""
    # reach[k][c] = states from which b is reached in k rows at cost c (ignoring loops)
    pre=collections.defaultdict(list)
    for x in STATES:
        for v in range(1,7): pre[gstep(x,v)].append((x,6-v))
    R={(0,0):{b}}
    for k in range(1,rows+1):
        for c in range(cost+1):
            s=set()
            for dc in range(6):
                for y in R.get((k-1,c-dc),()):
                    for x,p in pre[y]:
                        if p==dc: s.add(x)
            R[k,c]=s
    out=[];st=[]
    def go(x,k,c,used):
        if len(out)>=cap: return
        if k==0: out.append(tuple(st)); return
        L=canon(x)
        if L not in free or L in used: return
        for v in range(1,7):
            if 6-v<=c:
                y=gstep(x,v)
                if y in R.get((k-1,c-6+v),()):
                    st.append((x,v)); go(y,k-1,c-6+v,used|{L}); st.pop()
    if a in R.get((rows,cost),()): go(a,rows,cost,frozenset())
    return out
if __name__=='__main__':
    for p in ('pack_sel.json','echols_sel.json'):
        sel=load(p); W=walks(sel); less={L for L,(x,v) in sel.items() if v==0}
        print(p,'Q',Q(sel),[''.join(str(v) for _,v in w) for w in W],'rowless',len(less))
        for m in (4,6,8,10,12):
            for w in W[:1]:
                res=[]
                for i in range(0,len(w),3):
                    if m>=len(w): continue
                    seg=[w[(i+k)%len(w)] for k in range(m)]
                    free=less|{canon(x) for x,_ in seg}
                    c=sum(6-v for _,v in seg)
                    res.append(tuple(len(fills(seg[0][0],w[(i+m)%len(w)][0],free,m+d,c)) for d in (-1,0,1)))
                print(m,'rows cut; fills with same Q and rows -1/0/+1:',res)
