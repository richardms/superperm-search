"""Can the model tell a real n=7 kernel from its near misses? Leave-one-family-out test.

python -m superperm.ml.family_eval --n6 results/labels_n6.csv --n7 results/near_miss_n7.csv
A family is one kernel known to complete plus its one-edit variants with a
definite solver answer (timeouts dropped). For each family in turn we train on
n=6 labels plus the other n=7 families, then rank the held-out family. Reported:
where the real kernel lands among its family (1 = top), and the AUC within the
family when it has both completable and impossible members. Baselines: a network
trained on n=6 only, logistic regression on simple counts, and score.
"""
from __future__ import annotations

import argparse
import csv
import json

import numpy as np

from .train import auc, load, logreg, predict, train_net


def load_n7(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for r in rows:                       # the base kernels are known to complete (the corpus has strings for them)
        if r["edit"] == "base":
            r["label"] = "solved"
    rows = [r for r in rows if r["label"] in ("solved", "infeasible")]
    tmp = "/tmp/_n7_rows.csv"
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["n", "digits", "score", "cycles", "label", "quick", "seconds"])
        for r in rows:
            w.writerow([7, r["digits"], r["score"], r["cycles"], r["label"], r["quick"], r["seconds"]])
    items = load([tmp])
    fam = {r["digits"]: r["family"] for r in rows}
    edit = {r["digits"]: r["edit"] for r in rows}
    for x in items:
        x["family"], x["edit"] = fam[x["digits"]], edit[x["digits"]]
    return items


def rank_of_base(fam, scores):
    base = [s for x, s in zip(fam, scores) if x["edit"] == "base"]
    if not base:
        return None
    return 1 + sum(s > base[0] for s in scores)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n6", required=True)
    ap.add_argument("--n7", required=True)
    ap.add_argument("--n6-sample", type=int, default=4000)
    ap.add_argument("--epochs", type=int, default=12)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--out", default="results/family_eval.json")
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    n6 = [x for x in load([a.n6]) if not x["quick"]]
    n6 = [n6[i] for i in rng.permutation(len(n6))[:a.n6_sample]]
    n7 = load_n7(a.n7)
    fams = sorted({x["family"] for x in n7})
    print(f"n=6 train {len(n6)}, n=7 rows {len(n7)} in {len(fams)} families", flush=True)
    base_net = train_net(n6, a.device, a.epochs, log=False)
    out = []
    for f in fams:
        test = [x for x in n7 if x["family"] == f]
        train7 = [x for x in n7 if x["family"] != f]
        y = [x["y"] for x in test]
        if len(test) < 2:
            continue
        net = train_net(n6 + train7, a.device, a.epochs, log=False)
        res = dict(family=f[:30], size=len(test), completable=int(sum(y)))
        for name, s in [("gnn_n6+n7", predict(net, test, a.device)), ("gnn_n6", predict(base_net, test, a.device)),
                        ("logreg", logreg(n6 + train7, test)), ("score", [x["score"] for x in test])]:
            res[name] = dict(base_rank=rank_of_base(test, s), auc=round(auc(y, s), 3))
        print(json.dumps(res), flush=True)
        out.append(res)
    with open(a.out, "w") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
