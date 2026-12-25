"""Run one of the solvers that did NOT work on a mirror-symmetric main path, in mirror pairs.

usage: run.py ROUTE SOLVER LIMIT [SEED]
  lazy    lazy.py        LIMIT = steps
  two     two.py         LIMIT = first levels to try
  repair  repair_pairs.py LIMIT = moves
  cpsat   cp_choose.py   LIMIT = seconds
  highs | scip | cbc     mip_cover.py   LIMIT = seconds
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from mirror import pair_problem, setup  # noqa: E402
from superperm.routes import build_string  # noqa: E402

if __name__ == "__main__":
    text, solver, limit = sys.argv[1], sys.argv[2], float(sys.argv[3])
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    t0 = time.time()
    D, why = setup(text)
    assert D is not None, why
    hm, use, on = pair_problem(D)
    B = (len(on) - int(on.sum())) // 5
    chosen, facts = None, ""
    if solver == "lazy":
        from lazy import solve_h
        res, chosen, nodes, _ = solve_h(hm, on, int(limit), seed)
        facts = f"steps {nodes}"
    elif solver == "two":
        from two import solve_two
        res, chosen, f = solve_two(hm, on, int(limit), 20_000, seed)
        facts = str(f)
    elif solver == "repair":
        from repair_pairs import mirror_repair
        res, loops, used = mirror_repair(text, int(limit), 0.15, seed)
        facts = f"{loops if res == 'open' else ''} moves {used}"
    elif solver == "cpsat":
        from cp_choose import cp_choose
        res, chosen, rounds = cp_choose(hm, on, B, limit, 4, seed)
        facts = f"rounds {rounds}"
    else:
        from mip_cover import solve_cover
        res, chosen, rounds = solve_cover(hm, on, B, limit, solver.upper(), 4)
        facts = f"rounds {rounds}"
    if res == "works" and chosen is not None:
        loops = {int(use[u]) for u, a in chosen}
        loops |= {int(D["sq"][q]) for q in loops}
        w = build_string(text, sorted(loops), 7, 0)
        facts += f" | length {len(w) if w else None}"
    print(text, solver, res, facts, f"{time.time() - t0:.1f}s", flush=True)
