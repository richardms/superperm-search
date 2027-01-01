"""routes table without splits: merge n=6 and n=7 kernels -> kernels.pkl"""
from where import REPO, SHARED
import sys,json,collections,pickle,glob
sys.path.insert(0,REPO)
from superperm import routes as R
def can(r): return min(r,R.mirror(r))
rows={}
def add(n,r,score,status,loops,src):
    m=R.mirror(r)
    if (n,m) in rows or (n,r) in rows:
        k=(n,r) if (n,r) in rows else (n,m);assert rows[k]["status"]==status or "open" in (status,rows[k]["status"]),(k,status,src)
        rows[k]["src"].add(src);return
    rows[n,r]=dict(n=n,route=r,score=score,status=status,loops=loops,src={src})
for f,s,src in (("k6_4_20.jsonl",4,"all_score4_to_20_rows"),("k6_8_20.jsonl",8,"all_score8_to_20_rows"),("k6_0_9.jsonl",0,"all_score0_to_9_rows"),("k6s_0_12.jsonl",0,"sample_score0_10_to_12_rows")):
    for l in open(f):
        k,st,lo,_=json.loads(l);add(6,R.from_marks(k),s,{"live":"works"}.get(st,st),lo,src)
print(len(rows))
for l in open("n7k.jsonl"):
    r,src,sc,st,lo,_=json.loads(l);add(7,r,sc,st,lo,src)
print(len(rows),collections.Counter((v["n"],v["score"],v["status"]) for v in rows.values()))
# known strings: every witness
sol=[];miss=collections.Counter()
def wit(n,r,loops,src,L):
    s=R.build_string(r,loops,n);assert s and len(s)==L,(r,src)
    if (n,r) not in rows and (n,R.mirror(r)) in rows:                       # rewrite for the stored direction
        import gdecx; r,loops=gdecx.back(n,r,loops);assert len(R.build_string(r,loops,n) or '')==L
    if (n,r) not in rows: rows[n,r]=dict(n=n,route=r,score=R.lay(r,n).score,status="works",loops=loops,src={src});miss[src]+=1
    assert rows[n,r]["status"]=="works",(r,rows[n,r]);rows[n,r]["src"].add(src);sol.append((n,r,tuple(sorted(loops)),src))
if len(sys.argv)>1:
    for k,l,_ in json.load(open("dec6.json")): wit(6,R.from_marks(k),l,"best_n6_strings",872)
    for f,s,(k,l),_ in json.load(open("dec7.json")): wit(7,R.from_marks(k),l,"known_5905",5905)
    for l in open(REPO+"/data/corpus/first_corpus/corpus.jsonl"):
        d=json.loads(l)
        if d["length"]!=5905: wit(7,R.from_marks(d["kernel"]),d["two_cycles"],f"corpus_{d['length']}",d["length"])
    print("solutions",len(sol),"distinct",len({s[:3] for s in sol}),"kernels not settled before",dict(miss))
    pickle.dump((rows,sol),open("kernels.pkl","wb"))
