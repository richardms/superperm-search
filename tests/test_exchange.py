"""The quick version of docs/n7_restrictions/exchange_check.py, the checks behind
docs/n7_restrictions/exchange.md. Run the script itself for the full version."""
import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "docs" / "n7_restrictions" / "exchange_check.py"


@pytest.fixture(scope="module")
def check():
    spec = importlib.util.spec_from_file_location("exchange_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_charge_is_a_window_distance(check):
    check.check_distance(20_000)


def test_windows_inside_joins_slides_and_twins(check):
    _, four = check.check_catalogue()
    assert sum(1 for windows in four.values() if windows) == 15
    check.check_slides()
    check.check_twins()


def test_moves_on_random_orders(check):
    stat = check.check_random(seed=5, trees=2, moves=40, twin_trees=1, main_twin_trees=1)
    assert stat["exchange, plain, length same"] > 0
    assert stat["twin merge, length same"] + stat["twin merge, length shorter"] == 3
    # The twin step at the start, at the end and across the ends of the main path, each with
    # either end of the other row step marked. In four of the six the dummy is a removed arc.
    on_main = "twin merge on the main path, length "
    assert stat[on_main + "same"] + stat[on_main + "shorter"] == 6
    assert stat[on_main + "shorter"] >= 4


def test_no_exchange_shortens_a_known_string(check):
    stat = check.check_known(full=False)
    assert stat["strings"] >= 173 and stat["exchanges"] >= 122
    assert stat["exchanges giving a shorter string"] == 0


def test_counts_quoted_from_the_report_tables(check):
    found = check.check_tables()
    assert len(found["removed"]) == 3 and len(found["short"]) == 7
    assert [len(found[k]) for k in ("main_up", "comp_up", "comp_down", "neither")] == [9, 85, 85, 559]
    # all-complete cases: the only spare windows that can point to a complete piece, with the
    # largest number of pure loops for each
    assert {k: v[-1][0] for k, v in found["allowed"].items()} == {
        (0, "231"): 3, (1, "four"): 3, (2, "middle of the five"): 1}
