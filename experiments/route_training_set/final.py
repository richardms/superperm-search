"""Assemble the training set. usage: final.py OUTDIR"""
from where import REPO, SHARED
import sys,json,gzip,pickle,random,collections,hashlib,math,time
sys.path.insert(0,REPO)
from multiprocessing import Pool
import split as S
from split import R,rows,sol,CORE,H,can,mid,ends,g as ENDG
from gapfill import np,fills,ctx,JC,PEN
from tgap import gap
from superperm.forest import settle
OUT=sys.argv[1];rng=random.Random(2026);T0=time.time()
HELD_GROUPS=2
def say(*a): print(round(time.time()-T0),*a,flush=True)
def dump(name,it):
    n=0
    with gzip.open(f"{OUT}/{name}.jsonl.gz","wt",compresslevel=9) as f:
        for x in it: f.write(json.dumps(x,separators=(",",":"))+"\n");n+=1
    say(name,n)
def callfin(x): return FIN(x)
# ---------- families and splits
def windows(r,w):
    p=R.parse(r)
    for i in range(len(p)-w+1): yield can(R.unparse(p[i:i+w-1]+[(p[i+w-1][0],"")]))
def middle(r):
    ch=[[]]
    for d,j in R.parse(r):
        ch[-1].append((d,j))
        if len(j)>3: ch[-1][-1]=(d,"");ch.append([])
    m=ch[1:-1]
    return can("/".join(R.unparse(c) for c in m).replace("/","[4321]")) if m else "single:"+mid(r,min(6,len(R.parse(r))))
def cp(a,b): return can(R.unparse([(a[0],a[1]),(b[0],'')]))
TESTP={can(x) for x in ('5[4321]5','5[4312]5','23')};VALP={can(x) for x in ('33','24')}
vs=sorted(ENDG.values(),key=lambda v:(len(v),sorted(v)))
usage=lambda v:sum(S.E_[a] for a in v)
held={a for v in random.Random(4).sample(vs,HELD_GROUPS) for a in v};say("held-out end pieces",sorted(held))
RC=R.mirror(CORE)
for (n,r),v in rows.items():
    k=len(R.parse(r))
    if n==6:
        if k<6: v["family"],v["split"]="n6:short","train"
        else:
            q=[cp(p[i],p[i+1]) for p in [R.parse(r)] for i in range(k-1)];c={q[(k-2)//2],q[(k-1)//2]};has=set(q)
            v["family"]="n6:middle "+min(c)
            v["split"]="test" if c&TESTP else "buffer" if has&TESTP else "val" if c&VALP else "buffer" if has&VALP else "train"
            if c&(TESTP|VALP): v["family"]="n6:middle "+min(c&TESTP or c&VALP)
    elif CORE in r or RC in r:
        v["family"]="n7:record";q=r if CORE in r else R.mirror(r);v["split"]="val_ends" if set(ends(q))&held else "train"
    elif v["src"]&{"corpus_5906"}: v["family"],v["split"]="n7:egan_5906","test"
    elif v["src"]&{"corpus_5907"}: v["family"],v["split"]="n7:5907","test"
    elif v["src"]&{"corpus_5908","corpus_5912"}: v["family"],v["split"]="n7:"+[s for s in v["src"] if s.startswith("corpus")][0][7:],"train"
    else: v["family"]="n7:"+middle(r);h=H(v["family"]);v["split"]="test" if h<8 else "val" if h<14 else "train"
say(collections.Counter((k[0],v["split"],v["status"]) for k,v in rows.items()))
# leak rule: a training route may not share with a val/test route a stretch covering 2/3 of the shorter one, or have the same 1-cycles
import leak
def purge(n,held_splits,from_splits,skip=()):
    A=[r for (m,r),v in rows.items() if m==n and v["split"] in held_splits];B=[r for (m,r),v in rows.items() if m==n and v["split"] in from_splits]
    bad={B[i] for i in leak.related(A,B)};sh={leak.shape(R.lay(r,n).cycles,n) for r in A};b2={r for r in B if leak.shape(R.lay(r,n).cycles,n) in sh}
    for r in bad|b2: rows[n,r]["split"]="buffer"
    say("n",n,held_splits,"moved to buffer: shared stretch",len(bad),"same 1-cycles",len(b2),"together",len(bad|b2))
def keep_near_record_in_train():
    live=[r for (m,r),v in rows.items() if v["family"]=="n7:record" and v["status"]=="works"];B=[r for (m,r),v in rows.items() if m==7 and v["split"] in ("test","val") and v["status"]!="works"]
    bad=leak.related(live,B,1/3,"other")
    for i in bad: rows[7,B[i]]["split"]="train";rows[7,B[i]]["family"]="n7:near_record"
    say("dead n=7 routes sharing a third of their rows with a working record route, kept in train",len(bad),"of",len(B))
def own_split(n,r):
    """split of any route text, also of one that is not in the table"""
    v=rows.get((n,r)) or rows.get((n,R.mirror(r)))
    if v: return v["split"]
    if n==6:
        p=R.parse(r);q={cp(p[i],p[i+1]) for i in range(len(p)-1)};return "buffer" if q&(TESTP|VALP) else "train"
    q=r if CORE in r else R.mirror(r)
    return "val_ends" if CORE in q and set(ends(q))&held else "train"
def shapes_ends():
    sh={leak.shape(R.lay(r,7).cycles,7) for (m,r),v in rows.items() if m==7 and v["split"]=="val_ends"};c=0
    for (m,r),v in rows.items():
        if m==7 and v["split"]=="train" and leak.shape(R.lay(r,7).cycles,7) in sh: v["split"]="buffer";c+=1
    say("same 1-cycles as a val_ends route",c)
if __name__=="__main__":
    keep_near_record_in_train()
    for n in (6,7): purge(n,{"test"},{"train","val"}); purge(n,{"val"},{"train"})
    shapes_ends()
    say(collections.Counter((k[0],v["split"],v["status"]) for k,v in rows.items()))
    say("n=7 working routes",collections.Counter((v["family"],v["split"]) for k,v in rows.items() if k[0]==7 and v["status"]=="works"))
    # ---------- ids and routes
    ids={};order=sorted(rows,key=lambda k:(k[0],-rows[k]["score"],len(k[1]),k[1]))
    for i,k in enumerate(order): ids[k]=f"k{k[0]}-{i:06d}"
    wit=collections.OrderedDict()
    for k in order:
        if rows[k]["status"]=="works" and rows[k]["loops"] is not None: wit[ids[k],tuple(rows[k]["loops"])]="solver"
    for n,r,l,s in sol: wit.setdefault((ids[n,r],l),s)
    nw=collections.Counter(a for a,_ in wit);byid={v:k for k,v in ids.items()}
    def recs():
        for k in order:
            v=rows[k];n,r=k
            if v["status"]=="open": continue
            L=R.lay(r,n);tot=R.tables(n).n_cycles
            yield dict(id=ids[k],n=n,kind="kernel",route=r,entry="1234567"[:n],companion=None,rows=len(L.rows),cycles=len(L.cycles),score=L.score,
                goal=R.length_if_finished(L.score,n),supports=0,loops=(tot-len(L.cycles))//(n-2),label=v["status"],
                proof="string" if v["status"]=="works" else "full search",least_cycles=0 if v["status"]=="works" else 1,
                solutions=nw[ids[k]],family=v["family"],split=v["split"],source=sorted(v["src"]))
        i=0;sp,fam=json.load(open("mains_split.json"))
        for q in range(4):
            for l in open(f"mains_b{q}.jsonl"):
                x=json.loads(l);comp=R.lay(x["companion"],7,R.COMPANION_START);m=R.lay(x["route"],7,R.entry_of_mark(x["mark"]))
                assert m and comp.closes and len(m.cycles)+len(comp.cycles)+210+6*x["B"]==728+x["B"] and x["bound"]>=1
                yield dict(id=f"m7-{i:06d}",n=7,kind="main",route=x["route"],entry=R.entry_of_mark(x["mark"]),companion=x["companion"],rows=len(m.rows),cycles=len(m.cycles),score=m.score,
                    goal=5904,supports=7,loops=x["B"],label="dead",proof="cycle bound",least_cycles=x["bound"],solutions=0,family=fam[x["route"]],split=sp[x["route"]],
                    source=["main_path_search"]+(["nearest_by_an_earlier_measure"] if x["near"] else []));i+=1
    if len(sys.argv)>2: sys.exit()
    pickle.dump(rows,open("rows_split.pkl","wb"));dump("routes",recs())
    W=[(a,l,s) for (a,l),s in wit.items()]
    dump("solutions",(dict(id=f"s{i:06d}",route=a,loops=list(l),length=R.length_if_finished(rows[byid[a]]["score"],byid[a][0]),source=s,split=rows[byid[a]]["split"]) for i,(a,l,s) in enumerate(W)))
    # ---------- loop gaps: take a connected bunch of loops away
    def loopgaps():
        for i,(a,l,s) in enumerate(W):
            n=byid[a][0];tc=R.tables(n).tc_cycles;sizes=[z for z in (2,4,8,16,32,64,96) if z<=len(l)*(1 if n==6 else .9)]
            if not sizes: continue
            for z in (rng.sample(sizes,1) if n==6 else rng.sample(sizes,min(3,len(sizes)))):
                on=collections.defaultdict(list)
                for q in l:
                    for c in tc[q]: on[int(c)].append(q)
                got=[rng.choice(l)];gs=set(got);front=list(got)
                while len(gs)<z:
                    nb=[q for f in front for c in tc[f] for q in on[int(c)] if q not in gs]
                    q=rng.choice(nb) if nb else rng.choice([q for q in l if q not in gs]);gs.add(q);front.append(q)
                yield dict(solution=f"s{i:06d}",route=a,missing=sorted(gs),level=sizes.index(z)+1,split=rows[byid[a]]["split"])
    dump("loop_gaps",loopgaps())
    # ---------- route gaps
    C={n:ctx(n) for n in (6,7)};LV=((1,1),(2,3),(4,7),(8,15),(16,31),(32,60));full={}
    stat=lambda n,r: rows.get((n,r),rows.get((n,R.mirror(r))))
    def key(n,r,i,j,p,e): return (n,len(p),R.unparse(p[:i-1])+str(p[i-1][0]),R.unparse(p[j:]) if j<len(p) else "",e[j] if j<len(p) else -1,i)
    G=[];
    for k in order:
        n,r=k;v=rows[k]
        if v["status"]!="works": continue
        for t in ([r] if n==6 else [r,R.mirror(r)]):
            p=R.parse(t);m=len(p);lay=R.lay(t,n)
            for lv,(a,b) in enumerate(LV,1):
                if a>m-1: break
                for _ in range(1 if n==6 else 12):
                    L=rng.randint(a,min(b,m-1));i=rng.randint(1,m-L);G.append((n,t,i,i+L,lv,ids[k],key(n,t,i,i+L,p,lay.entries)))
    G=list({(x[0],x[1],x[2],x[3]):x for x in G}.values());say("route gaps",len(G))
    want=collections.defaultdict(lambda:[[],[]]);[want[x[6]] for x in G]
    comp6=lambda r,s: (s==0 and len(R.parse(r))<=9) or (s==4 and len(R.parse(r))<=20)
    for (n,r),v in rows.items():
        if v["status"]=="open" or (n==7 and v["status"]!="works"): continue
        for t in {r,R.mirror(r)}:
            p=R.parse(t);e=R.lay(t,n).entries;m=len(p);pre=[R.unparse(p[:i-1])+str(p[i-1][0]) if i else "" for i in range(m+1)];suf=[R.unparse(p[j:]) if j<m else "" for j in range(m+1)]
            for i in range(1,m):
                for j in range(i+1,m+1):
                    w=want.get((n,m,pre[i],suf[j],e[j] if j<m else -1,i))
                    if w is not None and R.lay(t,n).score==v["score"]: w[v["status"]=="dead"].append(t)
    say("lookup done")
    def fin(x):
        n,t,i,j,lv,a,k=x;v=stat(n,t);w=want[k];sc=v["score"];same=lambda q:stat(n,q)["score"]==sc
        good={q for q in w[0] if same(q)};dead={q for q in w[1] if same(q)};done=False
        if n==6 and comp6(t,sc): done=True
        elif j-i<=(3 if j<len(R.parse(t)) else 2) and (n==6 or v["family"]=="n7:record"):
            done=True
            for q in gap(n,C[n],t,i,j):
                s=stat(n,q);st=s["status"] if s else settle(q,n,cap=10**6)[0]
                if st=="open": done=False
                else: (good if st=="works" else dead).add(q)
        assert t in good
        ng,nd=len(good),len(dead)                              # full counts; a training gap must not list held-out routes
        if v["split"]=="train": good={q for q in good if own_split(n,q)=="train"};dead={q for q in dead if own_split(n,q)=="train"}
        good=sorted(good,key=lambda q:q!=t);dead=sorted(dead);random.Random(1).shuffle(dead)
        return dict(route=a,text=t,**{"from":i,"to":j},level=lv,answers=good[:50],answer_count=ng,answers_complete=done,dead_fills=dead[:20],dead_count=nd,split=v["split"])
    FIN=fin
    with Pool(4) as p: dump("route_gaps",p.imap(callfin,G,chunksize=100))
