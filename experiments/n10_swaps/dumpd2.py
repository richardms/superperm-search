import sys;sys.argv=[sys.argv[0],sys.argv[1],'14','1','0','1','/dev/null',sys.argv[2]]
from cyc_same import *
H=group();ids={h:i for i,h in enumerate(R)};f=open(sys.argv[7],'w')
rep=set();seen=set()
for h in R:
    if h in seen:continue
    rep.add(h);seen|={tuple(g[i] for i in h) for g in H}
print(len(R),len(arc),len(rep),file=f)
for h in R:print(''.join(map(str,h)),w[h],int(h in rep),len(W[w[h]]),file=f)
for (a,b),(c,v2,p,u) in arc.items():print(ids[a],ids[b],c,v2,''.join(map(str,p)),u,file=f)
