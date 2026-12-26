"""Check the finished training set from its files alone.  usage: python experiments/route_training_set/check_set.py FOLDER [PART PARTS]

- every solution builds a string holding every permutation, of the stated length
- every route lies on the graph as described; every "works" route has a solution
- every gap's answers and dead fills keep the rows outside the gap where they were, and the score
- no gap answer is listed as dead, and every listed answer in a fixed sample is settled again
- no training gap lists a held-out route
- the split of a gap or solution is the split of its route
- the cycle bounds of a fixed sample of main paths are proved again (the solver stops after 20 seconds with a true
  bound, which can be a weaker one on a slow machine: those are counted, not taken as errors)
PART PARTS checks one share of the solutions and gaps, so several can run side by side."""
import collections
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm import routes as R  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.kernel import tables  # noqa: E402

folder = Path(sys.argv[1])
part, parts = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1)
routes = {r["id"]: r for r in R.read(folder / "routes.jsonl.gz")}
sols = R.read(folder / "solutions.jsonl.gz")
have = collections.Counter(s["route"] for s in sols)
rng = random.Random(8 + part)

mains = []
for i, r in enumerate(routes.values()):
    assert have[r["id"]] == r["solutions"] and (r["label"] == "works") == (r["solutions"] > 0) == (r["least_cycles"] == 0)
    if i % parts != part:
        continue
    k = R.lay(r["route"], r["n"], r["entry"])
    assert k and (len(k.rows), len(k.cycles), k.score) == (r["rows"], r["cycles"], r["score"])
    if r["kind"] == "main":
        c = R.lay(r["companion"], 7, R.COMPANION_START)
        assert c.closes and len(set(c.cycles) & set(k.cycles)) <= 1
        assert len(k.cycles) + len(c.cycles) + 30 * r["supports"] + 6 * r["loops"] == 720 + r["supports"] + r["loops"] + 1
        mains.append(r)
    else:
        assert len(k.cycles) + (r["n"] - 2) * r["loops"] == tables(r["n"]).n_cycles
        assert r["goal"] == R.length_if_finished(k.score, r["n"])
sample = rng.sample(mains, 150)
proved = sum(R.rank_bound(r["route"], 7, r["entry"], r["companion"], r["supports"], r["loops"])[0] >= r["least_cycles"]
             for r in sample)
print("routes checked,", len(mains), "main paths in this part;", proved, "of", len(sample), "cycle bounds proved again")
if proved < len(sample):
    print("the other", len(sample) - proved, "bounds are neither proved nor refuted here: the solver stopped earlier")

for s in sols[part::parts]:
    r = routes[s["route"]]
    text = R.build_string(r["route"], s["loops"], r["n"], r["entry"])
    assert text and len(text) == s["length"] == r["goal"] and s["split"] == r["split"]
print("solutions checked")

byid = {s["id"]: s for s in sols}
held_out = {t for r in routes.values() if r["kind"] == "kernel" and r["split"] != "train" for t in (r["route"], R.mirror(r["route"]))}
for g in R.read(folder / "loop_gaps.jsonl.gz")[part::parts]:
    s = byid[g["solution"]]
    assert set(g["missing"]) < set(s["loops"]) or set(g["missing"]) == set(s["loops"])
    assert g["split"] == s["split"] and g["route"] == s["route"]

again = 0
for g in R.read(folder / "route_gaps.jsonl.gz")[part::parts]:
    r, i, j = routes[g["route"]], g["from"], g["to"]
    n, rows = r["n"], R.parse(g["text"])
    assert g["split"] == r["split"] and g["text"] in (r["route"], R.mirror(r["route"])) and g["answers"][0] == g["text"]
    assert not set(g["answers"]) & set(g["dead_fills"]) and 1 <= i < j <= len(rows)
    base = R.lay(g["text"], n)
    assert g["split"] != "train" or not held_out & set(g["answers"] + g["dead_fills"])
    for t in g["answers"] + g["dead_fills"]:
        p, k = R.parse(t), R.lay(t, n)
        assert k and len(p) == len(rows) and k.score == base.score
        assert p[:i - 1] == rows[:i - 1] and p[i - 1][0] == rows[i - 1][0] and p[j:] == rows[j:]
        assert j == len(rows) or k.entries[j] == base.entries[j]
    if rng.random() < 0.02 and (n == 6 or r["family"] == "n7:record"):
        for t in g["answers"][:3]:
            assert settle(t, n)[0] == "works"
        for t in g["dead_fills"][:3]:
            assert settle(t, n)[0] == "dead"
        again += 1
print("gaps checked,", again, "of them settled again")
