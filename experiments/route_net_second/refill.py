"""Cut 16 to 31 rows out of a known 5,905 main path and fill them again at the value that another length needs.

usage: refill.py FAMILY.json OUT.jsonl SEED SECONDS

Jobs are drawn at random: family, path, gap, one row more or less or the same number, and a target. A main path of value
K with a whole 3-cycles and h loops with a hole gives T = K - a - 6h and a string of 5,908 - T/5 letters, so T = 20 is
5,904 and T = 15 (the control, one job in three) is 5,905. Each job is filled by the network (beam 32, its two training
runs in turn) and by the habit table with the beam that takes about as long (4,096). Of every different finished main
path it counts the 1-cycles no loop can take (stranded); without 3-cycles and holes one is enough to kill it. Up to 25
paths that pass go to the exact check, in the order of the beam. Known main paths are counted apart."""
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fill as F  # noqa: E402
from finish import T as TAB, finish, parts  # noqa: E402

R, np = F.R, F.np
TARGETS = {(20, "old"): [20, 21, 22], (20, "second"): [20, 21, 22, 23, 26, 27, 28],
           (15, "old"): [15, 16, 17], (15, "second"): [21, 22, 23, 24]}
TOP = 25


def stranded(text):
    k = R.lay(text, 7)
    if k is None:
        return None
    on = np.zeros(TAB.n_cycles, bool)
    on[k.cycles] = True
    ok = on[TAB.tc_cycles].sum(1) <= 1
    ok[np.unique(TAB.tc[np.array(sorted(set(parts.exits_of(k))))])] = False
    on[TAB.tc_cycles[ok].ravel()] = True
    return int((~on).sum())


def ways(left):
    """(3-cycles, holes) that lower the value by `left`"""
    return [(left - 6 * h, h) for h in range(left // 6 + 1)]


if __name__ == "__main__":
    rng, limit, t_start = random.Random(int(sys.argv[3])), float(sys.argv[4]), time.time()
    paths = {"second": [x["route"] for x in json.load(open(sys.argv[1]))],
             "old": [r["route"] for r in F.routes.values() if r["n"] == 7 and r["label"] == "works" and r["score"] == 15]}
    known = {min(t, R.mirror(t)) for p in paths.values() for t in p}
    nets = [F.load(0), F.load(1)]
    with open(sys.argv[2], "w") as f:
        number = 0
        while time.time() - t_start < limit:
            number += 1
            fam, goal = rng.choice(["old", "second"]), 15 if number % 3 == 0 else 20
            text = rng.choice(paths[fam])
            text = rng.choice([text, R.mirror(text)])
            K, n = rng.choice(TARGETS[goal, fam]), len(R.parse(text))
            size = rng.randint(16, min(31, n - 2))
            i = rng.choice([n - size, rng.randint(1, n - size - 1)])      # half of the gaps reach the end
            s0 = F.start(text, i, i + size, 7)
            value = R.lay(text, 7).score
            more = rng.choice([-1, 0, 1])
            s0.rows += more
            s0.need += K - value
            rec = dict(family=fam, goal=goal, value=K, text=text, **{"from": i, "to": i + size}, more_rows=more, open_end=s0.target < 0, methods={})
            for name, fn, width in ((f"net{number % 2}", nets[number % 2], 32), ("habit_4096", F.habit, 4096)):
                t0 = time.perf_counter()
                done = [F.text_of(text, i, i + size, s) for s in F.beam(s0, fn, width)]
                ms = 1000 * (time.perf_counter() - t0)
                done = list(dict.fromkeys(min(t, R.mirror(t)) for t in done))
                fresh = [t for t in done if t not in known]
                plain = (K - goal, 0) == (0, 0)
                lost = {t: stranded(t) for t in fresh}
                room = max(30 * a + 5 * h for a, h in ways(K - goal))
                good = [t for t in fresh if lost[t] is not None and lost[t] <= (0 if plain else room)]
                t0, got = time.perf_counter(), {}
                for t in good[:TOP]:
                    res = [finish(t, a, h, 10) for a, h in ways(K - goal)]
                    v = [r["result"] for r in res]
                    got[t] = dict(verdict="works" if "works" in v else "open" if "open" in v else "dead", stranded=lost[t],
                                  string=next((r["string"] for r in res if "string" in r), None))
                rec["methods"]["net" if name != "habit_4096" else name] = dict(
                    ms=round(ms), finished=len(done), known=len(done) - len(fresh), passed=len(good), checked=got,
                    least_stranded=min((x for x in lost.values() if x is not None), default=None),
                    check_ms=round(1000 * (time.perf_counter() - t0)), fresh=fresh[:200])
            f.write(json.dumps(rec) + "\n")
            f.flush()
