"""Works or dead on held-back routes: network against the guess from score and row count.  usage: judge.py NET.pt [NET.pt ...]"""
import collections
import sys

from engine import *  # noqa: F403
from net import *  # noqa: F403

D = Path(__file__).resolve().parents[2] / "data/route_training_set"
routes = [r for r in R.read(D / "routes.jsonl.gz") if r["kind"] == "kernel" and r["split"] in ("train", "val", "val_ends", "test")]


def whole(r):
    n, m = r["n"], len(R.parse(r["route"]))
    s = start(r["route"], m - 1, m, n)
    return s.step(next(o for o in s.options() if o[:2] == fill_of(r["route"], m - 1, m)[0]))


def auc(y, s):
    pos, neg = np.array(s)[np.array(y)], np.array(s)[~np.array(y)]
    d = pos[:, None] - neg[None]
    return float((d > 0).mean() + 0.5 * (d == 0).mean())


for n, split in ((6, "val"), (6, "test"), (7, "val_ends")):
    cell = collections.defaultdict(lambda: [1, 2])
    for r in routes:
        if r["n"] == n and r["split"] == "train":
            cell[r["score"], r["rows"]][0] += r["label"] == "works"
            cell[r["score"], r["rows"]][1] += 1
    Z = [r for r in routes if r["n"] == n and r["split"] == split]
    y = [r["label"] == "works" for r in Z]
    p = np.array([cell[r["score"], r["rows"]][0] / cell[r["score"], r["rows"]][1] for r in Z])
    S = [whole(r) for r in Z]
    for path in sys.argv[1:]:
        net = RouteNet()
        net.load_state_dict(torch.load(path))
        with torch.no_grad():
            s = np.concatenate([net.works(S[0].b, encode(S[k:k + 64])).numpy() for k in range(0, len(S), 64)])
        within, weight = 0.0, 0
        for c in {(r["score"], r["rows"]) for r in Z}:
            i = [k for k, r in enumerate(Z) if (r["score"], r["rows"]) == c]
            a = [y[k] for k in i]
            if 0 < sum(a) < len(a):
                w = sum(a) * (len(a) - sum(a))
                within, weight = within + w * auc(a, s[i]), weight + w
        print(f"n={n} {split} routes {len(Z)} ({sum(y)} work): guess {auc(y, p):.3f}  net {auc(y, s):.3f}  "
              f"net among routes of equal score and rows {within / max(weight, 1):.3f}  {Path(path).name}", flush=True)
