"""The loop map and the gap map predicted in one pass (docs/fold_map.md)."""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
FOLDER, DATA = ROOT / "experiments" / "fold_map", ROOT / "data" / "fold_map"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(FOLDER))

import common  # noqa: E402
from superperm import routes as R  # noqa: E402
from superperm.forest import settle  # noqa: E402


def script(name):
    """experiments/route_net has scripts of the same names, so these are loaded by path."""
    spec = importlib.util.spec_from_file_location(f"fold_map_{name}", FOLDER / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


net, gapmap = script("net"), script("gapmap")
RECORD = R.from_marks("4666446666-6666466636666-666646646666-666646646666-6666366646666-6666446664")
SIX = {"452355": "works", "3532555": "works", "35523554": "dead", "45323555": "dead"}


def load(kind, name):
    model = kind()
    model.load_state_dict(torch.load(DATA / f"{name}.pt"))
    return model.eval()


def test_any_order_gives_the_verdict_of_the_exact_solver():
    rng = np.random.default_rng(0)
    for text, verdict in SIX.items():
        assert settle(text, 6)[0] == verdict
        for order in (None, rng.random((common.board(6).nq, 5)), rng.random(common.board(6).nq)):
            status, loops, steps = common.solve(common.Kernel(text, 6), order)
            assert status == verdict and steps > 5


def test_a_route_that_meets_itself_is_refused():
    with pytest.raises(ValueError):
        common.Kernel("6" * 60, 7)


def test_a_true_map_needs_one_step_per_loop():
    for text, n in (("5555", 6), (RECORD, 7)):
        k = common.Kernel(text, n)
        status, loops, _ = common.solve(k)
        assert status == "works" and len(loops) == k.need
        order = np.zeros((common.board(n).nq, n - 1))
        for q, place in common.hangs(k, loops).items():
            order[q, place] = 1
        assert common.solve(k, order)[1:] == (loops, k.need)


def test_the_stored_loop_maps():
    """One set of weights serves every n, renaming the symbols changes nothing, and the solver stays exact."""
    for name in ("loop_map_n6", "loop_map_n67"):
        model = load(net.MapNet, name)
        assert sum(p.numel() for p in model.parameters()) == 216_833
        for text, n in (("5555", 6), (RECORD, 7)):
            maps = [net.loop_map(model, common.Kernel(text, n, start)) for start in (0, 100)]
            assert maps[0].shape == (common.board(n).nq, n - 1)
            assert np.allclose(np.sort(maps[0], None), np.sort(maps[1], None), atol=1e-3)
            for passes in (1, 4):
                k = common.Kernel(text, n)
                assert common.solve(k, net.loop_map(model, k, passes))[0] == "works"


def test_a_map_of_several_passes_fixes_no_ring():
    """Loops that hang from each other in a ring; the first version of loop_map fixed one on this kernel."""
    k, b, parent = common.Kernel("355325553", 6), common.board(6), {}
    score = net.loop_map(load(net.MapNet, "loop_map_n67"), k, 2)
    for q, a in np.argwhere(score > 100):                     # a fixed loop scores about 1,000
        for c in np.delete(b.members[q], a).tolist():
            assert c not in parent
            parent[c] = int(b.members[q][a])
    assert parent
    for c in parent:
        for _ in range(b.nr):
            c = parent.get(c, -1)
        assert c == -1


def test_the_stored_gap_map_fills_a_gap():
    model, engine = load(gapmap.GapNet, "gap_map_n6"), gapmap.E
    assert sum(p.numel() for p in model.parameters()) == 216_898
    start = engine.start(RECORD, 20, 26, 7)
    fills = [engine.text_of(RECORD, 20, 26, s) for s in engine.beam(start, gapmap.scorer(model), 256, None)]
    assert fills and len(set(fills)) == len(fills)
    whole = R.lay(RECORD, 7)
    for text in fills[:5]:
        assert len(R.parse(text)) == len(R.parse(RECORD)) and R.lay(text, 7).score == whole.score
