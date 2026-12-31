"""Reproduce the #283 paired-end candidate sets and static checks."""
from experiments.between_ends.price_gap_paired import read_summary, verify


def test_price_gap_paired():
    results = verify(read_summary())
    assert len(results[5906]) == 4 and len(results[5907]) == 1258
