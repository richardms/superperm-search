"""Soft loops (issue 53): log det weights on the loops of a main path, tested on the known main paths of 5,905."""
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "soft_loops"))

import numpy as np  # noqa: E402
import softloops  # noqa: E402

DATA = ROOT / "data" / "soft_loops" / "known_5905.jsonl"


def first_known():
    return json.loads((ROOT / "data" / "cross_finish" / "every_finish_5905.jsonl").open().readline())


def test_weights_stay_in_bounds_and_sum_to_the_loops_of_a_finish():
    r = first_known()
    use, x, cov = softloops.soft(r["route"], iters=50)
    assert len(use) == len(x) == 188
    assert x.min() >= 0 and x.max() <= 1 and abs(x.sum() - 330 / 5) < 1e-6
    assert len(cov) == 330


def test_projection_is_the_nearest_point_with_weights_in_bounds_and_the_right_sum():
    rng = np.random.default_rng(7)
    for _ in range(200):
        n = int(rng.integers(1, 40))
        y, total = rng.normal(0, 2, n), float(rng.random() * n)
        x = softloops.project(y, total)
        assert x.min() >= 0 and x.max() <= 1 and abs(x.sum() - total) < 1e-9
        for _ in range(3):                      # nearest point of a convex set: no other point makes an acute angle
            z = softloops.project(rng.normal(0, 2, n), total)
            assert (y - x) @ (z - x) <= 1e-9 * (1 + np.abs(y).sum())
    assert np.allclose(softloops.project(np.array([0.2, 0.9, 3.0]), 1.5), [0.0, 0.5, 1.0])


def test_auc_counts_ties_as_one_half():
    assert softloops.auc(np.array([1.0, 2.0, 3.0]), np.array([False, False, True])) == 1.0
    assert softloops.auc(np.array([1.0, 1.0]), np.array([True, False])) == 0.5


def test_first_known_main_path():
    r = first_known()
    s = softloops.score(r["route"], r["finishes"])
    assert s["auc"]["soft"] > s["auc"]["rare"] > s["auc"]["free"]
    assert s["first_finish"]["usual"] == ("works", 2451)
    assert s["first_finish"]["soft"][0] == "works" and s["first_finish"]["soft"][1] > 20 * 2451


def test_stored_results():
    rows = [json.loads(x) for x in DATA.open()]
    assert len(rows) == 91
    assert all(x["auc"]["soft"] > x["auc"]["rare"] for x in rows)
    assert all(v[0] == "works" for x in rows for v in x["first_finish"].values())
    assert all(set(x["first_finish"]) == {"usual", "soft", "rare"} for x in rows)
    fast = {k: sum(x["first_finish"][k][1] < 10_000 for x in rows) for k in ("usual", "soft", "rare")}
    assert fast == dict(usual=91, soft=0, rare=0)


def test_stored_random_orders():
    rows = [json.loads(x) for x in (DATA.parent / "random_orders.jsonl").open()]
    known = [json.loads(x)["route"] for x in DATA.open()]
    assert [x["route"] for x in rows] == known and [x["index"] for x in rows] == list(range(91))
    assert all(len(x["random"]) == 50 and all(v[0] == "works" for v in x["random"]) for x in rows)
    per = [sum(s < 10_000 for _, s in x["random"]) for x in rows]
    assert sum(per) == 1097 and min(per) == 3 and max(per) == 19
    first = rows[0]
    assert [tuple(v) for v in first["random"][:2]] == softloops.random_orders(first["route"], 0, 2)
