"""Kernels that the exact solver left undecided: try again with the map's order and with the random order.
usage: undecided.py KERNELS.json OUT.jsonl N CAP PROCESSES NET.pt:PASSES [NET.pt:PASSES ...]"""
import json
import multiprocessing as mp
import sys
from pathlib import Path

import torch

from common import Kernel, solve
from net import MapNet, loop_map

src, out, n, cap, procs = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
NETS = {}


def work(text):
    torch.set_num_threads(1)
    k, rec = Kernel(text, n), dict(route=text)
    rec["random"] = solve(k, None, cap=cap, check=True)[::2]
    for spec in sys.argv[6:]:
        path, passes = spec.rsplit(":", 1)
        if path not in NETS:
            NETS[path] = MapNet()
            NETS[path].load_state_dict(torch.load(path))
            NETS[path].eval()
        rec[f"{Path(path).stem}/{passes}"] = solve(k, loop_map(NETS[path], k, int(passes)), cap=cap, check=True)[::2]
    return rec


if __name__ == "__main__":
    with mp.Pool(procs) as pool, open(out, "w") as f:
        for rec in pool.imap_unordered(work, json.load(open(src))):
            f.write(json.dumps(rec) + "\n")
            f.flush()
