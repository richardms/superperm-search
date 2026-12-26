"""Shared by the works-or-dead tests at n=7: states of whole routes (any join), simple counts, AUC, labels and families."""
import collections
import gzip
import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/route_net")]
from engine import R, State, board  # noqa: E402

MIRROR = ROOT / "data/mirror_finish"
FILES = ["verdicts.jsonl.gz", "verdicts_other_joins.jsonl.gz", "verdicts_second_pass.jsonl.gz", "verdicts_later_passes.jsonl.gz",
         "verdicts_one_and_three_3cycles.jsonl", "verdicts_one_and_three_3cycles_later_orders.jsonl.gz"]


def whole(text, n=7):
    """the state after the last row, as `judge.whole` in experiments/route_net gives it, but for every join"""
    b, k, s = board(n), R.lay(text, n), State()
    ends = []
    for e, row in zip(k.entries, k.rows):
        for _ in row:
            x = b.back[e]
            ends.append(x)
            e = b.w2[x]
    s.b, s.x, s.target, s.after = b, ends[-1], -1, set()
    s.used, s.part = {c for row in k.rows for c in row}, {b.tc[x] for x in ends}
    s.rows, s.need, s.recent, s.done = 0, 0, [tuple(r) for r in k.rows[-3:]], []
    return s


def counts(text, n=7):
    """usable loops; mean and least number of usable loops through a 1-cycle still to be covered; minus those with two or fewer"""
    b, k = board(n), R.lay(text, n)
    on = np.zeros(b.nr, bool)
    on[k.cycles] = True
    ok = on[b.members].sum(1) <= 1
    ok[list(k.forbidden)] = False
    c = ok[b.at].sum(1)[~on]
    return ok.sum(), c.mean(), c.min(), -(c <= 2).sum()


def value(text):
    k = R.lay(text, 7)
    return len(k.cycles) - 5 * len(k.rows) - 5 * sum(len(j) - 3 for _, j in R.parse(text) if j)


def lines(path):
    with (gzip.open(path, "rt") if str(path).endswith("gz") else open(path)) as f:
        return [json.loads(x) for x in f]


def mirror_labels():
    """route -> value, rows, label for finishes in mirror pairs with two symbols barred ("dead": every pair of symbols
    searched to the end; "open": some pair hit the step limit), number of pairs, and most steps used on a pair"""
    best, order = {}, {"works": 2, "dead": 1, "open": 0}
    for f in FILES:
        for d in lines(MIRROR / f):
            k = d["route"], tuple(sorted(d["never_hop"]))
            if k not in best or order[d["result"]] > order[best[k][0]]:
                best[k] = d["result"], d.get("steps", 0)
    by = collections.defaultdict(dict)
    for (r, bars), v in best.items():
        by[r][bars] = v
    out = {}
    for r, cases in by.items():
        two = [v for bars, v in cases.items() if len(bars) == 2]
        if two:
            got = {v[0] for v in two}
            out[r] = dict(route=r, value=value(r), rows=len(R.parse(r)), pairs=len(two), steps=max(v[1] for v in two),
                          label="works" if "works" in got else "open" if "open" in got else "dead")
    return out


def renamings():
    """10,080 x 720: every renaming of the symbols, with and without reversal, as a map of 1-cycles"""
    b = board(7)
    P = np.array(list(itertools.permutations(range(7))), np.int8)
    rep = np.zeros((720, 7), np.int8)
    for p, c in zip(P, [b.cyc[R.perm_id("".join(str(x + 1) for x in p), 7)] for p in P]):
        rep[c] = p

    def code(Q):
        i = (Q == 6).argmax(-1)[..., None]
        return np.take_along_axis(Q, (i + 1 + np.arange(6)) % 7, -1).astype(np.int64) @ 7 ** np.arange(6)
    look = np.full(7 ** 6, -1, np.int32)
    look[code(rep)] = np.arange(720)
    return np.concatenate([look[code(P[:, rep])], look[code(P[:, rep[:, ::-1]])]])


def auc(live, dead):
    q, p = np.sort(dead), np.asarray(live)
    return float(np.mean((np.searchsorted(q, p, "left") + np.searchsorted(q, p, "right")) / 2) / len(q))


def auc_within(y, s, cell):
    """AUC over pairs of the same cell only -> (auc, live routes that have a dead partner, dead ones)"""
    y, s = np.asarray(y, bool), np.asarray(s, float)
    tot = w = nl = nd = 0
    by = collections.defaultdict(list)
    for i, c in enumerate(cell):
        by[c].append(i)
    for i in by.values():
        i = np.array(i)
        p, q = s[i][y[i]], s[i][~y[i]]
        if len(p) and len(q):
            tot, w, nl, nd = tot + auc(p, q) * len(p), w + len(p), nl + len(p), nd + len(q)
    return (tot / w if w else float("nan")), nl, nd


def core(text, k):
    """the middle k (or k+1) rows with their joins, in the smaller reading direction"""
    r = R.parse(text)
    k += (len(r) - k) % 2
    i = (len(r) - k) // 2
    q = r[i:i + k]
    s = R.unparse(q[:-1] + [(q[-1][0], "")])
    return min(s, R.mirror(s))


FOLDS = {"66[4321]66": 0, "666": 1}


def fold(text):
    """families kept apart by their middle: 0 = 66[4321]66, 1 = 666, 2 = other four-letter centres, 3 = the rest"""
    c = core(text, 3)
    return FOLDS.get(c, 2 if any(len(j) == 4 for _, j in R.parse(c)) else 3)


def shape(text):
    """what a plain model may look at: simple counts, row count, shares of row lengths and joins"""
    r = R.parse(text)
    joins = ["321", "4321", "312", "132", "213"]
    return [*counts(text), len(r), *(sum(d == q for d, _ in r) / len(r) for q in (3, 4, 5, 6)), *(sum(j == q for _, j in r) for q in joins)]
