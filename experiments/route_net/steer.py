"""Search for working kernels of a wanted score by cutting a stretch out of a kernel and refilling it.

usage: steer.py ARM N SCORE STARTS.json SECONDS SEED OUT.jsonl [NET.pt]
ARM  none    fills are random legal rows, the next kernel to change is any one found so far
     simple  fills follow the habit table, kernels that pass the fast test are chosen 9 times in 10
     net     fills follow the network, kernels it scores higher are chosen more often
     mixed   fills follow the habit table (cheap), kernels the network scores higher are chosen more often
The network's log-probabilities are halved before sampling, and a kernel loses score each time it is chosen:
without that the search kept rebuilding the same few kernels.
Each arm has the same time budget and checks one kernel per mirror pair. At n=7, a fast-test rejection
is logged as dead with zero solver nodes. All other candidates go to the capped solver, which can return open.
The fast test (n=7) is unit propagation plus a component count, from the project's shared folder."""
import collections
import json
import os
import random
import sys
import time

from engine import *  # noqa: F403
from net import *  # noqa: F403
from superperm.forest import settle

arm, n, score, starts, seconds, seed, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], float(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
torch.set_num_threads(1)
rng, noise = random.Random(seed), np.random.default_rng(seed)
D = Path(__file__).resolve().parents[2] / "data/route_training_set"
MARK = {"321": "", "4321": "-", "312": "~", "4312": "=", "132": "<", "213": ">"}
if n == 7:
    sys.path.insert(0, os.environ.get("ROUTES_SHARED", "/mnt/project-files/superperm") + "/experiments/refill")
    import gprop


def fast(text):
    if n == 6:
        return True
    rows = R.parse(text)
    v = gprop.verdict("".join(f"{d}{MARK[j]}" if j else str(d) for d, j in rows))
    return bool(v[0] and v[1][0])


count, prev = collections.Counter(), collections.Counter()
if arm in ("simple", "mixed"):
    for r in R.read(D / "routes.jsonl.gz"):
        if r["n"] == 6 and r["split"] == "train" and r["label"] == "works":
            for t in {r["route"], R.mirror(r["route"])}:
                rows = R.parse(t)
                for a, b in zip(rows, rows[1:]):
                    count[5 - a[0], JOINS.index(a[1]), 5 - b[0]] += 1
                    prev[5 - a[0]] += 1


def habit(items):
    res = []
    for s, opts in items:
        a = n - 1 - len(s.recent[-1])
        p = np.array([count[a, o[0], n - 1 - o[1]] + 0.5 for o in opts]) / (prev[a] + 18)
        res.append(np.log(p / p.sum()))
    return res


def uniform(items):
    return [np.full(len(o), -math.log(len(o))) for _, o in items]


if arm in ("net", "mixed"):
    net = RouteNet()
    net.load_state_dict(torch.load(sys.argv[8]))
    net.eval()
    raw = scorer(net)


def soft(items):
    res = []
    for p in raw(items):
        p = p / 2
        res.append(p - np.log(np.exp(p).sum()))
    return res


fill = {"none": uniform, "simple": habit, "mixed": habit, "net": soft}[arm]
uses = collections.Counter()


def whole(text):
    m = len(R.parse(text))
    s = start(text, m - 1, m, n)
    return s.step(next(o for o in s.options() if o[:2] == fill_of(text, m - 1, m)[0]))


def rate(texts):
    with torch.no_grad():
        S = [whole(t) for t in texts]
        return net.works(S[0].b, encode(S)).tolist()


pool, weight, seen = [], [], set()


def add(texts, passed):
    v = rate(texts) if arm in ("net", "mixed") else [0.0] * len(texts)
    for t, p, x in zip(texts, passed, v):
        pool.append((t, p, x))


def choose():
    if arm == "none" or len(pool) < 2:
        return rng.choice(pool)[0]
    if arm == "simple":
        good = [p for p in pool[-3000:] if p[1]]
        return rng.choice(good if good and rng.random() < 0.9 else pool)[0]
    if rng.random() < 0.1:
        return rng.choice(pool)[0]
    some = rng.sample(pool, min(len(pool), 12))              # best of twelve
    t = max(some, key=lambda p: p[2] - 0.5 * uses[p[0]])[0]
    uses[t] += 1
    return t


first = [t for t in json.load(open(starts)) if len(R.parse(t)) > 2]
for t in first:
    seen.add(min(t, R.mirror(t)))
add(first, [True] * len(first))
warm = start(first[0], 1, 2, n)
settle(first[0], n, cap=1000)
fast(first[0])
fill([(warm, warm.options() or [(0, 1, (0,), (0,))])])
t0, moves, tally, f = time.time(), 0, collections.Counter(), open(out, "w")
while time.time() - t0 < seconds:
    moves += 1
    t = choose()
    if rng.random() < 0.5:
        t = R.mirror(t)
    m = len(R.parse(t))
    if rng.random() < 0.35:                                   # an open end
        i, j = m - rng.randint(1, min(m - 1, 14)), m
    else:
        L = rng.randint(1, min(m - 1, 8))
        i = rng.randint(1, m - L)
        j = i + L
    s = start(t, i, j, n)
    s.need += score - R.lay(t, n).score
    s.rows = max(1, s.rows + rng.choice((-2, -1, 0, 0, 0, 1, 2)))
    new = []
    for z in beam(s, fill, 8, noise):
        k = text_of(t, i, j, z)
        c = min(k, R.mirror(k))
        if c not in seen:
            seen.add(c)
            new.append(c)
    if not new:
        continue
    passed = [fast(c) for c in new]
    add(new, passed)
    for (c, p, x) in pool[-len(new):]:
        st, loops, nodes = settle(c, n, cap=300_000) if p else ("dead", None, 0)
        tally[st] += 1
        tally["passes"] += p
        f.write(json.dumps([round(time.time() - t0, 1), c, st, int(p), nodes, round(x, 3), loops]) + "\n")
        if st == "works" and n == 7 and score >= 20:
            text = R.build_string(c, loops, n)
            print("FOUND", len(text), c, text, flush=True)
    f.flush()
print(json.dumps(dict(arm=arm, n=n, score=score, seed=seed, seconds=round(time.time() - t0), moves=moves, new=len(seen) - len(first), **tally)), flush=True)
