import json

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from superperm import evaluate, overlap_graph, route_length  # noqa: E402
from superperm.anneal import Annealer, Settings, _candidates, excess_of_length, run, starting_routes  # noqa: E402
from superperm.constructions import recursive_superperm  # noqa: E402


def test_excess_of_length():
    assert excess_of_length(5906, 7) == 141 and excess_of_length(5884, 7) == 119
    assert excess_of_length(5913, 7) == 148


def test_candidates():
    W = overlap_graph(5)
    pred, succ = _candidates(W, 3)
    assert pred.shape == succ.shape == (121, 9)           # 1 + 2 + 6 cheap neighbours, plus the depot row
    for a in range(120):
        assert sorted(W[a, succ[a]]) == [1, 2, 2, 3, 3, 3, 3, 3, 3] == sorted(W[pred[a], a])
        assert len(set(succ[a])) == 9 and len(set(pred[a])) == 9
    assert (pred[120] == 120).all() and (succ[120] == 120).all()


def test_starting_state_matches_route():
    route = starting_routes("recursive", 5)[0]
    ann = Annealer(route, Settings(n=5, chains=8), "cpu")
    ann.check()
    assert ann.best_length == route_length(route, 5) == 153
    assert (ann.route_of(3) == route).all()


@pytest.mark.parametrize("n", [4, 5])
def test_moves_keep_every_chain_a_valid_route(n):
    ann = Annealer(starting_routes("random", n, seed=1), Settings(n=n, chains=32, seed=1, t_min=0.3, t_max=2.0), "cpu")
    W = overlap_graph(n)
    for i in range(400):
        ann.step(force_accept=(i % 3 == 0))               # mix forced and annealed moves
        if i % 50 == 0:
            ann.check()
    ann.check()
    for chain in range(32):
        route = ann.route_of(chain)                        # raises if not a single ring
        assert sorted(route.tolist()) == list(range(len(W)))
        assert int(ann.lengths()[chain]) == route_length(route, n)
    assert evaluate(ann.best_string(), n).valid and len(ann.best_string()) == ann.best_length


def test_finds_the_optimum_for_n4():
    ann = Annealer(starting_routes("random", 4, seed=2), Settings(n=4, chains=64, seed=2), "cpu")
    assert ann.best_length > 33
    for i in range(3000):
        ann.step()
        if i % 500 == 499:
            ann.restart()
        if ann.best_length == 33:      # nothing shorter exists
            break
    assert ann.best_length == 33 and evaluate(ann.best_string(), 4).valid


def test_restart_and_scramble():
    ann = Annealer(starting_routes("recursive", 5), Settings(n=5, chains=16, seed=3, restart_fraction=0.5), "cpu")
    ann.scramble(30)
    ann.check()
    lengths = ann.lengths()
    assert int(lengths[0]) == 153 and int(lengths.max()) > 153     # chain 0 untouched, others perturbed
    assert ann.steps == 0 and ann.best_length == 153
    ann.restart()
    ann.check()
    assert int((ann.lengths() == 153).sum()) >= 9                   # worst half replaced by the best


def test_same_seed_same_result():
    def go():
        ann = Annealer(starting_routes("random", 4, seed=5), Settings(n=4, chains=8, seed=5), "cpu")
        for _ in range(200):
            ann.step()
        return ann.lengths().tolist()
    assert go() == go()


def test_run_logs_and_saves_verified_bests(tmp_path):
    ann = run(Settings(n=4, chains=32, seed=4, restart_every=200), init="random", steps=1500,
              out_dir=tmp_path, device="cpu", quiet=True, audit_every=500)
    rows = [json.loads(l) for l in (tmp_path / "log.jsonl").read_text().splitlines()]
    assert rows[0]["event"] == "start" and rows[0]["chains"] == 32 and rows[-1]["event"] == "end"
    bests = [r for r in rows if r["event"] == "best"]
    assert [b["length"] for b in bests] == sorted((b["length"] for b in bests), reverse=True)
    saved = (tmp_path / bests[-1]["file"]).read_text().strip()
    assert evaluate(saved, 4).valid and len(saved) == bests[-1]["length"] == ann.best_length
    assert bests[-1]["excess"] == excess_of_length(ann.best_length, 4)


def test_starting_routes_from_file(tmp_path):
    f = tmp_path / "s.txt"
    f.write_text(recursive_superperm(4) + "\n" + recursive_superperm(4) + "\n")
    assert starting_routes(str(f), 4).shape == (2, 24)
    f.write_text("1234\n")
    with pytest.raises(ValueError):
        starting_routes(str(f), 4)


cuda = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs CUDA")


@cuda
def test_graph_steps_keep_chains_valid_and_track_the_best():
    ann = Annealer(starting_routes("random", 5, seed=6), Settings(n=5, chains=64, seed=6), "cuda")
    ann.advance(3)                                  # odd count: one plain step to realign, then graphs
    ann.advance(16 * 20 + 5)
    assert ann.steps == 3 + 16 * 20 + 5 and ann._graph is not None
    ann.check()
    assert ann.best_cost <= int(ann.cost.min())
    assert route_length(ann.best_route, 5) == ann.best_length
    assert evaluate(ann.best_string(), 5).valid


@cuda
def test_graph_run_finds_the_optimum_for_n4():
    ann = Annealer(starting_routes("random", 4, seed=7), Settings(n=4, chains=256, seed=7), "cuda")
    ann.advance(1600)
    ann.check()
    assert ann.best_length == 33


def test_replica_exchange_keeps_one_chain_per_level():
    s = Settings(n=5, chains=32, ladder=8, t_min=0.1, t_max=2.0, seed=8)
    ann = Annealer(starting_routes("random", 5, seed=8), s, "cpu")
    for _ in range(300):
        ann.step()
    ann.check()
    assert sorted(ann.chain_at.view(-1).tolist()) == list(range(32))
    for g in range(4):                                       # each ladder keeps its own chains
        assert sorted(ann.chain_at[g].tolist()) == list(range(8 * g, 8 * g + 8))
    assert torch.allclose(ann.temps[ann.chain_at], ann.level_temps.expand(4, -1))
    assert int(ann.swaps_made.sum()) > 0 and (ann.swaps_tried > 0).all()
    with pytest.raises(ValueError):
        Annealer(starting_routes("random", 5), Settings(n=5, chains=30, ladder=8), "cpu")


@cuda
def test_replica_exchange_under_graphs():
    s = Settings(n=5, chains=64, ladder=16, t_min=0.1, t_max=2.0, seed=9)
    ann = Annealer(starting_routes("random", 5, seed=9), s, "cuda")
    ann.advance(16 * 10)
    ann.check()
    assert sorted(ann.chain_at.view(-1).tolist()) == list(range(64))
    assert torch.allclose(ann.temps[ann.chain_at], ann.level_temps.expand(4, -1))
    assert int(ann.swaps_made.sum()) > 0


def test_undo_restores_the_exact_state():
    ann = Annealer(starting_routes("random", 5, seed=10), Settings(n=5, chains=32, seed=10), "cpu")
    for forward in (True, False):
        before = ann.nxt.clone(), ann.prv.clone(), ann.cost.clone()
        kick = ann._move(forward, "kick")
        repair = ann._move(forward, "heat", anchor=kick[6])
        assert bool(kick[0].any())
        everyone = torch.ones(32, dtype=torch.bool)
        ann._undo(forward, repair, everyone)
        ann._undo(forward, kick, everyone)
        assert all(torch.equal(x, y) for x, y in zip(before, (ann.nxt, ann.prv, ann.cost)))


@pytest.mark.parametrize("device", ["cpu"] + (["cuda"] if torch.cuda.is_available() else []))
def test_compound_moves_keep_chains_valid(device):
    s = Settings(n=5, chains=64, seed=11, kick_every=2, t_kick=1.0, ladder=8, t_min=0.1, t_max=1.0)
    ann = Annealer(starting_routes("random", 5, seed=11), s, device)
    start = ann.best_length
    ann.advance(16 * 8)
    ann.check()
    assert ann.best_length < start and evaluate(ann.best_string(), 5).valid


def test_restart_kicks_perturb_only_the_restarted_chains():
    s = Settings(n=5, chains=16, seed=12, restart_fraction=0.5, restart_kicks=4, t_kick=1.0)
    ann = Annealer(starting_routes("recursive", 5), s, "cpu")
    ann.scramble(20)
    order = torch.argsort(ann.cost)
    keep = order[:8]
    before = ann.nxt[keep].clone()
    ann.restart()
    ann.check()
    assert torch.equal(ann.nxt[keep], before)                       # the better half is untouched
    assert int((ann.cost[order[8:]] > ann.cost[order[0]]).sum()) > 0  # restarted copies were kicked
