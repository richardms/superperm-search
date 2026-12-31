"""A narrow whole-loop test for #261: preserve the 334-class middle, M <= 345.

Run from the repository with Python 3, numpy and numba. This is not a test
of general strings or of paths with a changed middle or boundary row.
"""
from __future__ import annotations

import itertools
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.forest import settle  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import lay, parse, unparse  # noqa: E402

MIDDLE = ("6666[4321]6666466636666[4321]666646646666[4321]"
          "666646646666[4321]6666366646666[4321]66664")
JOINS = tuple("".join(p) for p in itertools.permutations("123") if p != tuple("123"))
CAP = 100_000


def candidates(m):
    """All oriented route texts with this exact contiguous middle and M=m."""

    core = parse(MIDDLE)
    assert (sum(d for d, _ in core), len(core),
            sum(max(0, len(j) - 3) for _, j in core)) == (334, 59, 5)
    if m not in (335, 340, 345):
        raise ValueError("this experiment only enumerates M=335,340,345")
    # V >= 15: M - 5*(59 + 5 + added rows + added join excess) >= 15.
    max_rows = (m - 15) // 5 - 64
    for r in range(1, max_rows + 1):
        for ds in itertools.product(range(1, 7), repeat=r):
            if sum(ds) != m - 334:
                continue
            # At M <= 345 any feasible r uses the entire allowance:
            # no added join can have weight > 3. Identity 123 would
            # revisit the same 1-cycle and cannot occur in a simple path.
            assert r == max_rows
            for split in range(r + 1):
                for js in itertools.product(JOINS, repeat=r):
                    left = list(zip(ds[:split], js[:split]))
                    right = list(ds[split:])
                    middle = core[:]
                    last = []
                    if right:
                        middle[-1] = (middle[-1][0], js[split])
                        last = list(zip(right, (*js[split + 1:], "")))
                    yield unparse(left + middle + last)


def first_test(k):
    """Necessary whole-loop cover, deliberately ignoring forbidden edges."""

    t = tables(7)
    on = np.zeros(t.n_cycles, dtype=bool)
    on[k.cycles] = True
    allowed = on[t.tc_cycles].sum(axis=1) <= 1
    covered = np.zeros(t.n_cycles, dtype=bool)
    covered[t.tc_cycles[allowed].flatten()] = True
    return bool(covered[~on].all())


def run(m):
    result, verdicts = Counter(), []
    routes = list(candidates(m))
    assert len(routes) == len(set(routes))
    for text in routes:
        result["listed"] += 1
        k = lay(text, 7, 0)
        if k is None:
            result["crossing"] += 1
            continue
        assert len(k.cycles) == m and k.score == 15
        if not first_test(k):
            result["first_test_dead"] += 1
            continue
        result["first_test_pass"] += 1
        status, loops, nodes = settle(text, 7, 0, CAP)
        result[status] += 1
        verdicts.append(dict(route=text, status=status, nodes=nodes, loops=loops))
    return dict(M=m, counts=dict(result), verdicts=verdicts)


if __name__ == "__main__":
    print(json.dumps([run(m) for m in (335, 340, 345)], indent=2))
