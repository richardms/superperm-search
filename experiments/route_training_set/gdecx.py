from where import REPO, SHARED
import sys
sys.path.insert(0,REPO)
from superperm import routes as R
from superperm.perms import all_perms
def back(n,r,loops):
    """the same loops seen from the mirrored route laid from the identity"""
    t=R.tables(n);P=all_perms(n);x=P[R.lay(r,n).end][::-1];new={int(s):i for i,s in enumerate(x)}
    inv={frozenset(map(int,m)):q for q,m in enumerate(t.tc_cycles)};out=[]
    first={};
    for p in range(t.n_perms): first.setdefault(int(t.cyc[p]),p)
    from superperm.perms import perm_index_table
    for q in loops:
        out.append(inv[frozenset(int(t.cyc[R.perm_id(tuple(new[int(s)] for s in P[first[int(c)]][::-1]),n)]) for c in t.tc_cycles[q])])
    return R.mirror(r),sorted(out)
