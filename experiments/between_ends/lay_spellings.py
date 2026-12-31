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
OUT already are skipped.  CLASSES.jsonl: stored classes, one a line ("string"; with "route", its census reading, the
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


def spellings(route: str, strings) -> list:
    """The spellings of the route's main path that the strings and their reverses read as, other than the route and
    its mirror image, each once (a spelling and its mirror image count as one)."""
    k = LO.E.ident(route)
    out = []
    for s in strings:
        for t in (s, s[::-1]):
            got = LO.G.main_path_of(t)
            if not got or LO.E.ident(got[0]) != k:
                continue
            g = got[0]
            if g in (route, LO.mirror(route)) or g in out or LO.mirror(g) in out:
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
    L, delta, strip, codes = int(argv[4]), int(argv[5]), int(argv[6]), LO.join_codes(argv[7])
    cap, seconds, out = int(float(argv[8])), float(argv[9]), argv[10]
    starts = [json.loads(x) for x in open(src) if x.strip()]
    last = min(last, len(starts))
    want = {LO.E.ident(starts[i]["route"]): i for i in range(first, last)}
    strings = {}
    for x in open(classes):
        r = json.loads(x)
        if r.get("route") and LO.E.ident(r["route"]) in want:
            strings.setdefault(LO.E.ident(r["route"]), []).append(r["string"])
    done = set()
    if Path(out).exists():
        done = {json.loads(x)["start"] for x in open(out) if '"summary"' in x}
    with open(out, "a") as fh:
        for i in range(first, last):
            if i in done:
                continue
            route = starts[i]["route"]
            rows, summ = lay_spellings_start(route, strings.get(LO.E.ident(route), [starts[i]["string"]]), L, delta,
                                             codes, strip, cap, seconds, i)
            for row in rows:
                fh.write(json.dumps(row) + "\n")
            fh.write(json.dumps(summ) + "\n")
            fh.flush()
            print(i, summ["classes"], summ["others"], summ["extensions"], summ["by_loops"], summ["summary"],
                  summ["seconds"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
