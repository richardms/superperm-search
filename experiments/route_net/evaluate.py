"""Rebuild held-back cut routes with the network and two simple methods.
Check up to ten fills per method. Reuse known verdicts and keep capped, undecided searches as "open".
usage: evaluate.py NET.pt OUT.jsonl N SPLIT PER_LEVEL LEVELS PART PARTS
methods: random (any legal row), habit (how often a row and join follow the row before, from n=6 training routes), net
Every method uses the same legal moves and a beam of 32. Random samples one beam with noise."""
import collections
import json
import random
import sys
import zlib

from engine import *  # noqa: F403
from net import *  # noqa: F403
from superperm.forest import settle

path, out, n, split, per, levels, part, parts = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), sys.argv[6], int(sys.argv[7]), int(sys.argv[8])
torch.set_num_threads(1)
D = Path(__file__).resolve().parents[2] / "data/route_training_set"
routes = {r["id"]: r for r in R.read(D / "routes.jsonl.gz")}
count = collections.Counter()
for r in routes.values():
    if r["n"] == 6 and r["split"] == "train" and r["label"] == "works":
        for t in {r["route"], R.mirror(r["route"])}:
            rows = R.parse(t)
            for a, b in zip(rows, rows[1:]):
                count[5 - a[0], JOINS.index(a[1]), 5 - b[0]] += 1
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


net = RouteNet()
net.load_state_dict(torch.load(path))
net.eval()
netf, memo = scorer(net), {}


def judge(text, g):
    if text in g["answers"]:
        return "works"
    if text in g["dead_fills"]:
        return "dead"
    if text not in memo:
        memo[text] = settle(text, n, cap=300_000)[0]
    return memo[text]


gaps = collections.defaultdict(list)
for g in R.read(D / "route_gaps.jsonl.gz"):
    r = routes[g["route"]]
    if r["n"] == n and g["split"] == split and str(g["level"]) in levels.split(","):
        gaps[g["level"], g["to"] == len(R.parse(g["text"]))].append(g)
todo = [g for k in sorted(gaps) for g in random.Random(7).sample(gaps[k], min(per, len(gaps[k])))]
with open(out, "w") as f:
    for g in todo[part::parts]:
        s0 = start(g["text"], g["from"], g["to"], n)
        rec = dict(route=g["route"], text=g["text"], **{"from": g["from"], "to": g["to"]}, level=g["level"], open_end=s0.target < 0, family=routes[g["route"]]["family"])
        for name, fn, noise in (("random", uniform, np.random.default_rng(zlib.crc32(g["text"].encode()) + g["from"])), ("habit", habit, None), ("net", netf, None)):
            done = [text_of(g["text"], g["from"], g["to"], s) for s in beam(s0, fn, 32, noise)]
            rec[name] = dict(finished=len(done), verdicts=[judge(t, g) for t in done[:10]], original=done.index(g["text"]) if g["text"] in done else -1)
        f.write(json.dumps(rec) + "\n")
        f.flush()
