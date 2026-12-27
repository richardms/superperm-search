"""The n=8 command line tools, without running an annealer."""
import os
import sys
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

PLANS = Path(__file__).resolve().parents[1] / "experiments" / "n8_plans"
sys.path.insert(0, str(PLANS))

from cut import load  # noqa: E402
from pm import read_sel  # noqa: E402


@pytest.mark.parametrize("name", ["pack_sel.json", "echols_sel.json"])
def test_read_selection(name, tmp_path):
    plan = PLANS / name
    expected = load(plan)
    assert read_sel(plan) == expected
    legacy = tmp_path / "plan.txt"
    legacy.write_text("# plan\n\n" + "".join(
        f"{''.join(map(str, start))} {length} # row\n" for start, length in expected.values()))
    assert read_sel(legacy) == expected


@pytest.mark.parametrize("reason", ["file", "deadline", "finished"])
def test_parent_wait(reason, tmp_path, monkeypatch):
    with patch.dict(os.environ):
        import run_plans

    process = Mock()
    process.is_alive.return_value = reason != "finished"
    clock = Mock()
    clock.time.side_effect = [1, 2]
    monkeypatch.setattr(run_plans, "time", clock)
    if reason == "file":
        (tmp_path / "STOP").touch()
    run_plans.wait_for_workers([process], 1.1, tmp_path)
    if reason == "finished":
        process.terminate.assert_not_called()
    else:
        process.terminate.assert_called_once_with()
    if reason == "deadline":
        clock.sleep.assert_called_once_with(pytest.approx(0.1))
    else:
        clock.sleep.assert_not_called()
    process.join.assert_called_once_with()


def test_no_price_for_unsolved_model(monkeypatch):
    pytest.importorskip("ortools")
    import price2

    # A tiny model and a zero time budget give no incumbent.
    monkeypatch.setattr(price2, "cyclic_words", lambda sel: ["01234567"])
    monkeypatch.setattr(price2, "openings", lambda word, wmin: [(2, word)])
    result = price2.price2({}, secs=0, word=True)
    assert result["J"] is None and "word" not in result and "len" not in result
