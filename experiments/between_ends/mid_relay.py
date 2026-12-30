"""A stretch of rows in the middle of a main path laid anew, the rows after it kept as a word (issue 287).

extend.py (issue 50) lays an end anew.  This lays a window of rows a .. b-1 anew (b - a at most WMAX rows): the rows
before the window are kept, a run of 1 to L new rows is laid from where they end, and the rows after the window
are laid again from wherever the new run ends, with the same row sizes and joins, so they may visit other
1-cycles.  The new run's value is that of the window (with the joins after rows a-1 .. b-1) plus DELTA, so that the
whole main path is worth DELTA more (DELTA 5: one letter shorter), and the join after the new run is any of JOINS.
Main paths that meet a 1-cycle twice are dropped; the others are counted once each (`extend.ident`) and decided
by the exact loop solver (`settle`, CAP nodes) and, if it stops at the cap, by the SAT finisher (SECONDS).

    python experiments/between_ends/mid_relay.py ROUTES.txt WMAX L DELTA JOINS CAP SECONDS OUT.jsonl

ROUTES.txt holds one main path a line.  OUT.jsonl gets one line per main path laid ("start", "route", "M",
"settle", and "sat" when the SAT finisher was asked) and one summary line per start.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sym_chains"))
if str(ROOT / "experiments" / "sat_finish") not in sys.path:   # appended: its folder must not shadow others
    sys.path.append(str(ROOT / "experiments" / "sat_finish"))
from extend import extensions, ident  # noqa: E402
from chains import join_codes  # noqa: E402
from superperm.routes import lay, parse, unparse  # noqa: E402


def relays(route: str, wmax: int, L: int, delta: int, codes) -> dict:
    """ident -> main path, for every window of at most wmax rows laid anew as above (the first spelling met)."""
    rows = parse(route)
    base = lay(route, 7).score
    found = {}
    for a in range(1, len(rows) - 1):
        for b in range(a + 1, min(len(rows), a + wmax + 1)):
            joins = [rows[i][1] for i in range(a - 1, b)]
            # A join costs five points per letter beyond three, including the joins into and out of the cut.
            v_cut = sum(d - 5 for d, _ in rows[a:b]) - sum(5 * max(0, len(j) - 3) for j in joins)
            prefix = [tuple(r) for r in rows[:a]]
            suffix = [tuple(r) for r in rows[b:]]
            ptext = unparse(prefix[:-1] + [(prefix[-1][0], "")])
            for jf in codes:
                for e in extensions(ptext, L, v_cut + delta + 5 * max(0, len(jf) - 3), codes):
                    er = parse(e)
                    er[-1] = (er[-1][0], "" if jf == "321" else jf)
                    new = unparse([tuple(r) for r in er] + suffix)
                    k = lay(new, 7)
                    if k is not None and k.score == base + delta:
                        found.setdefault(ident(new), new)
    return found


def decide(route: str, cap: int, seconds: float) -> dict:
    from satfin import finish            # PySAT, only when the loop solver stops at its cap
    from superperm.forest import settle
    r, loops, nodes = settle(route, 7, 0, cap)
    out = dict(settle=r)
    if r == "open":
        out["sat"] = finish(route, "full", seconds, "cadical195")["result"]
    return out


def main(argv):
    routes = [x.strip() for x in open(argv[0]) if x.strip()]
    wmax, L, delta, codes = int(argv[1]), int(argv[2]), int(argv[3]), join_codes(argv[4])
    cap, seconds = int(float(argv[5])), float(argv[6])
    with open(argv[7], "w") as fh:
        for i, route in enumerate(routes):
            t0 = time.time()
            found = relays(route, wmax, L, delta, codes)
            tally = {}
            for new in found.values():
                d = decide(new, cap, seconds)
                v = d["settle"] if d["settle"] != "open" else "sat_" + d["sat"]
                tally[v] = tally.get(v, 0) + 1
                fh.write(json.dumps(dict(start=i, route=new, M=len(lay(new, 7).cycles), **d)) + "\n")
            fh.write(json.dumps(dict(start=i, summary=tally, seconds=round(time.time() - t0, 1))) + "\n")
            fh.flush()
            print(i, tally, round(time.time() - t0, 1), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
