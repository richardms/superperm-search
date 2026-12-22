"""Fast cross-checks for the two C++ replays in docs/n7_restrictions."""
import subprocess

import pytest

from docs.n7_restrictions import check
from docs.n7_restrictions.check_peak_jobs import RECEIPT, check_peak_jobs


def test_dense_companion_prices():
    # Independently put the #3 witness into the certificate's orientation.
    marks = []
    start = check.START
    for n in map(int, "4666466646664666"):
        marks.extend(p for p, _ in check.row_from(start)[:n])
        start = check.jump(marks[-1], "321")
    assert start == check.START
    reverse = [p[0] + p[:0:-1] for p in reversed(marks)]
    key = min("".join(order[i:] + order[:i]).translate(str.maketrans(p, check.START))
              for order in (marks, reverse) for i, p in enumerate(order))
    ring = {check.canon(key[i:i+7]) for i in range(0, len(key), 7)}
    assert len(ring) == 88

    lines = (check.HERE / "ring_prices.txt").read_text(encoding="ascii").splitlines()
    assert len(lines) == 54
    for line in lines:
        rows, g, *prices = map(int, line.split())
        assert len(prices) == 721 and 0 <= min(prices) <= max(prices) <= 120000
    assert (rows, g) == (16, 8)
    price = dict(zip(check.LETTERS[:720], prices))
    assert {c for c, p in price.items() if not p} == ring

    def losses(size, cost):
        for support in check.supports(size).values():
            if len(support & ring) <= 1:
                values = [prices[-1] if c in ring else price[c] for c in support]
                yield 50000 * cost - sum(values) + min(values)

    assert min(losses(6, 6)) == 0
    complete = sorted(losses(5, 35))
    assert len(complete) == 220
    base = sum(prices) - 50000 * (859 - 88 - 16)
    assert base == -54483 and base + sum(complete[:7]) == 97024


def test_stage7_peak_ledger_and_short_chain():
    check.check_witnesses()
    check.check_stage7_peaks()


def test_extra_join_is_rejected(tmp_path):
    lines = RECEIPT.read_text(encoding="ascii").splitlines()
    first = next(i for i, s in enumerate(lines) if s and not s.startswith("#"))
    lines[first] += " 0"
    damaged = tmp_path / "extra_join.txt"
    damaged.write_text("\n".join(lines), encoding="ascii")
    with pytest.raises(ValueError, match="join partition"):
        check_peak_jobs(damaged)


def test_a_sample_is_never_a_full_replay(monkeypatch):
    sample = "seeds 3954 nodes 60413767\nsurvivors 0\nSAMPLE ONLY: five jobs checked\n"
    monkeypatch.setattr(subprocess, "check_output", lambda *a, **kw: sample)
    with pytest.raises(AssertionError):
        check.check_mixed_replay("peaks", peaks=True)
