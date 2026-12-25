"""Known main paths changed in one place, and two whole 3-cycles beside a main path (issue 112)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "chain_parts"))

import one_change  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402


def first_known():
    return [json.loads(x)["route"] for x in open(one_change.KNOWN) if '"route"' in x][0]


def test_text_and_rows_round_trip():
    t = first_known()
    assert one_change.text_of(one_change.rows_of(t)) == t
    assert len(one_change.JOINS) == 28 and len(set(one_change.JOINS)) == 28


def test_insertions_try_all_joins_at_both_ends():
    # A palindromic source can hide a missing end after mirror deduplication.
    inserted = {s for kind, s in one_change.changes("46") if kind == "in"}
    for d in one_change.ROWS:
        for j in one_change.JOINS:
            join = "" if j == "321" else f"[{j}]"
            assert d + join + "46" in inserted
            assert "46" + join + d in inserted


def test_one_change_on_the_first_known_main_path():
    t = first_known()
    good, counts = one_change.neighbours([t])
    assert counts == {"tried": {"row": 210, "out": 70, "join": 1863, "in": 7952}, "texts": 7783, "main_paths": 103,
                      "by_value": {8: 25, 9: 12, 10: 28, 11: 16, 12: 1, 13: 6, 14: 7, 15: 3, 16: 4, 17: 1}}
    for g in good:
        k = lay(g["route"], 7, 0)
        assert k is not None and int(k.score) == g["value"] and len(k.rows) == g["rows"]
        assert g["route"] == min(g["route"], mirror(g["route"])) and g["route"] not in (t, mirror(t))


def test_two_3cycles_beside_the_neighbour_of_value_17():
    good, counts = one_change.neighbours([first_known()])
    (g,) = [x for x in good if x["value"] == 17]
    tot, lines = one_change.two_cycles(g["route"])
    assert tot == {"pairs": 536, "fail the first test": 536} and lines == []
