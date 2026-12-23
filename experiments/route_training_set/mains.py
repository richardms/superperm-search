"""choose n=7 main paths evenly and prove a distance bound for each. usage: mains.py pick | bound K N"""
from where import REPO, SHARED
import sys,pickle,random,collections,json,time
sys.path.insert(0,REPO)
from superperm import routes as R
E=SHARED+"/experiments/n7_restrictions_review/"
def pick():
    G,A=pickle.load(open("mains.pkl","rb"));rng=random.Random(11);out=[];near=set()
    for r in json.load(open(E+"fixcomp/near/dead_full.json"))["best"]:
        if r[0]<=11: near.add((r[3],r[4]))
    for r in json.load(open(E+"allcomp/w_in_mixed39.json")): near.add((r[2],r[1]))
    print("near list",len(near))
    for gi,g in enumerate(G):
        split="train" if gi==0 else "test" if gi==1 else "val" if gi in (2,3) else "train"
        want={"train":60000 if gi==0 else 10**9,"test":12000,"val":4000}[split]
        cells=collections.defaultdict(list)
        for c in g:
            for m in A[c]: cells[c,m[0]].append(m)
        for v in cells.values(): rng.shuffle(v)
        # equal share per cell (companion x size), small cells whole
        order=sorted(cells,key=lambda k:len(cells[k]));left=want;take={}
        for i,k in enumerate(order): take[k]=min(len(cells[k]),max(1,left//(len(order)-i)));left-=take[k]
        used=set();n0=len(out)
        for k in order:
            v=sorted(cells[k],key=lambda m:m[3] in used)          # new words first
            ch=v[:take[k]]+[m for m in v[take[k]:] if (m[1],m[3]) in near or m[2]>=12]
            for m in ch: used.add(m[3]);out.append(dict(family=f"companions_{gi:03d}",split=split,companion=k[0],target=m[0],mark=m[1],alive=m[2],route=m[3],near=(m[1],m[3]) in near))
        print(gi,split,len(out)-n0,"words",len(used)) if gi<5 else None
    rng.shuffle(out);json.dump(out,open("mains_pick.json","w"));print(len(out),collections.Counter(x["split"] for x in out),sum(x["near"] for x in out))
def bound(k,n):
    d=json.load(open("mains_pick.json"))[k::n];t0=time.time()
    with open(f"mains_b{k}.jsonl","w") as f:
        for i,x in enumerate(d):
            rows=len(R.parse(x["route"]));B=97-rows-len(R.parse(x["companion"]))-(sum(len(j)-3 for _,j in R.parse(x["companion"]) if j))
            x["rows"],x["B"]=rows,B;x["bound"],x["W"]=R.rank_bound(x["route"],7,R.entry_of_mark(x["mark"]),x["companion"],7,B,5);f.write(json.dumps(x)+"\n")
            if i%2000==0: print(i,len(d),round(time.time()-t0),flush=True)
    print("done")
if sys.argv[1]=="pick": pick()
else: bound(int(sys.argv[2]),int(sys.argv[3]))
