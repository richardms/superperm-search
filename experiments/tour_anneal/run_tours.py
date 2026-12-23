"""Long run of the symmetric tour annealer at n=7.  usage: run_tours.py PROCESSES STOP_EPOCH OUTDIR [STEP_FACTOR]
Each run draws a symmetry (cycle type of one relabeling), anneals from the plain rotation tours, and joins the tours that are left
exactly. Every run is logged to OUTDIR/t*.jsonl at once; strings of 5,910 letters or fewer are kept, and one below 5,906 also gets its
own file. Stops at STOP_EPOCH (a run in progress is dropped) or, between runs, when OUTDIR/STOP exists."""
import os
for k in ("NUMBA_NUM_THREADS","OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"): os.environ[k]="1"
import sys,time,json,random
SPECS={"6":8,"3.2.2":4,"3.2":3,"3":5,"3.3":5,"2":2,"2.2":3,"2.2.2":3,"4":3,"4.2":3,"5":4,"7":3,"5.2":2,"4.3":1}
STEPS={2:12e7,3:9e7,4:7e7,5:6e7,6:4e7,7:5e7,10:3e7,12:2e7}
def worker(i,out,factor):
    import numpy as np
    from tour import setup,group,anneal,tours,join
    rnd=random.Random(time.time_ns()+i);D={};n=0
    while not os.path.exists(os.path.join(out,"STOP")):
        p=rnd.choices(list(SPECS),list(SPECS.values()))[0]
        if p not in D: D[p]=setup(7,group(7,p))
        d=D[p];k=d['k'];l0,l1,T0,T1=rnd.choice((1.3,1.6)),rnd.choice((2.5,3.,4.)),rnd.choice((1.,1.5,2.)),rnd.choice((.3,.4,.5));st=int(STEPS[k]*factor*rnd.choice((.3,1,1)))
        t=time.time();b,s,cl,ac=anneal(d['succ'],d['volt'],d['mul'],d['order'],k,d['W'],l0,l1,T0*k**.5,T1*k**.5,st,rnd.randrange(1<<30),np.zeros(len(d['reps']),np.int64),30)
        c=tours(s,d['succ'],d['volt'],d['mul'],d['order'],k,np.zeros(len(s),np.int64),1);x=int(k*(d['W'][s]-1).sum());j=join(d,s);n+=1
        with open(os.path.join(out,f"t{i}.jsonl"),"a") as f:
            f.write(json.dumps(dict(spec=p,k=k,steps=st,l=[l0,l1],T=[T0,T1],tours=int(c),extra=x,len=len(j) if j else None,sec=round(time.time()-t),string=j if j and len(j)<=5910 else None))+"\n")
        if j and len(j)<=5905: open(os.path.join(out,f"STRING_{len(j)}_{i}_{n}.txt"),"w").write(j)
if __name__=='__main__':
    import multiprocessing as mp
    P,stop,out=int(sys.argv[1]),float(sys.argv[2]),os.path.abspath(sys.argv[3]);os.makedirs(out,exist_ok=True);fac=float(sys.argv[4]) if len(sys.argv)>4 else 1.
    from tour import *
    d=setup(5,[]);s=np.zeros(120,np.int64);L=[]
    for q in range(6):
        b,s,_,_=anneal(d['succ'],d['volt'],d['mul'],d['order'],1,d['W'],1.6,1.6,.8,.2,300000,q,np.zeros(120,np.int64),30);L.append(len(join(d,s)))
    assert min(L)==153;print('SELFTEST PASS',flush=True)
    ps=[mp.Process(target=worker,args=(i,out,fac)) for i in range(P)]
    [p.start() for p in ps]
    while time.time()<stop and any(p.is_alive() for p in ps): time.sleep(2)
    [p.terminate() for p in ps if p.is_alive()];[p.join() for p in ps];print('tours finished',flush=True)
