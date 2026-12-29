"""The record's middle alone with both ends laid anew (issue 267; Codex's M 365 question on issue 261).

Each known working main path of 5,905 that is spelled with the record's middle (`record_middle.py`) has both ends cut
off, which leaves the same bare middle for every one.  Then every left end of up to L rows (laid through the mirror
image) and every right end of up to L rows, either of them possibly empty, whose values add up to what was cut plus
DELTA (0 keeps 5,905 letters, -5 gives 5,906), that lays without meeting a 1-cycle twice, and each main path is
settled exactly.  So at DELTA 0 and joins of three letters, L = 6 decides every string of 5,905 that holds the middle
with ends of up to 6 rows each, whole 2-cycles as loops: M 365 needs six rows more than the middle in all.

usage: bare_middle.py L DELTA JOINS CAP PROCS OUT.jsonl
  JOINS, CAP and PROCS as in extend.py; OUT and the last line of the output as in two_ends.py (`known`: one of the
  known main paths of 5,905)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extend as E  # noqa: E402
import record_middle as RM  # noqa: E402
from extend import extensions, ident, join_codes, mirror  # noqa: E402
from two_ends import cut, search  # noqa: E402


def oriented(route: str) -> str:
    """The route in the published direction (the middle reads as in record_middle.MIDDLE)."""
    for text in (route, mirror(route)):
        if RM.split(RM.tokens(text)):
            return text
    raise ValueError(route)


def bare(route: str):
    """(the bare middle through the mirror image, the value of the two ends cut off)."""
    text = oriented(route)
    left, right = RM.split(RM.tokens(text))
    core, vr = cut(text, RM.rows(right))
    core_m, vl = cut(mirror(core), RM.rows(left))
    return core_m, vr + vl


def candidates(cores, L, delta, codes, count):
    """No left end, then no right end, then neither, then both ends of at least one row; each main path once for the
    1-cycles it visits in order.  The middle reads the same from its other end but for one row (a 4), so a main path
    and its mirror image can both be laid."""
    seen, seen_m = set(), set()
    for core_m, total in cores:
        total += delta
        base = mirror(core_m)
        for e, key in extensions(base, L, total, codes, True):          # no left end
            if key not in seen:
                seen.add(key)
                count["extensions"] += 1
                yield e
        for e, key in extensions(core_m, L, total, codes, True):        # no right end (through the mirror)
            if key not in seen_m:
                seen_m.add(key)
                count["extensions"] += 1
                yield e
        if total == 0:                                                   # neither
            count["extensions"] += 1
            yield base
        for d1 in range(total - L, L + 1):
            for left in extensions(core_m, L, d1, codes):
                t = mirror(left)
                for e, key in extensions(t, L, total - d1, codes, True):
                    if key not in seen:
                        seen.add(key)
                        count["extensions"] += 1
                        yield e


def cores_of(routes):
    used = [r for r in routes if any(RM.split(RM.tokens(x)) for x in (r, mirror(r)))]
    assert len({ident(r) for r in used}) == len({ident(r) for r in routes})  # the other spellings say the same
    return used, sorted(set(map(bare, used)))


if __name__ == "__main__":
    L, delta, spec = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    cap, procs, out = int(float(sys.argv[4])), int(sys.argv[5]), sys.argv[6]
    codes = join_codes(spec)
    routes = E.known_routes(5905)
    used, cores = cores_of(routes)
    print(len(routes), "main paths,", len(used), "spelled with the middle,", len(cores), "bare middles:", cores,
          flush=True)
    known = {ident(r) for r in routes}
    count = {"extensions": 0}
    res, distinct, new, sec = search(candidates(cores, L, delta, codes, count), cap, procs, out, known)
    print(len(routes), "main paths,", count["extensions"], "extensions,", res, "| distinct that work or stay open:",
          distinct, "| of them not among the given ones:", new, f"| {sec:.0f}s")
