"""Pricer with openings at steps of weight 2 or 3 (trail = cyclic word; run opened between two perm windows)."""
import sys, time; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from pm import *
from ortools.sat.python import cp_model
def cyclic_words(sel):
    keys,strs=slices(sel); cyc,succ=trails(strs)
    out=[]
    for c in cyc:
        C=''.join(strs[i][5:] for i in c)   # cyclic word: each slice minus its 5-letter overlap with predecessor
        out.append(C)
    return out
def openings(C, wmin=2):
    l=len(C); CC=C+C+C
    pos=[p for p in range(l) if len(set(CC[p:p+8]))==8]
    ops=[]
    for i,p in enumerate(pos):
        q=pos[(i+1)%len(pos)]+(l if i+1==len(pos) else 0)
        w=q-p
        if w>=wmin:
            s=q%l; run=CC[s:s+l-w+8]
            ops.append((w,run))
    return ops
def price2(sel, secs=120, minov=2, wmin=2, workers=4, verbose=False, word=False, hint=None):
    Cs=cyclic_words(sel); T=len(Cs)
    nodes=[]  # (trail, w, run)
    for t,C in enumerate(Cs):
        for w,run in openings(C,wmin): nodes.append((t,w,run))
    n=len(nodes)
    pre={}
    for i,(t,w,r) in enumerate(nodes):
        for k in range(minov,8): pre.setdefault(r[:k],[]).append(i)
    m=cp_model.CpModel(); D=n; arcs=[]; cost=[]
    act=[m.NewBoolVar('') for i in range(n)]
    for i in range(n): arcs.append((i,i,act[i].Not()))
    for t in range(T): m.AddExactlyOne(act[i] for i in range(n) if nodes[i][0]==t)
    for i in range(n):
        b=m.NewBoolVar(''); arcs.append((D,i,b)); m.AddImplication(b,act[i])
        b=m.NewBoolVar(''); arcs.append((i,D,b)); m.AddImplication(b,act[i])
        cost.append((3-nodes[i][1])*act[i])    # +1 for weight-2 opening
    jarc=[]
    for i,(t,w,r) in enumerate(nodes):
        best={}
        for k in range(7,minov-1,-1):
            for j in pre.get(r[-k:],()):
                if nodes[j][0]!=t and j not in best: best[j]=k
        for j,k in best.items():
            b=m.NewBoolVar(''); arcs.append((i,j,b)); cost.append((5-k)*b); jarc.append((i,j,k,b))
    m.AddCircuit(arcs)
    m.Minimize(sum(cost))
    s=cp_model.CpSolver(); s.parameters.max_time_in_seconds=secs; s.parameters.num_workers=workers
    s.parameters.log_search_progress=verbose
    st=s.Solve(m)
    # J here = joins + opening extras; total length = BASE + Q + J
    solved = st in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    res=dict(status=s.StatusName(st),J=s.ObjectiveValue() if solved else None,bound=s.BestObjectiveBound(),T=T,Q=Q(sel),nodes=n,arcs=len(jarc))
    if word and solved:
        nxt={i:(j,k) for i,j,k,b in jarc if s.Value(b)}
        tgt=set(j for j,_ in nxt.values())
        first=[i for i in range(n) if s.Value(act[i]) and i not in tgt][0]
        w=nodes[first][2]; o=first
        while o in nxt:
            o,k=nxt[o]; w+=nodes[o][2][k:]
        res['len']=len(w); res['ok']=is_superperm(w); res['word']=w
    return res
if __name__=='__main__':
    sel=read_sel(sys.argv[1]); r=price2(sel,float(sys.argv[2]),minov=int(sys.argv[3]),word=True)
    w=r.pop('word',None)
    if w and r['ok']:
        print(r, 'L=', len(w))
    else:
        print(r, 'no verified word')
    if w and r['ok']: open(sys.argv[4] if len(sys.argv)>4 else 'last_word.txt','w').write(w)
