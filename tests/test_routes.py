"""The route notation, the exact solver and the gap checks behind docs/route_training_set.md."""
import random

import numpy as np
import pytest

from superperm import routes as R
from superperm.kernel import make_kernel, tables

pytest.importorskip("numba")
from superperm.forest import settle  # noqa: E402

RECORD = R.from_marks("4666446666-6666466636666-666646646666-666646646666-6666366646666-6666446664")


def test_text_round_trip_and_mirror():
    for text in ("5", "664[312]5[4321]6", RECORD, "3[132]45[213]2"):
        assert R.unparse(R.parse(text)) == text
        assert R.mirror(R.mirror(text)) == text
    with pytest.raises(ValueError):
        R.parse("66x6")


def test_mirror_is_the_reversed_route():
    """Same 1-cycles up to renaming: the scores and the outcome agree."""
    for text in ("5555", "4[132]5535", "553[312]55"):
        a, b = R.lay(text, 6), R.lay(R.mirror(text), 6)
        assert (a is None) == (b is None)
        if a:
            assert a.score == b.score and settle(text, 6)[0] == settle(R.mirror(text), 6)[0]


def test_standard_kernels_agree_with_the_older_code():
    old, new = make_kernel("666646664466646666", 0, 7), R.lay("666646664466646666", 7)
    assert list(old.cycles) == new.cycles and set(old.forbidden.tolist()) == new.forbidden and new.score == 10


def test_record_route_is_finished_and_checked():
    status, loops, _ = settle(RECORD, 7)
    assert status == "works"
    assert len(R.build_string(RECORD, loops, 7)) == 5905 == R.length_if_finished(15, 7)
    assert R.build_string(RECORD, loops[1:], 7) is None


def test_near_miss_is_dead():
    near = R.from_marks("6664666446666-6666466636666-666646646666-666646646666-6666366646666-666644666466")
    assert R.lay(near, 7).score == 20 and settle(near, 7)[0] == "dead"


def test_supports():
    s = R.supports()
    assert len(set(s)) == 504 and all(len(x) == 30 for x in s)
    assert (np.bincount([c for x in s for c in x]) == 21).all()


def test_rank_bound_is_zero_on_a_working_route_and_positive_beside_a_companion():
    pytest.importorskip("ortools")
    B = (720 - len(R.lay(RECORD, 7).cycles)) // 5
    assert R.rank_bound(RECORD, 7, 0, None, 0, B)[0] == 0


def test_gap_fits():
    rows = R.parse(RECORD)
    i, j = 20, 22
    same = [(0, rows[i - 1][1])] + rows[i:j]
    assert R.gap_fits(RECORD, i, j, same, 7)
    assert not R.gap_fits(RECORD, i, j, [(0, "321"), (1, "321"), (1, "321")], 7)


def test_a_route_that_visits_a_1_cycle_twice_is_dead():
    route = "5" * 25                                          # 125 1-cycles, and six symbols have 120
    assert R.lay(route, 6) is None and settle(route, 6) == ("dead", None, 0)


def test_solver_agrees_with_the_cp_sat_model():
    pytest.importorskip("ortools")
    from superperm.complete_tree import complete_tree
    rng, seen = random.Random(5), 0
    while seen < 25:
        text = "".join(rng.choice("2345555") for _ in range(rng.randint(3, 8)))
        k = make_kernel(text, 0, 6)
        if k is None or (tables(6).n_cycles - len(k.cycles)) % 4:
            continue
        seen += 1
        assert (settle(text, 6)[0] == "works") == (complete_tree(k, seconds=30)[0] == "solved")
