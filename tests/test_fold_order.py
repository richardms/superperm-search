"""The solver's two random orders and the ring check of the loop map, without network weights (docs/fold_map.md)."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("numba")
src = Path(__file__).resolve().parents[1] / "experiments/fold_map/common.py"
spec = importlib.util.spec_from_file_location("fold_common", src)
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)

from superperm.forest import settle  # noqa: E402
from superperm.routes import from_marks  # noqa: E402

RECORD = from_marks("4666446666-6666466636666-666646646666-666646646666-6666366646666-6666446664")


def test_settle_order_repeats_the_standard_solver():
    for text, n in (("452355", 6), ("3532555", 6), ("45323555", 6), (RECORD, 7)):
        k = common.Kernel(text, n)
        for seed in range(3):
            assert common.solve(k, "settle", 50_000, seed) == settle(text, n, k.start, 50_000, seed)
    assert common.solve(k, None, 50_000, 0) != common.solve(k, "settle", 50_000, 0)


def test_cycle_with_disjoint_brought_sets():
    board = common.board(6)
    kernel = common.Kernel("452355", 6)
    parent = np.full(board.nr, -1)
    for q, hang in [(6, 98), (106, 40), (126, 42), (78, 24), (134, 54), (44, 110)]:
        assert not kernel.bad[q] and hang in board.members[q]
        rest = board.members[q][board.members[q] != hang]
        assert not kernel.on[rest].any() and (parent[rest] == -1).all()
        assert common.closes_cycle(parent, hang, rest) == (q == 44)
        if q != 44:
            parent[rest] = hang
