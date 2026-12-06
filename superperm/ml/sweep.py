"""Overnight n=7 sweep: sample live long asymmetric kernels, half steered by the network, solver-check all.

python -m superperm.ml.sweep --model results/gnn_n6_length.pt --until 05:30 --out results/sweep_n7.csv
Arms alternate restart by restart: "plain" (random order, top digit first with
probability 0.9) and "guided" (children ordered by the network's predicted
completability). Every kernel found (score >= --min-score, length in range,
no stuck 1-cycle) goes to a pool of CP-SAT workers. Solved kernels of score >= 15
are also written out as full strings.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import multiprocessing as mp
import os
import time

import numpy as np
import torch

from ..complete_tree import complete_tree
from ..kernel import make_kernel
from ..route import route_to_string
from .alive_search import AliveSearch
from .features import masks, membership, quick_infeasible
from .model import CompletionNet, graph_index, graph_inputs


def make_guide(path, n, device):
    ck = torch.load(path, map_location=device)
    net = CompletionNet(ck["hidden"], ck["layers"]).to(device)
    net.load_state_dict(ck["state"])
    net.eval()
    M = graph_index(n, device)

    def guide(snaps):
        feats = [graph_inputs(ik, us, n) for ik, us in snaps]
        cyc = torch.tensor(np.stack([f[0] for f in feats]), device=device)
        tc = torch.tensor(np.stack([f[1] for f in feats]), device=device)
        with torch.no_grad():
            return net(cyc, tc, M, n).cpu().numpy()
    return guide


def solve(args):
    arm, digits, seconds, strings_path = args
    k = make_kernel(digits, 0, 7)
    q = quick_infeasible(*masks(k), 7)
    if q:
        return arm, digits, k.score, len(k.cycles), "infeasible", q, 0.0
    status, route, _, used = complete_tree(k, seconds=seconds, workers=1, max_depth=40)
    if status == "solved" and k.score >= 15:
        with open(strings_path, "a") as f:
            f.write(f"{k.score} {digits} {route_to_string(route)}\n")
    return arm, digits, k.score, len(k.cycles), status, q or "", used


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--until", required=True, help="local wall-clock HH:MM to stop sampling")
    ap.add_argument("--min-score", type=int, default=10)
    ap.add_argument("--min-digits", type=int, default=30)
    ap.add_argument("--max-digits", type=int, default=70)
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--procs", type=int, default=3)
    ap.add_argument("--nodes", type=int, default=50000)
    ap.add_argument("--restart-seconds", type=float, default=60.0,
                    help="wall-clock cap per restart, same for both arms (the guided arm is ~1000x slower per node)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    hh, mm = map(int, a.until.split(":"))
    now = dt.datetime.now()
    stop = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if stop <= now:
        stop += dt.timedelta(days=1)
    strings_path = os.path.splitext(a.out)[0] + "_solved_strings.txt"
    arms = {"plain": AliveSearch(7, seed=a.seed)}
    if a.model:
        arms["guided"] = AliveSearch(7, seed=a.seed + 1, guide=make_guide(a.model, 7, a.device))
    new = not os.path.exists(a.out)
    f = open(a.out, "a", newline="")
    w = csv.writer(f)
    if new:
        w.writerow(["arm", "digits", "score", "cycles", "label", "quick", "seconds", "found_at"])
        f.flush()
    stats = {arm: dict(restarts=0, found=0, gen_s=0.0) for arm in arms}
    pending = []
    t_start = last_print = time.time()
    with mp.Pool(a.procs) as pool:
        i = 0
        while dt.datetime.now() < stop:
            arm = list(arms)[i % len(arms)]
            i += 1
            t0 = time.time()
            got = list(arms[arm].sample(1, a.min_score, a.min_digits, a.max_digits, top_first=0.9,
                                        nodes_per_restart=a.nodes, max_restarts=1,
                                        deadline=min(t0 + a.restart_seconds, stop.timestamp())))
            stats[arm]["gen_s"] += time.time() - t0
            stats[arm]["restarts"] += 1
            for _, d in got:
                stats[arm]["found"] += 1
                pending.append((pool.apply_async(solve, ((arm, d, a.seconds, strings_path),)), time.time() - t_start))
            still = []
            for res, at in pending:
                if res.ready():
                    w.writerow(list(res.get()) + [round(at)])
                    f.flush()
                else:
                    still.append((res, at))
            pending = still
            while len(pending) > 50:          # do not let the solver queue grow without bound
                res, at = pending.pop(0)
                w.writerow(list(res.get()) + [round(at)])
                f.flush()
            if time.time() - last_print >= 300:
                last_print = time.time()
                print(dt.datetime.now().strftime("%H:%M"), stats, flush=True)
        for res, at in pending:
            w.writerow(list(res.get()) + [round(at)])
    f.close()
    print("done", stats, flush=True)


if __name__ == "__main__":
    main()
