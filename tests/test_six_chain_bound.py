"""Regression checks for the six-chain result in issue #112."""
from experiments.six_chain_bound import bound, summary


def test_bound_can_stop_before_a_negative_row():
    assert bound([[1], [2], []], [1, -2, 1]) == [1, -1, 1]


def test_six_chain_paths():
    # The only hits have value 3, three full rows, and miss all 12 stranded classes.
    hits = (((3, "666", 12), 12),)
    assert summary() == {
        (4, 12, hits): 8,
        (2, 0, ()): 1,
    }
