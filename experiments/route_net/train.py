"""Train on the n=6 training gaps and n=6 training routes.  usage: train.py OUT.pt EPOCHS SEED THREADS"""
import json
import random
import sys
import time

from engine import *  # noqa: F403
from net import *  # noqa: F403

out, epochs, seed, threads = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
torch.set_num_threads(threads)
torch.manual_seed(seed)
rng = random.Random(seed)
D = Path(__file__).resolve().parents[2] / "data/route_training_set"
routes = [r for r in R.read(D / "routes.jsonl.gz") if r["n"] == 6]
split = {r["id"]: r["split"] for r in routes}
gaps = [g for g in R.read(D / "route_gaps.jsonl.gz") if split.get(g["route"]) in ("train", "val")]


def prep(g):
    i, j = g["from"], g["to"]
    return start(g["text"], i, j, 6), sorted({tuple(fill_of(t, i, j)) for t in g["answers"]})


def whole(r):
    rows = R.parse(r["route"])
    if len(rows) == 1:
        return None
    s = start(r["route"], len(rows) - 1, len(rows), 6)          # the finished route, nothing left to place
    o = [x for x in s.options() if (x[0], x[1]) == fill_of(r["route"], len(rows) - 1, len(rows))[0]]
    return s.step(o[0])


data = {k: [prep(g) for g in gaps if g["split"] == k] for k in ("train", "val")}
judged = {k: [(s, r["label"] == "works") for r in routes if r["split"] == k for s in [whole(r)] if s] for k in ("train", "val")}
print({k: len(v) for k, v in data.items()}, {k: len(v) for k, v in judged.items()}, flush=True)


def sample(item, r):
    """a random point along a random known answer, and every next step some known answer takes from there"""
    s, fills = item
    f, k = r.choice(fills), r.randrange(len(fills[0]))
    for a in f[:k]:
        s = s.step(next(o for o in s.options() if o[:2] == a))
    return s, s.options(), {g[k] for g in fills if g[:k] == f[:k]}


def pick_loss(net, items, r):
    S, O, good = zip(*(sample(x, r) for x in items))
    opt = encode_options(S, O)
    lp = log_soft(net.options(S[0].b, encode(S), opt), opt[0], len(S))
    ok = torch.tensor([o[:2] in g for os, g in zip(O, good) for o in os])
    p = torch.zeros(len(S)).index_add(0, opt[0], lp.exp() * ok)
    return -(p.clamp_min(1e-9)).log().mean()


def auc(y, s):
    y, s = np.array(y), np.array(s)
    u = np.unique(s, return_inverse=True)[1]
    c = np.bincount(u)
    rank = (np.cumsum(c) - (c - 1) / 2)[u]
    p = y.sum()
    return (rank[y].sum() - p * (p + 1) / 2) / (p * (len(y) - p))


net = RouteNet()
steps = epochs * (len(data["train"]) // 96)
opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-3)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=steps + 1, pct_start=0.1)
print("parameters", sum(p.numel() for p in net.parameters()), "steps", steps, flush=True)
t0 = time.time()
for ep in range(epochs):
    rng.shuffle(data["train"])
    net.train()
    tot = []
    for k in range(len(data["train"]) // 96):
        a = pick_loss(net, data["train"][96 * k:96 * k + 96], rng)
        J = rng.sample(judged["train"], 64)
        b = nn.functional.binary_cross_entropy_with_logits(net.works(J[0][0].b, encode([s for s, _ in J])), torch.tensor([float(y) for _, y in J]))
        opt.zero_grad()
        (a + b).backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        opt.step()
        sched.step()
        tot.append((a.item(), b.item()))
        if ep == 0 and k == 20:
            print("20 steps", round(time.time() - t0, 1), "s", flush=True)
    net.eval()
    with torch.no_grad():
        r = random.Random(0)
        v = np.mean([pick_loss(net, data["val"][k:k + 96], r).item() for k in range(0, len(data["val"]), 96)])
        s = np.concatenate([net.works(judged["val"][0][0].b, encode([x for x, _ in judged["val"][k:k + 128]])).numpy() for k in range(0, len(judged["val"]), 128)])
    print(json.dumps(dict(epoch=ep + 1, train_pick=round(np.mean([x for x, _ in tot]), 4), train_judge=round(np.mean([x for _, x in tot]), 4),
                          val_pick=round(float(v), 4), val_auc=round(float(auc([y for _, y in judged["val"]], s)), 4), seconds=round(time.time() - t0))), flush=True)
    torch.save(net.state_dict(), out)
