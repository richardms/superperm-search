"""Summarise evaluate.py results.  usage: table.py FILE... (the files of one set)"""
import gzip
import json
import sys

import numpy as np

rows = [json.loads(line) for p in sys.argv[1:] for line in (gzip.open(p, "rt") if p.endswith(".gz") else open(p))]
need = np.array([r["need"] for r in rows])
print(f"{len(rows)} kernels, {need.min()} to {need.max()} loops missing, median {np.median(need):.0f}; 2-cycles to choose from, median {np.median([r['choices'] for r in rows]):.0f}")
base = np.array([[x[1] for x in r["runs"]["random"]["runs"]] for r in rows], float)
print(f"{'order':20s} {'solved':>7s} {'no wrong turn':>13s} {'steps med':>9s} {'mean':>8s} {'fewer':>6s} {'solver ms':>9s} {'map ms':>7s} {'total ms':>8s} | {'AUC':>5s} {'pairs right':>11s} {'loops right':>11s} {'chance':>7s}")
for name in rows[0]["runs"]:
    use = [r["runs"][name] for r in rows if name in r["runs"]]
    ok = np.array([name in r["runs"] for r in rows])
    steps = np.array([[x[1] for x in u["runs"]] for u in use], float)
    ms, om = np.array([[x[2] for x in u["runs"]] for u in use]), np.array([u["order_ms"] for u in use])
    solved = np.mean([[x[0] == "works" for x in u["runs"]] for u in use])
    line = (f"{name:20s} {100 * solved:6.1f}% {100 * (steps == need[ok][:, None]).mean():12.1f}% {np.median(steps):9.0f} {steps.mean():8.0f} "
            f"{100 * (np.median(steps, 1) < np.median(base[ok], 1)).mean():5.0f}% {ms.mean():9.2f} {om.mean():7.2f} {(ms + om[:, None]).mean():8.2f} |")
    q = [(r["quality"][name], r["need"]) for r in rows if name in r["quality"]]
    if q:
        line += f" {np.mean([x['auc'] for x, _ in q]):5.2f} {np.mean([x['pairs'] / n for x, n in q]):11.0%} {np.mean([x['loops'] / n for x, n in q]):11.0%} {np.mean([x['chance'] for x, _ in q]):7.0%}"
    print(line)
