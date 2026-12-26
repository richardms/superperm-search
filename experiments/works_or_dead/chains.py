"""Closed chains of rows with a rotational symmetry (docs/symmetric_chains.md): chains with a symmetric finish against chains proved
to have none.  usage: chains.py NET.pt [NET.pt ...]      AUC within equal symmetry order, value and row count"""
import torch
from common import *  # noqa: F403
from net import RouteNet, encode

D = {}
for f in ("small_units_all4_m5_v-10.jsonl.gz", "small_units_all4_m8_v0.jsonl.gz"):
    for d in lines(ROOT / "data/sym_chains" / f):
        t = d["unit"] * d["k"]
        t = t[:t.rindex("[")] if t.endswith("]") else t            # cut the closed chain open where the unit ends
        if d["res"] in ("works", "dead") and R.lay(t, 7) is not None:
            D[t] = d
T = list(D)
y = np.array([D[t]["res"] == "works" for t in T])
print(len(T), "chains,", y.sum(), "work;", sorted(collections.Counter((D[t]["k"], D[t]["V"], D[t]["res"]) for t in T).items()))
S = [whole(t) for t in T]
hard = np.array([D[t]["nodes"] > 0 for t in T])
cols = {n: [counts(t)[i] for t in T] for i, n in ((0, "usable loops"), (2, "least choice"), (3, "few with <=2"))}
for p in sys.argv[1:]:
    net = RouteNet()
    net.load_state_dict(torch.load(p))
    with torch.no_grad():
        cols[Path(p).name] = np.concatenate([net.works(S[0].b, encode(S[k:k + 64])).numpy() for k in range(0, len(S), 64)])
for name, m in (("all", y | True), ("dead only after some search", y | hard)):
    i = np.flatnonzero(m)
    for what, cell in (("order, value, rows", lambda d: (d["k"], d["V"], d["rows"])), ("order, value", lambda d: (d["k"], d["V"]))):
        for c, v in cols.items():
            a, live, dead = auc_within(y[i], np.asarray(v, float)[i], [cell(D[T[j]]) for j in i])
            print(f"{name}; equal {what}: {live} live, {dead} dead: {c} {a:.3f}")
