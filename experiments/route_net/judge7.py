"""Network trained at n=6 only, ranking every n=7 kernel of score 15 or 20.  usage: judge7.py NET.pt OUT.json"""
import json
import sys

from engine import *  # noqa: F403
from net import *  # noqa: F403

D = Path(__file__).resolve().parents[2] / "data/route_training_set"
Z = [r for r in R.read(D / "routes.jsonl.gz") if r["kind"] == "kernel" and r["n"] == 7 and r["score"] in (15, 20) and r["rows"] > 1]
net = RouteNet()
net.load_state_dict(torch.load(sys.argv[1]))
Z.sort(key=lambda r: r["id"])
hard = [r for r in Z if "fails_fast_test" not in r["source"]]
easy = [r for r in Z if "fails_fast_test" in r["source"]][::6]
out = []
for k in range(0, len(hard + easy), 64):
    part, S = (hard + easy)[k:k + 64], []
    for r in part:
        m = r["rows"]
        s = start(r["route"], m - 1, m, 7)
        S.append(s.step(next(o for o in s.options() if o[:2] == fill_of(r["route"], m - 1, m)[0])))
    with torch.no_grad():
        v = net.works(S[0].b, encode(S)).tolist()
    out += [[r["id"], r["score"], r["rows"], r["label"], r["source"], x] for r, x in zip(part, v)]
json.dump(out, open(sys.argv[2], "w"))


def auc(p, q):
    q = np.sort(q)
    return float(np.mean((np.searchsorted(q, p, "left") + np.searchsorted(q, p, "right")) / 2) / len(q))


get = lambda f: np.array([o[5] for o in out if f(o)])
live = get(lambda o: o[3] == "works" and o[1] == 15)
for name, f in (("score 15, fails the fast test", lambda o: o[1] == 15 and "fails_fast_test" in o[4]),
                ("score 15, passes the fast test", lambda o: o[1] == 15 and "passes_fast_test" in o[4]),
                ("score 15, passes, 62 to 74 rows like the working ones", lambda o: o[1] == 15 and "passes_fast_test" in o[4] and 62 <= o[2] <= 74),
                ("score 20, passes the fast test", lambda o: o[1] == 20 and "passes_fast_test" in o[4]),
                ("score 20, leaves only 5 out", lambda o: "leaves5" in o[4])):
    q = get(f)
    print(f"{len(live)} working against {len(q)} dead ({name}): AUC {auc(live, q):.3f}; dead ones above the median working route: {int((q > np.median(live)).sum())}")
