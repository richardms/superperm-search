"""A short trial at n=8: can the exact solver finish a kernel with pure loops when the loop map (trained at n=6,
or at n=6 and n=7) sets the order?  usage: n8_trial.py CAP KERNEL [KERNEL ...]
The solver here is the search of superperm.forest with one addition: it remembers the largest number of loops it
ever had in place, to show how far an unfinished run got."""
import sys
import time
from pathlib import Path

import numpy as np
import torch
from numba import njit

from common import ROOT, Kernel, board, build_string
from net import MapNet, loop_map

N = 8


@njit(cache=True)
def search(oa, orr, ro, rn, onk, prio, cap, sol, NB):
    NR = onk.shape[0]; no = oa.shape[0]
    cov = onk.copy(); kill = np.zeros(no, np.int32); cn = np.zeros(NR, np.int32); par = np.full(NR, -1, np.int32); rem = 0
    for r in range(NR):
        if not onk[r]:
            rem += 1; cn[r] = rn[r]
    D = rem // NB + 2; sr = np.zeros(D, np.int32); si = np.zeros(D, np.int32); so = np.zeros(D, np.int32); dep = 0; nodes = 0; sel = True; deepest = 0
    while True:
        if sel:
            if dep > deepest:
                deepest = dep
            if rem == 0:
                for i in range(dep):
                    sol[i] = so[i]
                return dep, nodes, deepest
            best = -1; bc = 1 << 30; bp = 0
            for r in range(NR):
                if cov[r]:
                    continue
                c = cn[r]
                if c < bc or (c == bc and prio[r] < bp):
                    best = r; bc = c; bp = prio[r]
                    if c == 0:
                        break
            sr[dep] = best; si[dep] = -1; sel = False
        r = sr[dep]; found = -1; i = si[dep] + 1
        while i < rn[r]:
            o = ro[r, i]
            if kill[o] == 0:
                x = oa[o]
                while (not onk[x]) and cov[x]:
                    x = par[x]
                ok = True
                if not onk[x]:
                    for b in range(NB):
                        if orr[o, b] == x:
                            ok = False
                if ok:
                    found = o; break
            i += 1
        si[dep] = i
        if found < 0:
            dep -= 1
            if dep < 0:
                return -1, nodes, deepest
            o = so[dep]
            for b in range(NB - 1, -1, -1):
                c = orr[o, b]
                for j in range(rn[c]):
                    o2 = ro[c, j]; kill[o2] -= 1
                    if kill[o2] == 0:
                        for b2 in range(NB):
                            cn[orr[o2, b2]] += 1
                cov[c] = False; par[c] = -1
            rem += NB; continue
        o = found; nodes += 1
        if nodes > cap:
            return -2, nodes, deepest
        for b in range(NB):
            c = orr[o, b]; cov[c] = True; par[c] = oa[o]
            for j in range(rn[c]):
                o2 = ro[c, j]; kill[o2] += 1
                if kill[o2] == 1:
                    for b2 in range(NB):
                        cn[orr[o2, b2]] -= 1
        rem -= NB; so[dep] = o; dep += 1; sel = True


def run(k, order, cap, seed=0):
    b, nb, on = board(k.n), k.n - 2, k.on
    use, hang, brings, place = [], [], [], []
    for q in np.flatnonzero(~k.bad):
        members = b.members[q].tolist()
        for a in [c for c in members if on[c]] or members:
            use.append(int(q)); hang.append(a); place.append(members.index(a)); brings.append([c for c in members if c != a])
    use = np.array(use)
    rng = np.random.default_rng(seed)
    key = rng.random(len(use)) if order is None else -order[use, place] + 1e-9 * rng.random(len(use))
    lists = [[] for _ in range(b.nr)]
    for o in np.argsort(key, kind="stable"):
        for c in brings[o]:
            lists[c].append(o)
    rn = np.array([len(x) for x in lists], np.int32)
    ro = np.full((b.nr, max(1, rn.max())), -1, np.int32)
    for c in range(b.nr):
        ro[c, :rn[c]] = lists[c]
    sol = np.zeros(b.nr, np.int32)
    d, nodes, deepest = search(np.array(hang, np.int32), np.array(brings, np.int32), ro, rn, on, rng.permutation(b.nr).astype(np.int32), cap, sol, nb)
    return d, int(nodes), int(deepest), sorted(int(use[o]) for o in sol[:max(d, 0)])


if __name__ == "__main__":
    cap = int(sys.argv[1])
    torch.set_num_threads(4)
    nets = {}
    for name in ("loop_map_n6", "loop_map_n67"):
        nets[name] = MapNet()
        nets[name].load_state_dict(torch.load(ROOT / "data/fold_map" / f"{name}.pt"))
        nets[name].eval()
    for text in sys.argv[2:]:
        k = Kernel(text, N)
        print(f"kernel {text}: {len(k.laid.cycles)} 1-cycles, score {k.laid.score}, loops needed {k.need}", flush=True)
        orders = [("random", 0, lambda: None)] + [(f"{name}, {p} pass{'es' if p > 1 else ''}", p, lambda net=net, p=p: loop_map(net, k, p)) for name, net in nets.items() for p in (1, 4, 16)]
        for name, p, fn in orders:
            t0 = time.time()
            order = fn()
            t1 = time.time()
            d, nodes, deepest, loops = run(k, order, cap)
            line = f"  {name:28s} map {t1 - t0:6.1f} s  solver {time.time() - t1:6.1f} s  steps {nodes:9d}  most loops in place {deepest:4d} of {k.need}"
            if d >= 0:
                s = build_string(k.text, loops, N, k.start)
                line += f"  FINISHED: string of {len(s)} letters, checked" if s else "  finished but the string failed its check"
                if s:
                    Path(f"n8_{text}_{len(s)}.txt").write_text(s)
            else:
                line += "  dead end proved" if d == -1 else "  not finished"
            print(line, flush=True)
