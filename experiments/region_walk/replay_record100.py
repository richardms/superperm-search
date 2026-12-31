"""Exact dual filter and SAT replay of the record-100 timeout in #215.

This standalone experiment uses the unchanged regional SAT model. The LP's
floating solution is *not* used by the replay: all integer dual inequalities
are checked against independently enumerated cap-4 arcs before supplying the
bound. A completed SAT "none" is required for exclusion of novel strings.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import itertools
import json
from pathlib import Path
from unittest.mock import patch

import lagrange_sweep as sweep

ROOT = Path(__file__).resolve().parents[2]
CERT = ROOT / "data/region_bounds/record_100_1435627_dual.json"
LEDGER = ROOT / "data/region_walk/lagrange_sweeps.jsonl.gz"
RECORD = ROOT / "data/n7_5905_rebuilt_from_teodorescu_kernel.txt"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def weight(a, b):
    return next((k for k in range(1, len(a)) if a[k:] == b[:-k]), len(a))


def instance(cert, word, row):
    """Match the precise historical timeout, reconstruct its route and pieces."""
    require(row["status"] == "time" and row["run"] == "novel_5905_k100",
            "not the historical timeout")
    require(sha(json.dumps(row, sort_keys=True, separators=(",", ":"))) == cert["ledger_row_sha256"],
            "wrong ledger row")
    require(sha(word) == cert["parent_sha256"], "wrong parent")
    require(all(cert[k] == row[k] for k in ("run", "cycle", "start", "size", "seed", "target", "budget"))
            and cert["m"] == row["nodes"] and cert["start"] == sha(word)[:16],
            "wrong domain")
    alphabet = set("1234567")
    route = list(dict.fromkeys(word[i:i + 7] for i in range(len(word) - 6)
                               if set(word[i:i + 7]) == alphabet))
    require(len(word) == 5905 and len(route) == 5040
            and sweep.R.string_of(route) == word, "bad start route")
    free = sweep.region_of(cert["cycle"], cert["size"], sweep.R.neighbours(7), cert["seed"])
    require(len(free) == cert["size"] and sorted(free) == cert["region"], "wrong freed region")
    nodes = sweep.R.pieces(route, free)
    inner = sum(weight(a, b) for nd in nodes for a, b in zip(nd, nd[1:]))
    require(cert["target"] == 5905 and cert["m"] == len(nodes)
            and cert["budget"] == cert["target"] - 7 - inner, "wrong join budget")
    return route, free, nodes


def verify_dual(cert, nodes):
    """Return exact lower bound, room and reduced costs, with every cap-4 arc checked."""
    m = len(nodes)
    n = m + 1
    scale = cert["scale"]
    require(cert["cap"] == 4 and type(scale) is int and scale > 0, "wrong cap or scale")
    u, v = cert["row"], cert["col"]
    require(len(u) == len(v) == n and all(type(x) is int for x in u + v), "bad potentials")
    cuts = []
    for c in cert["cuts"]:
        members, mu = c["nodes"], c["multiplier"]
        s = set(members)
        require(0 < len(s) < n and len(s) == len(members)
                and all(type(i) is int and 0 <= i < n for i in s)
                and type(mu) is int and mu >= 0, "bad exit cut")
        cuts.append((s, mu))
    numerator = sum(u) + sum(v) + sum(mu for _, mu in cuts)
    require(numerator == cert["numerator"], "wrong dual numerator")
    room = scale * cert["budget"] - numerator
    require(0 <= room < scale, "not a tight filter for the record budget")
    weights, reduced = {}, {}
    for i, j in itertools.permutations(range(n), 2):
        w = 0 if m in (i, j) else weight(nodes[i][-1], nodes[j][0])
        if w > cert["cap"]:
            continue
        r = scale * w - u[i] - v[j] - sum(mu for s, mu in cuts if i in s and j not in s)
        require(r >= 0, f"dual inequality fails: {i}->{j}")
        weights[i, j] = w
        reduced[i, j] = r
    require(sum(r <= room for r in reduced.values()) == cert["retained"], "wrong retained count")
    return weights, dict(bound=numerator / scale, value=numerator, room=room, reduced=reduced,
                         proved=False, sets=len(cuts), steps=0)


def load_instance():
    cert = json.loads(CERT.read_text())
    with gzip.open(LEDGER, "rt") as f:
        rows = [r for r in map(json.loads, f)
                if (r["run"], r.get("cycle")) == (cert["run"], cert["cycle"])]
    require(len(rows) == 1, "missing or ambiguous timeout row")
    return cert, RECORD.read_text().split()[0], rows[0]


def replay(cert, word, row, seconds=120):
    route, free, nodes = instance(cert, word, row)
    weights, bound = verify_dual(cert, nodes)
    known = set(sweep.RL.published())
    require(len(known) == 98 and sha("\n".join(sorted(known))) == cert["known_sha256"],
            "published archive changed")
    require(cert["scale"] == sweep.N.L.SCALE, "solver scale differs")
    used = False

    def checked_bound(m, w_of, budget, sets, **kwargs):
        nonlocal used
        require(m == len(nodes) and w_of == weights and budget == cert["budget"],
                "SAT model differs from checked domain")
        used = True
        return bound

    # Scoped injection in this standalone process; the production solver and
    # its usual Lagrangian optimiser are unchanged.
    with patch.object(sweep.N.L, "bound", checked_bound):
        result = sweep.one(route, free, cert["target"], seconds, known=known, most=1)
    require(used and result["joins"] == cert["retained"], "checked filter was not used")
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seconds", type=float, default=120)
    args = ap.parse_args()
    require(args.seconds > 0, "positive time limit required")
    result = replay(*load_instance(), seconds=args.seconds)
    print(json.dumps(result, sort_keys=True))
    # A timeout or a discovered candidate is not an exclusion.
    return 0 if result["status"] == "none" and not result["found"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
