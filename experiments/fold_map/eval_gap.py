"""Rebuild held-back cut routes: the one-pass gap map against random fills, the habit table and the step-by-step
network of experiments/route_net, on the same gaps with the same legal moves, beam of 32 and exact referee.
usage: eval_gap.py OUT.jsonl N SPLIT PER_LEVEL LEVELS STEP_NET.pt MAP.pt [MAP.pt ...]
The gaps are chosen as in experiments/route_net/evaluate.py. Each method's search time is recorded without the
referee's time. Environment BEAM=512 widens the beam and leaves out the step-by-step network (for equal-time runs)."""
import collections
import importlib.util
import json
import math
import os
import random
import sys
import time
import zlib
from pathlib import Path

import numpy as np
import torch

from common import DATA, R
from gapmap import E, GapNet, scorer
from superperm.forest import settle

out, n, split, per, levels, step_path = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5], sys.argv[6]
torch.set_num_threads(1)
BEAM = int(os.environ.get("BEAM", 32))
spec = importlib.util.spec_from_file_location("route_net_net", Path(__file__).resolve().parents[1] / "route_net/net.py")
RN = importlib.util.module_from_spec(spec)
spec.loader.exec_module(RN)
step_net = RN.RouteNet()
step_net.load_state_dict(torch.load(step_path))
step_net.eval()

routes = {r["id"]: r for r in R.read(DATA / "routes.jsonl.gz")}
count = collections.Counter()
for r in routes.values():
    if r["n"] == 6 and r["split"] == "train" and r["label"] == "works":
        for t in {r["route"], R.mirror(r["route"])}:
            rows = R.parse(t)
            for a, b in zip(rows, rows[1:]):
                count[5 - a[0], E.JOINS.index(a[1]), 5 - b[0]] += 1
prev = collections.Counter()
for (a, j, b), c in count.items():
    prev[a] += c


def habit(items):
    res = []
    for s, opts in items:
        a = s.b.n - 1 - len(s.recent[-1])
        p = np.array([count[a, o[0], s.b.n - 1 - o[1]] + 0.5 for o in opts]) / (prev[a] + 18)
        res.append(np.log(p / p.sum()))
    return res


def uniform(items):
    return [np.full(len(o), -math.log(len(o))) for _, o in items]


methods = [("random", uniform), ("habit", habit)] + ([("step_net", RN.scorer(step_net))] if BEAM == 32 else [])
for p in sys.argv[7:]:
    m = GapNet()
    m.load_state_dict(torch.load(p))
    m.eval()
    methods += [(f"{Path(p).stem}", scorer(m)), (f"{Path(p).stem}+habit", scorer(m, extra=habit))]
memo = {}


def judge(text, g):
    if text in g["answers"]:
        return "works"
    if text in g["dead_fills"]:
        return "dead"
    if text not in memo:
        memo[text] = settle(text, n, cap=300_000)[0]
    return memo[text]


gaps = collections.defaultdict(list)
for g in R.read(DATA / "route_gaps.jsonl.gz"):
    r = routes[g["route"]]
    if r["n"] == n and g["split"] == split and str(g["level"]) in levels.split(","):
        gaps[g["level"], g["to"] == len(R.parse(g["text"]))].append(g)
todo = [g for k in sorted(gaps) for g in random.Random(7).sample(gaps[k], min(per, len(gaps[k])))]
with open(out, "w") as f:
    for g in todo:
        s0 = E.start(g["text"], g["from"], g["to"], n)
        rec = dict(route=g["route"], text=g["text"], **{"from": g["from"], "to": g["to"]}, level=g["level"], open_end=s0.target < 0)
        for name, fn in methods:
            noise = np.random.default_rng(zlib.crc32(g["text"].encode()) + g["from"]) if name == "random" else None
            t0 = time.perf_counter()
            done = [E.text_of(g["text"], g["from"], g["to"], s) for s in E.beam(s0, fn, BEAM, noise)]
            ms = 1000 * (time.perf_counter() - t0)
            rec[name] = dict(ms=round(ms, 2), finished=len(done), verdicts=[judge(t, g) for t in done[:10]], original=done.index(g["text"]) if g["text"] in done else -1)
        f.write(json.dumps(rec) + "\n")
        f.flush()
