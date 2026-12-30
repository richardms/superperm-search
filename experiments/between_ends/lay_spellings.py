"""Every spelling of each main path among its stored classes, its ends laid anew, every new main path decided
(issue 299, after Codex's review of the issue).

`lay_other.py` (issue 292) lays the other spellings that one start's string and its reverse read as.  A main path is
often held by several stored classes, and each of them, read either way (`gather.main_path_of`), can spell it
otherwise: other joins and rows near its ends.  For each start (a route): every spelling with the route's
`extend.ident` that a class of CLASSES or its reverse reads as, other than the route and its mirror image (and a
spelling once with its mirror image); then as `lay_other.py`: the extensions of each laid as `extend.candidates` lays
them, and each one decided (`settle` with CAP nodes, the SAT finisher with SECONDS where that stops at its cap) unless
one with the same 1-cycles in order and the same eligible pure loops was laid already; the route's own extensions
count as laid (`lay_each.py` decides them).

    python experiments/between_ends/lay_spellings.py STARTS.jsonl CLASSES.jsonl FIRST LAST L DELTA STRIP JOINS CAP \
        SECONDS OUT.jsonl

STARTS.jsonl: one start a line ("route", "string"); starts FIRST .. LAST-1 are laid, and those whose summary line is in
OUT already are skipped, after validating the complete receipt blocks.  A torn or inconsistent receipt is
not appended to; preserve it and use a fresh file or a verified complete prefix.  Keep separate output files for
different class inventories and search parameters.  CLASSES.jsonl: stored classes, one a line ("string"; with "route", its census reading, the
lines whose reading has no start's `extend.ident` are passed over).  OUT gets the lines of `lay_other.py`, with
"classes" (the classes of the start's main path) and "read_seconds" (to read them) in each summary line.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lay_other as LO  # noqa: E402
from lay_each import completed_starts  # noqa: E402


def spellings(route: str, strings) -> list:
    """The spellings of the route's main path that the strings and their reverses read as, other than the route and
    its mirror image, each once (a spelling and its mirror image count as one)."""
    import extend as E
    import gather as G
    from superperm.routes import mirror
    k = E.ident(route)
    out = []
    for s in strings:
        for t in (s, s[::-1]):
            got = G.main_path_of(t)
            if not got or E.ident(got[0]) != k:
                continue
            g = got[0]
            if g in (route, mirror(route)) or g in out or mirror(g) in out:
                continue
            out.append(g)
    return out


def lay_spellings_start(route: str, strings, L: int, delta: int, codes, strip: int, cap: int, seconds: float,
                        i: int = 0):
    """-> (rows, summary line) for one start: `lay_other.lay_other_start` with the spellings of all its classes."""
    t0 = time.time()
    sp = spellings(route, strings)
    read = round(time.time() - t0, 1)
    keep = LO.other_spellings
    LO.other_spellings = lambda r, s: sp
    try:
        rows, summ = LO.lay_other_start(route, "", L, delta, codes, strip, cap, seconds, i, False)
    finally:
        LO.other_spellings = keep
    summ.update(classes=len(strings), read_seconds=read)
    return rows, summ


def main(argv):
    src, classes, first, last = argv[0], argv[1], int(argv[2]), int(argv[3])
    L, delta, strip = int(argv[4]), int(argv[5]), int(argv[6])
    cap, seconds, out = int(float(argv[8])), float(argv[9]), argv[10]
    done = completed_starts(Path(out), extra=False, spellings=True)
    import extend as E
    from chains import join_codes
    codes = join_codes(argv[7])
    with open(src) as fh:
        starts = [json.loads(x) for x in fh if x.strip()]
    last = min(last, len(starts))
    want = {E.ident(starts[i]["route"]): i for i in range(first, last)}
    strings = {}
    with open(classes) as fh:
        for x in fh:
            r = json.loads(x)
            if r.get("route") and E.ident(r["route"]) in want:
                strings.setdefault(E.ident(r["route"]), []).append(r["string"])
    with open(out, "a") as fh:
        for i in range(first, last):
            if i in done:
                continue
            route = starts[i]["route"]
            rows, summ = lay_spellings_start(route, strings.get(E.ident(route), [starts[i]["string"]]), L, delta,
                                             codes, strip, cap, seconds, i)
            for row in rows:
                fh.write(json.dumps(row) + "\n")
            fh.write(json.dumps(summ) + "\n")
            fh.flush()
            print(i, summ["classes"], summ["others"], summ["extensions"], summ["by_loops"], summ["summary"],
                  summ["seconds"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
