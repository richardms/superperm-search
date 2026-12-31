"""The ends of the other spelling of each main path laid anew, every new main path decided (issue 292).

`extend.py` and `lay_each.py` (issues 50, 289) lay the ends of one spelling of a main path: the route given and its
mirror image.  Read from the reversed string (`gather.main_path_of`), the same main path (the same `extend.ident`) is
often spelled otherwise, with other joins and rows near its ends; cut STRIP rows from those ends and other main
paths are laid back.  For each start (a route and the string it was read from): every other spelling of its main
path that the string or its reverse reads as; the extensions of those spellings laid as `extend.candidates` lays
them (STRIP rows cut at the right end, then at the left through the mirror image, every run of 1 to L rows whose
value is that of the rows cut plus DELTA laid back with the joins JOINS); each one is decided by `settle` (CAP
nodes) and, where that stops at its cap, by the SAT finisher (SECONDS), unless one with the same 1-cycles in order
(the key of `extend.candidates`) and the same eligible pure loops was laid already: the extensions of the route
given count as laid (`extend.candidates` and `lay_each.py` decide them).  Two spellings with the same 1-cycles in
order can allow other pure loops (a join of three letters passes through other permutations than a step inside a
row), and a dead verdict with fewer loops does not rule out more, so the key alone is not enough (Codex, issue 292).

    python experiments/between_ends/lay_other.py STARTS.jsonl FIRST LAST L DELTA STRIP JOINS CAP SECONDS OUT.jsonl \
        [--extra]

--extra decides only those that the key alone would skip (for starts laid first with the key alone).

STARTS.jsonl: one start a line ("route", "string"); starts FIRST .. LAST-1 are laid, and those whose summary line is
in OUT already are skipped, after validating the complete receipt blocks and --extra mode.  An interrupted or
inconsistent receipt is not appended to; preserve it and use a fresh file or a verified complete prefix.
OUT gets a line for each new main path laid that works or stays open (as `lay_each.py`)
and one summary line per start: "summary" (the verdicts), "others" (other spellings), "extensions" (main paths
decided), "by_loops" (of them, those decided only because their eligible loops differ from every one laid with
their key; each line of a main path says which, "why": "key" or "loops"), "extra", "seconds".
"""
from __future__ import annotations

import json
import sys
import time
from hashlib import blake2b
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sym_chains"))
for d in ("sat_finish", "gather_corpus"):     # appended: their folders must not shadow others
    if str(ROOT / "experiments" / d) not in sys.path:
        sys.path.append(str(ROOT / "experiments" / d))
from lay_each import completed_starts  # noqa: E402


def other_spellings(route: str, string: str) -> list:
    """The main paths that the string and its reverse read as, other than the route and its mirror image, with the
    route's `extend.ident` (other spellings of the same main path)."""
    import extend as E
    import gather as G
    from superperm.routes import mirror
    out = []
    for t in (string, string[::-1]):
        got = G.main_path_of(t)
        if got and got[0] not in (route, mirror(route)) and got[0] not in out and E.ident(got[0]) == E.ident(route):
            out.append(got[0])
    return out


def keyed(route: str, L: int, delta: int, codes, strip: int):
    """(extension, key) for every extension of a route, both ends, as `extend.candidates` lays them (the key: a digest
    of the 1-cycles in order)."""
    import extend as E
    from superperm.routes import mirror, parse, unparse
    for text in (route, mirror(route)):
        rows = parse(text)
        want = delta
        if strip:
            want += sum(d - 5 for d, j in rows[-strip:]) - sum(5 for d, j in rows[-strip - 1:-1] if len(j) == 4)
            rows = rows[:-strip]
            rows[-1] = (rows[-1][0], "")
            text = unparse(rows)
        yield from E.extensions(text, L, want, codes, True)


def loops_digest(route: str) -> bytes:
    """A digest of the pure loops a finish of the route may use: those with at most one 1-cycle on the main path,
    less the ones its joins rule out (`Laid.forbidden`)."""
    import numpy as np
    from superperm.kernel import tables
    from superperm.routes import lay
    k = lay(route, 7)
    on = np.zeros(720, bool)
    on[k.cycles] = True
    ok = on[tables(7).tc_cycles].sum(axis=1) <= 1
    ok[list(k.forbidden)] = False
    return blake2b(np.packbits(ok).tobytes(), digest_size=12).digest()


def lay_other_start(route: str, string: str, L: int, delta: int, codes, strip: int, cap: int, seconds: float,
                    i: int = 0, extra: bool = False):
    """-> (rows of the laid main paths decided that work or stay open, summary line) for one start."""
    from superperm.forest import settle
    from superperm.routes import lay, parse
    from satfin import finish            # PySAT, only when the loop solver stops at its cap
    t0 = time.time()
    others = other_spellings(route, string)
    head = {}                            # key -> the first extension with it (the route's own first)
    if others:
        for e, k in keyed(route, L, delta, codes, strip):
            head.setdefault(k, e)
    digests = {}                         # key -> eligible-loop digests laid (made when a second text comes)
    tally, rows, n, by_loops = {}, [], 0, 0
    for other in others:
        for e, k in keyed(other, L, delta, codes, strip):
            if k not in head:
                head[k] = e
                if extra:
                    continue
                why = "key"
            else:
                if e == head[k]:
                    continue
                if k not in digests:
                    digests[k] = {loops_digest(head[k])}
                d = loops_digest(e)
                if d in digests[k]:
                    continue
                digests[k].add(d)
                why = "loops"
            n += 1
            by_loops += why == "loops"
            r, loops, nodes = settle(e, 7, 0, cap)
            verdict, row = r, None
            if r == "open":
                f = finish(e, "full", seconds, "cadical195")
                verdict = "sat_" + f["result"]
                if f["result"] in ("works", "open"):
                    row = dict(start=i, route=e, settle=r, sat=f["result"], sat_seconds=f["seconds"])
                    if f["result"] == "works":
                        row.update(loops=f["loops"], string=f["string"])
            elif r == "works":
                row = dict(start=i, route=e, settle=r, loops=[int(x) for x in loops])
            tally[verdict] = tally.get(verdict, 0) + 1
            if row:
                row.update(M=len(lay(e, 7).cycles), rows=len(parse(e)), why=why)
                rows.append(row)
    return rows, dict(start=i, summary=tally, others=len(others), extensions=n, by_loops=by_loops, extra=extra,
                      seconds=round(time.time() - t0, 1))


def main(argv):
    extra = "--extra" in argv
    argv = [a for a in argv if a != "--extra"]
    src, first, last = argv[0], int(argv[1]), int(argv[2])
    L, delta, strip = int(argv[3]), int(argv[4]), int(argv[5])
    cap, seconds, out = int(float(argv[7])), float(argv[8]), argv[9]
    with open(src) as fh:
        starts = [json.loads(x) for x in fh if x.strip()]
    done = completed_starts(Path(out), extra=extra)
    from chains import join_codes
    codes = join_codes(argv[6])
    with open(out, "a") as fh:
        for i in range(first, min(last, len(starts))):
            if i in done:
                continue
            rows, summ = lay_other_start(starts[i]["route"], starts[i]["string"], L, delta, codes, strip, cap,
                                         seconds, i, extra)
            for row in rows:
                fh.write(json.dumps(row) + "\n")
            fh.write(json.dumps(summ) + "\n")
            fh.flush()
            print(i, summ["others"], summ["extensions"], summ["by_loops"], summ["summary"], summ["seconds"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
