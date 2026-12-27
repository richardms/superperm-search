"""The group-size test of experiments/wall/groups.py (issue 155)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "wall"))

import groups  # noqa: E402
from superperm.routes import lay  # noqa: E402

LONE_TWO = "666646664663[132]5[312]46664664666466646666"      # 33 rows, two lone loops
LONE_ONE = "666466646664[312]6[312]366466644666466646666"     # 34 rows, one lone loop
GROUP_29 = "64[312]6[312]46664664666466466646646664664666"     # 35 rows, a group of 29 and no lone loop


def test_no_known_working_main_path_of_5905_fails():
    rows = [json.loads(x) for x in open(ROOT / "data" / "never_hop" / "known_5905_paths.jsonl")]
    routes = [r["route"] for r in rows if "route" in r]
    assert len(routes) == 91
    for route in routes:
        sizes, lone = groups.groups(route)
        assert not groups.fails(route) and lone == 0 and len(sizes) == 1


@pytest.mark.parametrize("route, sizes, lone", [(LONE_TWO, [528, 6, 6], 2), (LONE_ONE, [529, 6], 1),
                                                (GROUP_29, [501, 29], 0)])
def test_examples(route, sizes, lone):
    assert groups.groups(route) == (sizes, lone)
    assert groups.fails(route)
    off = 720 - len(set(lay(route, 7, 0).cycles))
    assert sum(sizes) == off and off % 5 == 0


@pytest.mark.parametrize("route", [LONE_TWO, LONE_ONE, GROUP_29])
def test_the_sat_finisher_agrees(route):
    pytest.importorskip("pysat")
    sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))
    import satfin
    assert satfin.finish(route, "full", 60)["result"] == "dead"
