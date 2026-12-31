"""Recheck the finite chain bound and literal windows of the #281 mirror control."""
import pytest

pytest.importorskip("numba")

from experiments.glue import mirror_segments as ms


def test_mirror_closed_segments_and_witnesses():
    ms.verify(ms.summary())
