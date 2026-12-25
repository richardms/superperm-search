"""For a main path: how many whole 2-cycles could bring each 1-cycle that is off the path (issue 50).

A 2-cycle can be used if at most one of its 1-cycles is on the path and the path does not itself use one of
its steps.  Prints, for some known main paths, the share of 1-cycles on the path, the usable 2-cycles against
the number needed, and how many usable 2-cycles each off-path 1-cycle has.

usage: usable.py [ROUTE N]
"""
from __future__ import annotations

import collections
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from superperm.kernel import tables  # noqa: E402
from superperm.routes import lay  # noqa: E402

KNOWN = [
    ("Egan 5,908", 7, "5"),
    ("5,907 jupiter", 7, "66666[4321]66666[4321]66666[4321]66666"),
    ("Egan 5,906", 7, "66466466466644666466466466"),
    ("record 5,905", 7, "4666446666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666446664"),
    ("six symbols, 5555", 6, "5555"),
    ("six symbols, 553555", 6, "553555"),
    ("six symbols, two whole 3-cycles", 6, "5555[4321]5555"),
    ("six symbols, three whole 3-cycles", 6, "5555[4321]5555[4321]5555"),
    ("six symbols, 553553[132]452555", 6, "553553[132]452555"),
]


def usable(text: str, n: int):
    """-> (1-cycles on the path, usable 2-cycles, usable 2-cycles through each off-path 1-cycle)."""
    k, t = lay(text, n), tables(n)
    on = np.zeros(t.n_cycles, bool)
    on[k.cycles] = True
    hits = on[t.tc_cycles].sum(axis=1)
    hits[sorted(k.forbidden)] = 99
    ok = hits <= 1
    cnt = np.zeros(t.n_cycles, int)
    for q in np.flatnonzero(ok):
        for c in t.tc_cycles[q]:
            if not on[c]:
                cnt[c] += 1
    return int(on.sum()), int(ok.sum()), cnt[~on]


if __name__ == "__main__":
    todo = [("given", int(sys.argv[2]), sys.argv[1])] if len(sys.argv) > 2 else KNOWN
    for name, n, text in todo:
        m, nok, off = usable(text, n)
        tot = tables(n).n_cycles
        need = (tot - m) // (n - 2)
        print(f"{name}: {m} of {tot} 1-cycles on the path ({m / tot:.0%}), {nok} usable 2-cycles for {need} needed "
              f"({nok / need:.1f} each), per off-path 1-cycle: mean {off.mean():.2f}, least {off.min()}, "
              f"counts {sorted(collections.Counter(off.tolist()).items())}")
