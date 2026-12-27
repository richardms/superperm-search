"""5,906 main paths that are their own mirror image: working against dead for mirror pairs with none, one and two symbols barred.
usage: up_to_5906.py NET.pt [NET.pt ...]      AUC within equal row count and equal kind of centre"""
import torch
from common import *  # noqa: F403
from net import RouteNet, encode

best, order = {}, {"works": 2, "dead": 1, "open": 0}
for f in FILES[:4] + ["../long_palindromes/verdicts_pure_value10.jsonl.gz"]:
    for d in lines(MIRROR / f):
        if f in FILES:
            k = d["route"], tuple(sorted(d["never_hop"]))
            if k not in best or order[d["result"]] > order[best[k]]:
                best[k] = d["result"]
        elif d["result"] == "works":
            best[d["route"], ()] = "works"
by = collections.defaultdict(dict)
for (r, bars), v in best.items():
    by[r][len(bars)] = max(v, by[r].get(len(bars), "dead"), key=lambda a: {"dead": 0, "open": 1, "works": 2}[a])
D = [(r, "works" in v.values()) for r, v in by.items() if value(r) == 10 and ("works" in v.values() or (set(v) == {0, 1, 2} and set(v.values()) == {"dead"}))]
T, y = [d[0] for d in D], np.array([d[1] for d in D])
cell = [(len(R.parse(t)), "even" if any(len(j) == 4 for _, j in R.parse(t)) else "plain") for t in T]
print(y.sum(), "work:", [t for t, a in D if a])
S = [whole(t) for t in T]
for i, n in ((3, "few with <=2"), (2, "least choice"), (0, "usable loops")):
    print(n, "%.3f" % auc_within(y, [counts(t)[i] for t in T], cell)[0], auc_within(y, [counts(t)[i] for t in T], cell)[1:])
for p in sys.argv[1:]:
    net = RouteNet()
    net.load_state_dict(torch.load(p))
    with torch.no_grad():
        v = np.concatenate([net.works(S[0].b, encode(S[k:k + 64])).numpy() for k in range(0, len(S), 64)])
    print(Path(p).name, "%.3f" % auc_within(y, v, cell)[0])
