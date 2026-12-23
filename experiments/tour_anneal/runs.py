"""Longer symmetric anneals, tours joined exactly at the end.  usage: runs.py SPECS STEPS SECONDS SEED OUT.jsonl"""
import json,random
from tour import *
specs=sys.argv[1].split(',');ST=int(float(sys.argv[2]));secs,seed,out=float(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
rnd=random.Random(seed);D={p:setup(7,group(7,p)) for p in specs};f=open(out,'a');t0=time.time();r=0
while time.time()-t0<secs:
    p=specs[r%len(specs)];d=D[p];k=d['k'];r+=1;l1=rnd.choice((2.,2.5,3.,4.));l0=rnd.choice((1.3,1.6,l1));T0=rnd.choice((1.,1.5,2.));T1=rnd.choice((.25,.4))
    t=time.time();b,s,cl,ac=anneal(d['succ'],d['volt'],d['mul'],d['order'],k,d['W'],l0,l1,T0*k**.5,T1*k**.5,ST,rnd.randrange(1<<30),np.zeros(len(d['reps']),np.int64),30)
    c=tours(s,d['succ'],d['volt'],d['mul'],d['order'],k,np.zeros(len(s),np.int64),1);x=int(k*(d['W'][s]-1).sum());a=time.time()-t;j=join(d,s)
    rec=dict(spec=p,k=k,steps=ST,l=[l0,l1],T=[T0,T1],tours=c,extra=x,len=len(j) if j else None,sec=round(a),string=j if j and len(j)<=5910 else None)
    f.write(json.dumps(rec)+'\n');f.flush();print({q:v for q,v in rec.items() if q!='string'},flush=True)
