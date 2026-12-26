"""Every stored n=7 main path with a finish by whole loops, checked again, one line per different set of 1-cycles.
usage: collect.py DATA_DIR OUT.jsonl      DATA_DIR: the repository's data folder (or that of another branch)
A path counts when stored loops rebuild a string with every permutation, or `settle` finds such loops."""
import lzma

from common import *  # noqa: F403
from superperm.forest import settle

SKIP = "chain_parts", "sym_chains", "tsp_chain"
found = collections.defaultdict(dict)
for p in sorted(Path(sys.argv[1]).rglob("*.jsonl*")):
    if set(SKIP) & set(p.parts) or p.parent.name == "route_training_set":
        continue
    with (gzip.open if p.suffix == ".gz" else lzma.open if p.suffix == ".xz" else open)(p, "rt") as f:
        for d in map(json.loads, f):
            r = d.get("route") if isinstance(d, dict) else None
            if not isinstance(r, str):
                continue
            loops = d["loops"] if isinstance(d.get("loops"), list) else (d["finishes"] or [None])[0] if isinstance(d.get("finishes"), list) else None
            if loops or "works" in (d.get("result"), d.get("answer")):
                found[r].setdefault(p.parent.name + "/" + p.name, loops)
for d in lines(Path(sys.argv[1]) / "route_training_set/routes.jsonl.gz"):
    if d["n"] == 7 and d["label"] == "works":
        found[d["route"]].setdefault("route_training_set/routes.jsonl.gz", None)
M, W = renamings(), np.random.default_rng(0).integers(1, 2 ** 62, 720)
best = {}
for r, src in found.items():
    k = R.lay(r, 7)
    if k is None or not (any(isinstance(x, list) and x and isinstance(x[0], int) and R.build_string(r, x, 7) for x in src.values()) or settle(r, 7, cap=300_000)[0] == "works"):
        print("not confirmed", r, list(src))
        continue
    key = int(W[M[:, k.cycles]].sum(1).min())
    d = dict(route=r, value=value(r), rows=len(k.rows), cycles=len(k.cycles), sources=sorted(src))
    if key in best:
        d["sources"] = sorted(set(d["sources"]) | set(best[key]["sources"]))
        d = {**min(d, best[key], key=lambda a: (a["rows"], a["route"])), "sources": d["sources"]}
    best[key] = d
with open(sys.argv[2], "w") as f:
    for d in sorted(best.values(), key=lambda a: (a["value"], a["rows"], a["route"])):
        f.write(json.dumps(d) + "\n")
print(len(found), "texts,", len(best), "different;", sorted(collections.Counter(d["value"] for d in best.values()).items()))
