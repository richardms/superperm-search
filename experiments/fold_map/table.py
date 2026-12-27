"""Summarise evaluate.py results.  usage: table.py FILE..."""
import json
import sys

import numpy as np

for path in sys.argv[1:]:
    rows = [json.loads(line) for line in open(path)]
    need = np.array([r["need"] for r in rows])
    print(f"\n{path}: {len(rows)} kernels, loops needed median {np.median(need):.0f}")
    print(f"{'order':22s} {'solved':>7s} {'no wrong turn':>13s} {'steps med':>10s} {'steps mean':>11s} {'solver ms':>10s} {'map ms':>8s} {'total ms mean':>13s} {'total ms med':>12s}")
    for name in rows[0]["runs"]:
        st = np.array([[x[0] for x in r["runs"][name]["runs"]] for r in rows])
        nodes = np.array([[x[1] for x in r["runs"][name]["runs"]] for r in rows], float)
        ms = np.array([[x[2] for x in r["runs"][name]["runs"]] for r in rows])
        om = np.array([r["runs"][name]["order_ms"] for r in rows])
        print(f"{name:22s} {100 * (st != 'open').mean():6.1f}% {100 * (nodes == need[:, None]).mean():12.1f}% {np.median(nodes):10.0f} {nodes.mean():11.0f} "
              f"{ms.mean():10.2f} {om.mean():8.2f} {(ms + om[:, None]).mean():13.2f} {np.median(ms + om[:, None]):12.2f}")
