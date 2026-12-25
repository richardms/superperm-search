"""families, held-out sets and the leak rule -> split.pkl
related(a,b): they share a stretch of rows (either direction) covering two thirds of the shorter one."""
from where import REPO, SHARED
import sys,pickle,collections,hashlib,math
sys.path.insert(0,REPO)
from superperm import routes as R
rows,sol=pickle.load(open("kernels.pkl","rb"))
CORE="6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666"
H=lambda s:int(hashlib.sha256(s.encode()).hexdigest(),16)%100
def can(r): return min(r,R.mirror(r))
def mid(r,m):
    p=R.parse(r);i=(len(p)-m)//2;s=[R.unparse(p[q:q+m-1]+[(p[q+m-1][0],"")]) for q in {i,len(p)-m-i}];return min(can(x) for x in s)
# ends of the record family, grouped when they visit the same 1-cycles
def ends(r):
    a,b=r.split(CORE);return a,R.mirror("6"+b)[:-1]            # both ends written as left ends
core_entry=None
def endset(a):
    full=a+CORE;L=R.lay(full);k=len(R.parse(a+"6"))-1
    e=L.entries[k];from superperm.perms import all_perms;P=all_perms(7);inv={int(s):i for i,s in enumerate(P[e])}
    T=R.tables(7);out=set()
    for row in L.rows[:k]:
        for c in row:
            p=P[int((T.cyc==c).argmax())];q=[inv[int(s)]+1 for s in p];i=q.index(1);out.add(tuple(q[i:]+q[:i]))
    return frozenset(out)
rec=[k for k in rows if k[0]==7 and CORE in k[1] and rows[k]["status"]=="works"]
E_=collections.Counter(x for k in rec for x in ends(k[1]));g=collections.defaultdict(list)
for a in E_: g[endset(a)].append(a)
print("live record-family routes",len(rec),"end pieces",len(E_),"with different 1-cycles",len(g))
for v in g.values(): print("  ",v,sum(E_[a] for a in v))
grp=sorted(g.values(),key=lambda v:(len(v),v))
if __name__=="__main__" and len(sys.argv)>1:
    held=[a for v in grp if len(v)==int(sys.argv[1])][:int(sys.argv[2])];print("held-out ends",held)
