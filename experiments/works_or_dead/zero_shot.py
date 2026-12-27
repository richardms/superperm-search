"""The networks trained at n=6 only, on 5,907 main paths with and without a mirror-pair finish.  usage: zero_shot.py NET.pt [NET.pt ...]
Compared within equal row count and equal kind of centre (number of symbol pairs that can be barred)."""
import torch
from common import *  # noqa: F403
from net import RouteNet, encode

D = [d for d in mirror_labels().values() if d["value"] == 5 and d["label"] != "open"]
S = [whole(d["route"]) for d in D]
y = np.array([d["label"] == "works" for d in D])
cell = [(d["rows"], d["pairs"]) for d in D]
hard = np.array([d["steps"] >= 10_000 for d in D])
F = np.array([counts(d["route"]) for d in D], float)
print(len(D), "main paths,", y.sum(), "work")
cols = {"usable loops": F[:, 0], "mean choice": F[:, 1], "least choice": F[:, 2], "few with <=2": F[:, 3]}
for p in sys.argv[1:]:
    net = RouteNet()
    net.load_state_dict(torch.load(p))
    with torch.no_grad():
        cols[Path(p).stem] = np.concatenate([net.works(S[0].b, encode(S[k:k + 64])).numpy() for k in range(0, len(S), 64)])
for name, sel in (("all", y | True), ("dead only after 10,000 steps or more", y | hard)):
    for kind in (5, 11, None):
        m = sel & np.array([kind in (None, d["pairs"]) for d in D])
        i = np.flatnonzero(m)
        r = {c: auc_within(y[i], v[i], [cell[j] for j in i]) for c, v in cols.items()}
        a = next(iter(r.values()))
        print(f"{name}; centre kind {kind}: {a[1]} live, {a[2]} dead;", ", ".join(f"{c} {v[0]:.3f}" for c, v in r.items()))
