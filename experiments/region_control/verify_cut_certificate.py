"""Solver-independent integer dual check for the Egan regions in issue #206.

The dummy closes an arbitrary Hamiltonian path. Every proper nonempty set
has at least one outgoing arc; its nonnegative multiplier is therefore
earned by every tour. Row and column potentials are earned once each.
This is a lower bound for the fixed-fragment domain, not a global bound.
"""
from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def require(ok, why):
    if not ok:
        raise ValueError(why)


def canonical(s):
    def ren(w):
        labels = {}
        return "".join(labels.setdefault(c, str(len(labels) + 1)) for c in w)

    return min(ren(s), ren(s[::-1]))


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def weight(a, b):
    return next((i for i in range(1, len(a)) if a[i:] == b[:-i]), len(a))


def verify(cert, family):
    """Return (join-budget, scaled lower bound, scale, checked arc count)."""
    alphabet = set("1234567")
    keys = sorted({canonical(w) for w in family}, key=digest)
    require(len(keys) == 83, "wrong family")
    a, b = cert["a"], cert["b"]
    require(type(a) is int and type(b) is int and 0 <= a < 83 and 0 <= b < 83 and a != b,
            "bad pair")
    require(digest(keys[a])[:16] == cert["a_sha"] and digest(keys[b])[:16] == cert["b_sha"],
            "wrong parent")
    word = keys[a]
    route = list(dict.fromkeys(word[i:i + 7] for i in range(len(word) - 6)
                               if set(word[i:i + 7]) == alphabet))
    require(len(word) == 5906 and len(route) == 5040, "bad parent")
    free = set(cert["region"])
    require(len(free) == len(cert["region"]) and all(len(s) == 7 and set(s) == alphabet
                                                    and s[0] == "1" for s in free), "bad region")
    nodes = []
    prev_free = True
    for p in route:
        i = p.index("1")
        is_free = p[i:] + p[:i] in free
        if is_free or prev_free:
            nodes.append([p])
        else:
            nodes[-1].append(p)
        prev_free = is_free
    m = len(nodes)
    inner = sum(weight(p, q) for nd in nodes for p, q in zip(nd, nd[1:]))
    budget = cert["target"] - 7 - inner
    require(type(cert["target"]) is int and budget == cert["budget"] and m == cert["m"], "bad domain")
    require(cert["cap"] == 7, "not an all-weight certificate")
    scale = cert["scale"]
    row, col = cert["row"], cert["col"]
    require(type(scale) is int and scale > 0 and len(row) == len(col) == m + 1
            and all(type(x) is int for x in row + col), "bad potentials")
    cuts = []
    for cut in cert["cuts"]:
        members, mu = cut["nodes"], cut["multiplier"]
        S = set(members)
        require(len(S) == len(members) and 0 < len(S) < m + 1
                and all(type(i) is int and 0 <= i <= m for i in S)
                and type(mu) is int and mu >= 0, "bad cut")
        cuts.append((S, mu))
    total = sum(row) + sum(col) + sum(mu for _, mu in cuts)
    require(total == cert["numerator"] and total > scale * budget, "bound does not exclude target")
    arcs = 0
    for i, j in itertools.permutations(range(m + 1), 2):
        w = 0 if m in (i, j) else weight(nodes[i][-1], nodes[j][0])
        used = row[i] + col[j] + sum(mu for S, mu in cuts if i in S and j not in S)
        require(used <= scale * w, f"dual inequality fails: {i}->{j}")
        arcs += 1
    return budget, total, scale, arcs


def main():
    family = (ROOT / "data/known/egan_7_5906_all83.txt").read_text().split()
    for name in ("egan_33_78_dual.json", "egan_4_78_dual.json"):
        cert = json.loads((ROOT / "data/region_bounds" / name).read_text())
        budget, bound, scale, arcs = verify(cert, family)
        print(f"{name}: EXACT: {bound}/{scale} > {budget}; {arcs} real/dummy arcs checked (all weights)")


if __name__ == "__main__":
    main()
