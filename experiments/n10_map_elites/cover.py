# exact tiling: min Q + c*walks (c7 for the 7-row walk). cover.py TAG SEC c c7 ...
import sys,highspy,numpy as np,collections,itertools
from scipy.sparse import csc_matrix
from scipy.optimize import milp,LinearConstraint,Bounds
def load(t):
    f=open('co/'+t);no,h=map(int,f.readline().split());C=[]
    for l in f:
        z=l.split();C.append((int(z[0]),int(z[1]),z[2],int(z[3]),z[4],list(map(int,z[5:]))))
    return no,h,C
def write(t,C,h,out):
    H=[tuple(map(int,l)) for l in open('g8/'+t).read().split()] if not t.startswith('s') else None
    def g(x,v):return x[1:7]+x[:1]+x[7:] if v==8 else x[v+1:]+x[:v-1]+(x[v],x[v-1])
    D={}
    for Q,W,x,ln,u,_ in C:
        y=tuple(map(int,x))
        for i in range(ln):
            v=int(u[i%len(u)])
            for q in H:D[tuple(q[a] for a in y)]=v
            y=g(y,v)
    assert len(D)==5040,len(D)
    open(out,'w').write(''.join(''.join(map(str,x))+f' {v}\n' for x,v in D.items()))
if __name__=='__main__':
    t=sys.argv[1];sec=float(sys.argv[2]);no,h,C=load(t);cols=[(j,o) for j,c in enumerate(C) for o in c[5]]
    if not C or len({o for _,o in cols})<no:print(t,'cannot be tiled');sys.exit()
    A=csc_matrix((np.ones(len(cols)),([o for _,o in cols],[j for j,_ in cols])),shape=(no,len(C)))
    for i in range(3,len(sys.argv),2):
        c,c7=float(sys.argv[i]),float(sys.argv[i+1]);w=np.array([q+(c7 if ln==7 else c)*W for q,W,_,ln,*_ in C])
        lp=milp(w,constraints=LinearConstraint(A,1,1),bounds=Bounds(0,1),options=dict(time_limit=sec))
        if lp.status:print(t,h,'c',c,c7,'no tiling (LP)' if lp.status==2 else lp.message);continue
        r=milp(w,constraints=LinearConstraint(A,1,1),bounds=Bounds(0,1),integrality=1,options=dict(time_limit=sec))
        if r.x is None:print(t,h,'c',c,c7,'LP %.0f'%lp.fun,'none:',r.message[:40],flush=True);continue
        S=[C[j] for j in np.where(r.x>.5)[0]];Q=sum(s[0] for s in S);k=collections.Counter()
        for s in S:k[s[3],s[0]//s[1]]+=s[1]
        o=f'co/p_{t}_{c:g}_{c7:g}.sel';write(t,S,h,o)
        print('%.0f'%r.fun,t,h,'c',c,c7,'LP %.0f'%lp.fun,'opt' if r.status==0 else 'gap %.3f'%r.mip_gap,'Q',Q,'walks',sum(k.values()),dict(k),flush=True)
