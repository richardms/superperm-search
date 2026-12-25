"""Known main paths changed in one place, and two whole 3-cycles beside any main path (issue 112).

    python experiments/chain_parts/one_change.py list OUT_PREFIX [PATHS.jsonl]
    python experiments/chain_parts/one_change.py two IN.jsonl OUT.jsonl CAP SAT_SECONDS

list    every text one change away from a main path of PATHS (default: the 91 known main paths of 5,905 in
        data/never_hop/known_5905_paths.jsonl): a row made longer or shorter (3, 4, 5, 6), a row taken out, a row
        put in (with any join after it), a join changed (five three-letter joins, 23 four-letter joins).  The texts
        that are main paths (no 1-cycle walked twice) are written to OUT_PREFIX_v{value}.jsonl, one of a text and
        its mirror image; the given main paths themselves are left out.
two     every main path of IN with TWO whole 3-cycles, each sharing one 1-cycle with the path or tied on by loops
        only, not meeting each other; any finish (the search of `settle` up to CAP steps, then the SAT finisher).
        T = value - 2.  Only the cases that pass the first test are written.

What a value is good for: 15 with loops only, 16 with one 3-cycle (`chain_verdicts.py one touch|float 66666`),
17 with two (`two`) are all T = 15, a string of 5,905.
"""
from __future__ import annotations

import collections
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import beside  # noqa: E402
import parts  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

ROWS = "3456"
JOINS = ["321", "213", "132", "312", "231"] + ["".join(p) for p in itertools.permutations("1234")
                                               if "".join(p) != "1234"]
KNOWN = ROOT / "data" / "never_hop" / "known_5905_paths.jsonl"


def rows_of(text: str) -> list[tuple[str, str]]:
    return [(d, j or "321") for d, j in re.findall(r"(\d)(?:\[(\d+)\])?", text)]


def text_of(rows) -> str:
    out = ""
    for i, (d, j) in enumerate(rows):
        out += d
        if i < len(rows) - 1 and j != "321":
            out += "[" + j + "]"
    return out


def changes(text: str):
    """(kind, text) for every text one change away; kinds: row, out, join, in"""
    rows = rows_of(text)
    n = len(rows)
    for i in range(n):
        d, j = rows[i]
        for d2 in ROWS:
            if d2 != d:
                yield "row", text_of(rows[:i] + [(d2, j)] + rows[i + 1:])
        yield "out", text_of(rows[:i] + rows[i + 1:])
        if i < n - 1:
            for j2 in JOINS:
                if j2 != j:
                    yield "join", text_of(rows[:i] + [(d, j2)] + rows[i + 1:])
    for i in range(n + 1):
        for d2 in ROWS:
            for j2 in JOINS if 0 < i < n else ["321"]:
                yield "in", text_of(rows[:i] + [(d2, j2)] + rows[i:])     # the new row, then its join
            if i == n:
                for j2 in JOINS[1:]:                                       # a new last row after another join
                    yield "in", text_of(rows[:-1] + [(rows[-1][0], j2), (d2, "321")])


def neighbours(texts) -> tuple[list[dict], dict]:
    """the main paths one change away from the texts: ([route, rows, value, change, source], counts)"""
    given = set(texts) | {mirror(t) for t in texts}
    seen: dict[str, dict | None] = {}
    tried = collections.Counter()
    for t in texts:
        for kind, tx in changes(t):
            tried[kind] += 1
            if tx in given:
                continue
            c = min(tx, mirror(tx))
            if c in seen:
                continue
            k = lay(tx, 7, 0)
            seen[c] = None if k is None else dict(route=c, rows=len(k.rows), value=int(k.score), change=kind,
                                                  source=t)
    good = [v for v in seen.values() if v]
    return good, dict(tried=dict(tried), texts=len(seen), main_paths=len(good),
                      by_value=dict(sorted(collections.Counter(v["value"] for v in good).items())))


def two_cycles(route: str, cap: float = 1000, sat: float = 30.0):
    """-> (counts, [lines of the pairs of 3-cycles that pass the first test])"""
    CH = parts.Chains("66666")
    kM = lay(route, 7, 0)
    cand = sorted(set(parts.touching(kM, CH).tolist()) | set(parts.floating(kM, CH).tolist()))
    M = CH.mask[cand].astype(np.int32)
    ov = M @ M.T
    tot = collections.Counter()
    lines = []
    for a in range(len(cand)):
        for b in range(a + 1, len(cand)):
            if ov[a, b]:
                continue
            tot["pairs"] += 1
            ia, ib = CH.items[cand[a]], CH.items[cand[b]]
            pr = beside.problem([kM, ia[2], ib[2]])
            if pr is None:
                tot["fail the first test"] += 1
                continue
            hm, use, on = pr
            res, chosen, tool, steps = parts.decide(hm, on, cap, sat)
            tot[res] += 1
            line = dict(route=route, rows=len(kM.rows), value=int(kM.score), chain="66666", T=int(kM.score) - 2,
                        starts=[int(ia[2].start), int(ib[2].start)], result=res, tool=tool, steps=steps)
            if res == "works":
                loops = sorted(int(use[o]) for o in chosen)
                w = parts.build(route, [ia[2], ib[2]], loops, 7, 0)
                line.update(loop_list=loops, length=len(w) if w else None, string=w)
            lines.append(line)
    return dict(tot), lines


def main(a):
    if a[1] == "list":
        src = a[3] if len(a) > 3 else KNOWN
        texts = [json.loads(x)["route"] for x in open(src) if '"route"' in x]
        good, counts = neighbours(texts)
        for v in good:
            with open(f"{a[2]}_v{v['value']}.jsonl", "a") as fh:
                fh.write(json.dumps(v) + "\n")
        print(json.dumps(counts))
    elif a[1] == "two":
        tot = collections.Counter()
        with open(a[3], "a", buffering=1) as fh:
            for x in open(a[2]):
                c, lines = two_cycles(json.loads(x)["route"], float(a[4]), float(a[5]))
                tot.update(c)
                tot["main paths"] += 1
                for line in lines:
                    if line["result"] == "works":
                        print("WORKS", line["route"], line["starts"], line.get("length"), flush=True)
                    fh.write(json.dumps(line) + "\n")
        print("done", dict(tot))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
