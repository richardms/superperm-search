"""The loop map on the second 5,905 family with the closed pieces in place, and the stored results against the note."""
import gzip
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/fold_second"
sys.path.insert(0, str(ROOT))

spec = importlib.util.spec_from_file_location("fold_second_placed", ROOT / "experiments/fold_second/placed.py")
placed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(placed)

from common import Kernel, solve as solve_plain  # noqa: E402
from superperm.routes import from_marks  # noqa: E402

MapNet, plain_map = placed.net.MapNet, placed.net.loop_map
RECORD = from_marks("4666446666-6666466636666-666646646666-666646646666-6666366646666-6666446664")


def rows(name):
    with gzip.open(DATA / f"{name}.jsonl.gz", "rt") as f:
        return [json.loads(line) for line in f]


def net():
    m = MapNet()
    m.load_state_dict(torch.load(ROOT / "data/fold_map/loop_map_n6.pt"))
    return m.eval()


def test_without_pieces_nothing_changes():
    a, b, m = Kernel(RECORD, 7), placed.Placed(RECORD), net()
    assert (a.bad == b.bad).all() and a.need == b.need
    for order in (None, "settle"):
        assert solve_plain(a, order, 50_000) == placed.solve(b, order, 50_000)
    for passes in (1, 4):
        x, y = plain_map(m, a, passes), placed.loop_map(m, b, passes)
        assert np.allclose(x, y, atol=1e-4)
        assert solve_plain(a, x, 50_000) == placed.solve(b, y, 50_000)


def test_known_finishes_and_perfect_order():
    cases, m = rows("cases"), net()
    assert len(cases) == 4500 and len({r["route"] for r in cases}) == 250
    for r in cases[::450]:
        k = placed.Placed(r["route"], r["pieces"])
        for loops in r["loops"]:
            assert len(loops) == k.need and not k.bad[loops].any() and len(k.string(loops)) == 5905
            order = np.zeros((len(k.bad), 6))
            for q, a in placed.hangs(k, loops).items():
                order[q, a] = 1
            assert placed.solve(k, order) == ("works", sorted(loops), k.need)
        status, loops, _ = placed.solve(k, placed.loop_map(m, k, 4))
        assert status == "works" and sorted(loops) in [sorted(s) for s in r["loops"]]


def test_note():
    def median(name, order):
        return np.median([x[1] for r in rows(name) for x in r["runs"][order]["runs"]])

    def right(name, order):
        return round(100 * np.mean([r["quality"][order]["loops"] / r["need"] for r in rows(name)]))
    assert [len(rows(n)) for n in ("second", "shortest", "first")] == [250, 18, 36]
    assert [median("second", o) for o in ("random", "settle", "loop_map_n6/1", "loop_map_n6/4", "loop_map_n67/1", "blank/4")] == [50, 50, 42, 38, 35, 42]
    assert [right("second", o) for o in ("loop_map_n6/1", "loop_map_n6/4", "loop_map_n67/1", "blank/1", "blank/4")] == [71, 89, 82, 43, 62]
    assert [right("shortest", o) for o in ("loop_map_n6/1", "loop_map_n6/4", "loop_map_n67/1", "blank/1", "blank/4")] == [70, 89, 83, 46, 62]
    assert [int(median("first", o)) for o in ("random", "settle", "loop_map_n6/4", "loop_map_n67/1")] == [10707, 32667, 326, 95]
    assert all(x[0] == "works" for n in ("second", "shortest") for r in rows(n) for u in r["runs"].values() for x in u["runs"])
