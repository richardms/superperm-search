from where import REPO, SHARED
import sys,json,glob,collections
sys.path[:0]=[SHARED+"/experiments/nest",SHARED+"/experiments/refill",REPO]
import gdec
out=[]
from superperm.evaluator import is_superpermutation
for f in sorted(glob.glob(SHARED+"/data/known/5905/*")):
    for s in open(f).read().split():
        if len(s)!=5905 or not s.isdigit(): print("skip",f,len(s)); continue
        r,why=gdec.gdecode(s,7); out.append((f.split("/")[-1],s,r,why))
print(len(out),collections.Counter(x[3] for x in out if not x[2]),len({x[2][0] for x in out if x[2]}))
json.dump(out,open("dec7.json","w"))
