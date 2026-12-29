# independent count of the seven-support forests of a few mains, plain Python from the definitions
import sys,re
sys.path.insert(0,'docs/n7_restrictions')
import short_companions as s
def att(comps,p):
    keep=[];new=set(p)
    for c in comps:
        k=len(c&p)
        if k>1:return None
        if k:new|=c
        else:keep.append(c)
    return keep+[new]
def count(el,comps,k,at):
    if k==0:return 1
    n=0
    for a in range(at,len(el)-k+1):
        q=att(comps,el[a])
        if q is not None:n+=count(el,q,k-1,a+1)
    return n
for L in open(sys.argv[1]):
    k,w=L.split();cl=set(s.classes_of(s.walk(w)[0]));assert len(cl)==int(k.split(':')[1])
    S=s.supports();S=S.values() if isinstance(S,dict) else S
    el=[set(x) for x in S if len(cl&set(x))<=1]
    print(k,len(el),count(el,[cl],7,0),flush=True)
