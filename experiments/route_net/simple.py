"""Do simple counts separate working from dead routes as well as the network?  usage: simple.py J7.json
Counts: usable loops (not used in part, at most one 1-cycle of the route); mean and least number of usable loops
through a 1-cycle still to be covered; 1-cycles with two or fewer."""
import json
import sys

from engine import *  # noqa: F403

D = Path(__file__).resolve().parents[2] / "data/route_training_set"
routes = {r["id"]: r for r in R.read(D / "routes.jsonl.gz") if r["kind"] == "kernel"}


def counts(r):
    b, k = board(r["n"]), R.lay(r["route"], r["n"])
    on = np.zeros(b.nr, bool)
    on[k.cycles] = True
    ok = on[b.members].sum(1) <= 1
    ok[list(k.forbidden)] = False
    c = ok[b.at].sum(1)[~on]
    return ok.sum(), c.mean(), c.min(), -(c <= 2).sum()


def auc(y, s):
    q, p = np.sort(s[~y]), s[y]
    return float(np.mean((np.searchsorted(q, p, "left") + np.searchsorted(q, p, "right")) / 2) / len(q))


def show(name, Z, net=None):
    y, F = np.array([r["label"] == "works" for r in Z]), np.array([counts(r) for r in Z], float)
    print(name, len(Z), "usable loops %.3f, mean choice %.3f, least choice %.3f, few with <=2 choices %.3f" % tuple(auc(y, F[:, i]) for i in range(4)),
          "" if net is None else "net %.3f" % auc(y, np.array(net)), flush=True)


show("n=6 test", [r for r in routes.values() if r["n"] == 6 and r["split"] == "test"])
J = [o for o in json.load(open(sys.argv[1])) if o[1] == 15 and "fails_fast_test" not in o[4]]
J = [o for i, o in enumerate(J) if o[3] == "works" or i % 8 == 0]
show("n=7 score 15, working against passes the fast test", [routes[o[0]] for o in J], [o[5] for o in J])
