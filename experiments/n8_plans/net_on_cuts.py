"""Cut rows out of the n=8 record plans and rebuild them; the plans' rows are n=7 rows, so the n=6-trained network reads them as they are.
Uses experiments/route_net, data/route_net and data/route_training_set of this repository, or of the checkout named in ROUTE_REPO.
Needs torch and numba. All cuts take a few minutes on one core."""
import sys,json,time,collections,math,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=os.environ.get('ROUTE_REPO',str(HERE.parents[1]))
sys.path[:0]=[ROOT+'/experiments/route_net',ROOT,str(HERE)]
from engine import *
from net import *
from cut import load,walks,canon,gstep,STATES
torch.set_num_threads(2)
b=board(7);from superperm.perms import all_perms
Pm=np.asarray(all_perms(7));PI={tuple(int(c) for c in p):i for i,p in enumerate(Pm)}
pid=lambda x:PI[x+(6,)]
W=[];count=collections.Counter()
for r in R.read(ROOT+'/data/route_training_set/routes.jsonl.gz'):
    if r['n']==6 and r['split']=='train' and r['label']=='works':
        rows=R.parse(r['route'])
        for x,y in zip(rows,rows[1:]):
            if x[1]=='321': count[5-x[0],5-y[0]]+=1
class Cut(State):
    __slots__=('free','q','goal','cost')
    def options(self):
        out=[];L=canon(self.q)
        if L not in self.free: return out
        e=pid(self.q);rings=[];ex=[]
        for d in range(1,7):
            c=b.cyc[e]
            if c in self.used: break
            rings.append(c);x=b.back[e];ex.append(x)
            left=self.cost-(6-d)
            if left>=0:
                y=gstep(self.q,d)
                if (self.rows>1 and canon(y) in self.free and canon(y)!=L and left<=5*(self.rows-1)) or (self.rows==1 and y==self.goal and left==0): out.append((0,d,tuple(rings),tuple(ex)))
            e=b.w2[x]
        return out
    def step(self,o):
        s=Cut();s.b=b;s.x=o[3][-1];s.target,s.after=self.target,self.after;s.used=self.used|set(o[2]);s.part=self.part|{b.tc[self.x]}|{b.tc[x] for x in o[3]}
        s.rows=self.rows-1;s.need=self.need-(o[1]-5);s.recent=(self.recent+[o[2]])[-3:];s.done=self.done+[o[1]]
        s.free=self.free-{canon(self.q)};s.q=gstep(self.q,o[1]);s.goal=self.goal;s.cost=self.cost-(6-o[1]);return s
def rings_of(x,v):
    e=pid(x);r=[];ex=[]
    for _ in range(v): r.append(b.cyc[e]);z=b.back[e];ex.append(z);e=b.w2[z]
    return r,ex
def make(sel,w,i,m,whole):
    n=len(w);seg=[w[(i+k)%n] for k in range(m)];keep=[w[(i+m+k)%n] for k in range(n-m)]
    s=Cut();s.b=b;s.used=set();s.part=set();rest=keep if not whole else [r for r in sel.values() if r[1] and r not in seg]
    for x,v in rest:
        r,ex=rings_of(x,v);s.used|=set(r);s.part|={b.tc[z] for z in ex}
    s.x=rings_of(*keep[-1])[1][-1];s.target=pid(keep[0][0]);s.after=set(s.used);s.rows=m;s.need=sum(v-5 for _,v in seg)
    s.recent=[tuple(rings_of(*r)[0]) for r in keep[-3:]];s.done=[];s.q=seg[0][0];s.goal=keep[0][0];s.cost=sum(6-v for _,v in seg)
    s.free={canon(x) for x,_ in seg}|{L for L,(x,v) in sel.items() if v==0};return s,[v for _,v in seg]
def habit(items):
    o=[]
    for s,op in items:
        a=6-len(s.recent[-1]);p=np.array([count[a,6-z[1]]+.5 for z in op]);o.append(np.log(p/p.sum()))
    return o
uni=lambda items:[np.full(len(o),-math.log(len(o))) for _,o in items]
nets={}
for sd in (0,1):
    nt=RouteNet();nt.load_state_dict(torch.load(ROOT+f'/data/route_net/n6_s{sd}.pt'));nt.eval();nets[f'net{sd}']=scorer(nt)
for p in ('pack_sel.json','echols_sel.json'):
    sel=load(HERE/p)
    for m in (4,8,12,16):
        for width in (1,8,32):
            hit=collections.Counter();N=0
            for w in walks(sel)[:1]:
                for i in range(0,len(w),2 if len(w)<40 else 5):
                    s,ans=make(sel,w,i,m,True);N+=1
                    for name,f,nz in (('random',uni,np.random.default_rng(i)),('habit',habit,None),('net0',nets['net0'],None),('net1',nets['net1'],None)):
                        hit[name]+=any(z.done==ans for z in beam(s,f,width,nz))
            print(p,m,'rows cut, beam',width,'of',N,{k:hit[k] for k in ('random','habit','net0','net1')},flush=True)
