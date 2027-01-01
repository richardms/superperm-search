"""Fill gaps with the unchanged network, the habit table and random rows. Writes the first ten fills of each, no verdicts.

usage: fill.py GAPS.jsonl|old|old_long OUT.jsonl PART PARTS [METHOD,METHOD...]   (habit_4096 = habit with a beam of 4,096)

`old` takes the 73 gaps of docs/route_net.md (`val_ends`, 4 to 15 rows) as a control,
`old_long` 40 of its fixed gaps of 16 to 31 rows. Moves, beam and habit table are
those of experiments/route_net. Times are for the search alone, one thread. `truth` gives, for the rows that were cut
out, the total log-probability and how often the right row came first."""
import collections
import json
import random
import sys
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/route_net"))
from engine import *  # noqa: F403,E402
from net import *  # noqa: F403,E402

torch.set_num_threads(1)
D = ROOT / "data/route_training_set"
count = collections.Counter()
routes = {r["id"]: r for r in R.read(D / "routes.jsonl.gz")}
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


def load(seed):
    net = RouteNet()
    net.load_state_dict(torch.load(ROOT / f"data/route_net/n6_s{seed}.pt"))
    return scorer(net.eval())


LEVELS, PER = {"old": (3, 4), "old_long": (5,)}, {"old": 24, "old_long": 40}


def gaps(source):
    if not source.startswith("old"):
        return [json.loads(x) for x in open(source)]
    got = collections.defaultdict(list)                # the choice of experiments/route_net/evaluate.py
    for g in R.read(D / "route_gaps.jsonl.gz"):
        if routes[g["route"]]["n"] == 7 and g["split"] == "val_ends" and g["level"] in LEVELS[source]:
            got[g["level"], g["to"] == len(R.parse(g["text"]))].append(g)
    return [dict(text=g["text"], **{"from": g["from"], "to": g["to"]}, level=k[0], open_end=k[1], family="old",
                 answers=g["answers"]) for k in sorted(got) for g in random.Random(7).sample(got[k], min(PER[source], len(got[k])))
            if source == "old" or not k[1]]


if __name__ == "__main__":
    source, out, part, parts = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    nets = {"net0": load(0), "net1": load(1)}
    fns = {"random": uniform, "habit": habit, **nets}
    names = (sys.argv[5] if len(sys.argv) > 5 else "random,habit,net0,net1,habit_512,habit_2048,habit_8192").split(",")
    methods = [(m, fns[m.split("_")[0]], int((m + "_32").split("_")[1])) for m in names]
    todo = list(enumerate(gaps(source)))[part::parts]
    for fn in nets.values():                          # first call builds the tables
        beam(start(todo[0][1]["text"], todo[0][1]["from"], todo[0][1]["to"], 7), fn, 2)
    with open(out, "w") as f:
        for number, g in todo:
            text, i, j = g["text"], g["from"], g["to"]
            s0 = start(text, i, j, 7)
            rec = dict(gap=number, **{k: v for k, v in g.items() if k != "answers"}, methods={}, truth={})
            for name, fn, width in methods:
                noise = np.random.default_rng(zlib.crc32(text.encode()) + i) if name == "random" else None
                t0 = time.perf_counter()
                done = [text_of(text, i, j, s) for s in beam(s0, fn, width, noise)]
                ms = 1000 * (time.perf_counter() - t0)
                rec["methods"][name] = dict(ms=round(ms, 1), finished=len(done), fills=done[:10],
                                            original=done.index(text) if text in done else -1)
            for name, fn in (("habit", habit), *nets.items()):
                s, total, first = s0, 0.0, 0
                for step in fill_of(text, i, j):
                    opts = s.options()
                    lp, q = fn([(s, opts)])[0], next(q for q, o in enumerate(opts) if o[:2] == step)
                    total, first, s = total + float(lp[q]), first + int(lp[q] >= lp.max()), s.step(opts[q])
                rec["truth"][name] = dict(log_prob=round(total, 3), first=first, steps=j - i)
            f.write(json.dumps(rec) + "\n")
            f.flush()
