"""Summarise eval_gap.py results.  usage: table_gap.py FILE..."""
import json
import sys

import numpy as np

for path in sys.argv[1:]:
    rows = [json.loads(line) for line in open(path)]
    names = [k for k in rows[0] if isinstance(rows[0][k], dict)]
    print(f"\n{path}")
    for kind, part in (("both sides fixed", [r for r in rows if not r["open_end"]]), ("open end", [r for r in rows if r["open_end"]])):
        if not part:
            continue
        print(f"  {kind}: {len(part)} gaps")
        print(f"    {'method':22s} {'first fill works':>16s} {'one of ten works':>16s} {'original found':>14s} {'undecided fills':>15s} {'ms per gap':>10s}")
        for m in names:
            top = lambda r, k: "works" in r[m]["verdicts"][:k]
            print(f"    {m:22s} {100 * np.mean([top(r, 1) for r in part]):15.0f}% {100 * np.mean([top(r, 10) for r in part]):15.0f}% "
                  f"{100 * np.mean([r[m]['original'] >= 0 for r in part]):13.0f}% {sum(r[m]['verdicts'].count('open') for r in part):15d} {np.mean([r[m]['ms'] for r in part]):10.1f}")
