"""decode the 45,116 best n=6 strings into (kernel, loops) in gk marks"""
from where import REPO, SHARED
import sys,lzma,json,collections
sys.path[:0]=[SHARED+"/experiments/nest",SHARED+"/experiments/refill",REPO]
from multiprocessing import Pool
import gdec
def f(s):
    r,why=gdec.gdecode(s,6)
    return (r or [None,None])+() if False else (r[0] if r else None, r[1] if r else None, why)
if __name__=="__main__":
    S=lzma.open(SHARED+"/data/known/n6_minimal_872_all45116.txt.xz","rt").read().split()
    with Pool(4) as p: R=p.map(f,S,chunksize=200)
    json.dump(R,open("dec6.json","w"));print(len(S),{len(s) for s in S},collections.Counter(r[0] for r in R).most_common(60),collections.Counter(r[2] for r in R if not r[0]).most_common(5))
