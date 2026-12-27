"""Tables from the runs of retrain.py.  usage: report.py RUNS.jsonl [RUNS.jsonl ...]
AUC among main paths of equal row count, kind of centre and middle three rows."""
from common import *  # noqa: F403

NAMES = {0: "66[4321]66", 1: "666", 2: "other four-letter centres", 3: "other centres", 4: "5,905 family"}
lab = mirror_labels()
for p in sys.argv[1:]:
    for r in lines(p):
        T, y = [t[0] for t in r["test"]], np.array([t[1] for t in r["test"]])
        V = {"n=6 only": 2, "retrained": 3, "plain": 4}
        V = {k: np.array([t[i] for t in r["test"]]) for k, i in V.items()}
        V["few with <=2"], V["least choice"] = (np.array([counts(t)[i] for t in T], float) for i in (3, 2))
        cell = [(len(R.parse(t)),) + ((lab[t]["pairs"], core(t, 3)) if r["fold"] < 4 else ()) for t in T]
        if r["fold"] == 4:
            cell = [0] * len(T)
        fam = np.array([core(t, 5) for t in T])
        paired = {c for c, a in zip(cell, y) if not a}                # families of the working routes that enter the AUC
        live = {f for f, c, a in zip(fam, cell, y) if a and c in paired}
        res = {k: auc_within(y, v, cell) for k, v in V.items()}
        a, text = res["retrained"], [f"{k} {v[0]:.3f}" for k, v in res.items()]
        print(f"{NAMES[r['fold']]}, seed {r['seed']}: {a[1]} live in {len(live)} families, {a[2]} dead: " + ", ".join(text), flush=True)
