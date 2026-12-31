"""Verify #224's four stored dual certificates using only the Python stdlib.

No optimiser, SAT solver, NumPy, or regeneration of multipliers is needed.
The checked domain is the specified parent, fixed pieces, target 5904,
and maximum inter-piece join weight 4.
"""
from __future__ import annotations

import hashlib
import itertools
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "data/region_walk/disconnected_75_pilot.jsonl"
DATA = ROOT / "data/region_bounds"
SCALE = 1 << 20


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def weight(a, b):
    return next((k for k in range(1, 7) if a[k:] == b[:-k]), 7)


def cycle(p):
    i = p.index("1")
    return p[i:] + p[:i]


def parent_route(word):
    perms = {"".join(p) for p in itertools.permutations("1234567")}
    route = list(dict.fromkeys(word[i:i + 7] for i in range(len(word) - 6)
                               if word[i:i + 7] in perms))
    require(len(word) == 5905 and set(route) == perms, "bad parent coverage")
    require(route[0] + "".join(b[-weight(a, b):] for a, b in zip(route, route[1:])) == word,
            "parent does not spell its first-occurrence route")
    return route


def pieces(route, free):
    out = []
    keep = []
    for p in route:
        if cycle(p) in free:
            if keep:
                out.append(keep)
                keep = []
            out.append([p])
        else:
            keep.append(p)
    if keep:
        out.append(keep)
    return out


def verify(word, ledger, cert):
    require(sha(word) == ledger["parent"] == cert["parent"], "parent identity")
    require(ledger["target"] == 5904 and ledger["cap"] == 4
            and ledger["forbidden"] == 0 and ledger["status"] == "none"
            and not ledger["found"] and ledger["by"] == "lagrange" and ledger["proved"] is True,
            "not a completed bound-only row")
    route = parent_route(word)
    left, right = set(ledger["left"]), set(ledger["right"])
    require(len(left) == len(right) == len(ledger["left"]) == len(ledger["right"]) == 75
            and not left & right and (left | right) <= {cycle(p) for p in route},
            "invalid free cycles")
    free = left | right
    require(sha("\n".join(sorted(free))) == cert["region_sha"], "region identity")
    nodes = pieces(route, free)
    m = len(nodes)
    budget = 5904 - 7 - sum(weight(a, b) for nd in nodes for a, b in zip(nd, nd[1:]))
    require(m == ledger["nodes"] == cert["m"] and budget == ledger["budget"] == cert["budget"],
            "wrong fragment budget")
    require(cert["scale"] == SCALE, "wrong scale")
    u, v = cert["row"], cert["col"]
    require(len(u) == len(v) == m + 1 and all(type(x) is int for x in u + v),
            "invalid potentials")
    members = defaultdict(list)
    numerator = sum(u) + sum(v)
    for cut in cert["cuts"]:
        s, mu = set(cut["nodes"]), cut["multiplier"]
        require(len(s) == len(cut["nodes"]) and 0 < len(s) < m + 1
                and all(type(i) is int and 0 <= i <= m for i in s)
                and type(mu) is int and mu >= 0, "invalid cut or multiplier")
        numerator += mu
        for i in s:
            members[i].append((s, mu))
    require(numerator == cert["numerator"] and numerator / SCALE == ledger["bound"],
            "wrong bound numerator")
    require(numerator > SCALE * budget, "bound does not exceed budget")

    # Every possible allowed inter-piece join, plus zero-cost dummy ends.
    # Every Hamiltonian tour selects each row and column exactly once and
    # exits each proper nonempty cut at least once. Summing the inequalities
    # yields a lower bound of numerator/SCALE on the join cost.
    arcs = 0
    for i, j in itertools.permutations(range(m + 1), 2):
        w = 0 if m in (i, j) else weight(nodes[i][-1], nodes[j][0])
        if w > 4:
            continue
        require(u[i] + v[j] + sum(mu for s, mu in members[i] if j not in s) <= SCALE * w,
                f"dual inequality fails: {i}->{j}")
        arcs += 1
    return dict(nodes=m, arcs=arcs, cuts=len(cert["cuts"]), numerator=numerator,
                budget=budget, margin=numerator - SCALE * budget)


def load():
    word = (DATA / "disconnected_75_parent.txt").read_text().strip()
    rows = [json.loads(line) for line in LEDGER.read_text().splitlines()]
    require(len(rows) == 4, "expected four rows")
    certs = [json.loads((DATA / f"disconnected_75_dual_{i}.json").read_text()) for i in range(4)]
    require([c["case"] for c in certs] == list(range(4)), "certificate indices")
    return word, rows, certs


def main():
    word, rows, certs = load()
    for row, cert in zip(rows, certs):
        print(json.dumps(dict(case=cert["case"], **verify(word, row, cert)), sort_keys=True))
    print("Four exact regional exclusions verified; no global claim.")


if __name__ == "__main__":
    main()
