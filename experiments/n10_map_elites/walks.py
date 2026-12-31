import sys,collections;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from pmn import PM
m=PM(10)
for f in sys.argv[1:]:
    s=m.read_sel(f);R={x:v for x,v in s.values() if v};seen=set();c=collections.Counter()
    for x in R:
        if x in seen: continue
        w=[];y=x
        while y not in seen: seen.add(y);w.append(R[y]);y=m.gstep(y,R[y])
        t=''.join(map(str,w));t=min(t[i:]+t[:i] for i in range(len(t)));c[len(w),m.K*len(w)-sum(w),t[:70]]+=1
    print(f,*c.items(),sep='\n  ')
