"""Long search for n=8 plans that could give a string below 46,173.  usage: run_plans.py PROCESSES STOP_EPOCH OUTDIR
Each process draws a symmetry group (or none), a weight A for the estimated joining letters E, and a cooling length, anneals from an empty plan,
and joins up to six plans per run that are new to this process up to relabeling. The buffer holds the first
3,000 accepted changes of row starts with Q + E <= 96. Each run logs Q and E at its first minimum of Q + A*E.
Stops at STOP_EPOCH or when a file named STOP appears in OUTDIR. The run in progress is dropped then; the plans it
kept are in the log, and a plan whose join was cut off has its "kept" line without a "plan" line."""
import os
for k in ("NUMBA_NUM_THREADS","OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"): os.environ[k]="1"
import sys,time,json,random
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
def worker(i,stop,out):
    os.chdir(HERE)
    import numpy as np
    from sworm import load_classes,quotient,sanneal,STATES,SIDX,P6,LP,SL,HEAD,NP,BASE,is_superperm
    from worm import sel_of
    from price3 import price3
    REL=np.array([[SIDX[tuple(h[c] for c in x)] for x in STATES] for h in P6],np.int32)
    def canon_plan(at,val):
        on=at>=0;code=np.sort(REL[:,at[on]]*7+val[on],axis=1)
        return code[np.lexsort(code.T[::-1])[0]].tobytes()
    C=load_classes();W={1:4,2:6,3:6,4:3,5:2,6:1}
    ids=[g for g,H in enumerate(C) if len(H)<=6];Z={g:quotient(C[g]) for g in ids}
    rnd=random.Random(time.time_ns()+i);seen=set();n=0
    log=open(os.path.join(out,f"w{i}.jsonl"),"a")
    while time.time()<stop and not os.path.exists(os.path.join(out,"STOP")):
        g=rnd.choices(ids,[W[len(C[g])] for g in ids])[0];orb,lp,gg,nl=Z[g];h=len(C[g])
        A=rnd.choice((1.0,1.2,1.5,2.5));steps=int({1:6e6,2:2e6,3:1e6}.get(h,3e5));hot,cold=rnd.choice(((2.0,.3),(1.5,.4),(1.2,.3)))
        at=np.full(nl,-1,np.int32);val=np.zeros(nl,np.int32);pre=np.full(len(gg),-1,np.int32);t0=time.time();seed=rnd.randrange(1<<31)
        # E estimates the letters needed to join the trails; plans with Q + E <= 96 come back
        q,t,o=sanneal(at,val,pre,lp,gg,orb,LP,SL,HEAD,NP,A,hot,cold,steps,seed,960)
        n+=1;new=0
        for z in o[np.argsort(o[:,0]+o[:,1])] if len(o) else []:
            if new>=6: break
            k=canon_plan(z[2:122],z[122:])
            if k in seen: continue
            seen.add(k)
            new+=1
            log.write(json.dumps(dict(kind='kept',group=g,Q=int(z[0]),E=int(z[1]),at=z[2:122].tolist(),val=z[122:].tolist()))+"\n");log.flush()   # before joining, so that a crash cannot lose it
            s=sel_of(z[2:122],z[122:]);r,w=price3(s,2500,1,seed=seed%9999)
            if r['len']<=46178: r,w=min((price3(s,12000,3,seed=seed%9999),(r,w)),key=lambda a:a[0]['len'])
            ok=is_superperm(w)
            log.write(json.dumps(dict(kind='plan',group=g,Q=r['Q'],T=r['T'],len=r['len'],ok=bool(ok),at=z[2:122].tolist(),val=z[122:].tolist()))+"\n");log.flush()
            if ok and r['len']<=46172: open(os.path.join(out,f"WORD_{r['len']}_{i}_{n}.txt"),"w").write(w)
        log.write(json.dumps(dict(kind='run',group=g,A=A,hot=hot,cold=cold,steps=steps,Q=int(q),E=int(t),new=new,seconds=round(time.time()-t0,1)))+"\n");log.flush()

def wait_for_workers(workers, stop, out):
    """Bound the wait even if a worker is inside annealing or joining."""
    flag = os.path.join(out, "STOP")
    try:
        while any(p.is_alive() for p in workers):
            remaining = stop - time.time()
            if remaining <= 0 or os.path.exists(flag):
                break
            time.sleep(min(0.25, remaining))
    finally:
        for p in workers:
            if p.is_alive():
                p.terminate()
        for p in workers:
            p.join()


if __name__=='__main__':
    import multiprocessing as mp
    P,stop,out=int(sys.argv[1]),float(sys.argv[2]),os.path.abspath(sys.argv[3]);os.makedirs(out,exist_ok=True)
    os.chdir(HERE);import sworm;sworm.load_classes()
    # self-test: the record's plan must read as Q 64, E 27
    from worm import *
    from cut import load
    a,v,_=arrays(load('pack_sel.json'));assert (cost(a,v),joins_n(a,v,SL,HEAD,np.zeros(NP,np.int32),np.zeros(NP,np.int64),1))==(64,27)
    print('SELFTEST PASS',flush=True)
    ps=[mp.Process(target=worker,args=(i,stop,out)) for i in range(P)]
    for p in ps:
        p.start()
    wait_for_workers(ps, stop, out)
    print('plans finished',flush=True)
