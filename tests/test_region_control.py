"""Tests of the exact region re-solve of issue 191 (experiments/region_control/region.py)."""
from __future__ import annotations

import itertools
import json
import math
import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "experiments" / "region_control"))

import region  # noqa: E402


def holds_all(t: str, n: int) -> bool:
    perms = {t[i:i + n] for i in range(len(t) - n + 1) if len(set(t[i:i + n])) == n}
    return len(perms) == math.factorial(n)


def best_by_trying_every_order(route, free, maxw):
    """The shortest string from the freed permutations and kept pieces, trying every order; None if none fits."""
    nodes = region.pieces(route, free)
    n = len(route[0])
    inner = sum(region.weight(p, q) for nd in nodes for p, q in zip(nd, nd[1:]))
    best = None
    for order in itertools.permutations(range(len(nodes))):
        cost = 0
        for a, b in zip(order, order[1:]):
            w = region.weight(nodes[a][-1], nodes[b][0])
            if w > maxw:
                break
            cost += w
        else:
            best = cost if best is None else min(best, cost)
    return None if best is None else n + inner + best


@pytest.mark.parametrize("maxw", [2, 3, 4])
def test_resolve_agrees_with_trying_every_order(maxw):
    nb = region.neighbours(4)
    checked = 0
    for seed in range(1, 8):
        rng = random.Random(seed)
        route = region.route_of(region.greedy(4, rng), 4)
        for _ in range(6):
            free = region.region_around(rng.choice(sorted(nb)), rng.choice([1, 2]), nb, rng)
            if len(region.pieces(route, free)) > 8:
                continue
            best = best_by_trying_every_order(route, free, maxw)
            checked += 1
            if best is None:
                assert region.resolve(route, free, maxw, 60, target=10 ** 6)[0] == "none"
                continue
            status, new, _ = region.resolve(route, free, maxw, 60, target=best)
            assert status == "improved" and region.length_of(new) == best
            assert holds_all(region.string_of(new), 4)
            assert region.resolve(route, free, maxw, 60, target=best - 1)[0] == "none"
    assert checked >= 15


def test_assignment_is_the_cheapest_and_its_potentials_bound_every_edge():
    rng = random.Random(3)
    for m in range(1, 7):
        for _ in range(5):
            cost = [[rng.choice([0, 1, 2, 3, 9, 10 ** 6]) for _ in range(m)] for _ in range(m)]
            value, u, v = region.assignment(cost)
            assert value == min(sum(cost[i][p[i]] for i in range(m)) for p in itertools.permutations(range(m)))
            assert all(cost[i][j] - u[i] - v[j] >= 0 for i in range(m) for j in range(m))
            assert sum(u) + sum(v) == value


def test_regions_grow_over_neighbours_and_come_out_again():
    for n in (4, 5, 6):
        nb = region.neighbours(n)
        assert len(nb) == math.factorial(n - 1)
        for c in sorted(nb)[:5]:
            a = region.region_around(c, 5, nb, random.Random(f"1:5:{c}"))
            b = region.region_around(c, 5, nb, random.Random(f"1:5:{c}"))
            assert a == b and c in a and len(a) == min(5, len(nb))
            assert all(d == c or nb[d] & a for d in a)


def test_two_cycles_have_n_minus_1_one_cycles():
    for n in (4, 5, 6):
        members = {}
        for t in itertools.permutations("123456789"[:n]):
            p = "".join(t)
            members.setdefault(region.two_cycle(p), set()).add(region.one_cycle(p))
        assert len(members) == n * math.factorial(n - 2)
        assert all(len(g) == n - 1 for g in members.values())


def test_sweep_shortens_greedy_strings_and_ends_where_no_region_does():
    rng = random.Random(1)
    for _ in range(2):
        s0 = region.greedy(5, rng)
        s, passes, gains, tried, proved, timeouts, undecided = region.sweep(s0, 2, 4, 60)
        assert holds_all(s, 5) and timeouts == undecided == 0 and len(s) <= len(s0)
        assert sum(gains) == len(s0) - len(s) and gains[-1] == 0 and passes == len(gains)
        assert tried == 24 * passes
        again = region.sweep(s, 2, 4, 60)
        assert again[0] == s and again[2] == [0] and again[4] == 24


def test_undecided_counts_the_last_pass_only(monkeypatch):
    # the first region of a sweep runs out of time; when another region shortens the string, the next pass decides
    # it, so it is no longer undecided, though it still counts as a timed-out re-solve
    real = region.resolve
    calls = []

    def first_runs_out(route, free, maxw, seconds, target=None):
        calls.append(1)
        return ("time", None, 0) if len(calls) == 1 else real(route, free, maxw, seconds)

    monkeypatch.setattr(region, "resolve", first_runs_out)
    rng = random.Random(1)
    seen = set()
    for _ in range(10):
        s0 = region.greedy(5, rng)
        calls.clear()
        s, passes, gains, tried, proved, timeouts, undecided = region.sweep(s0, 2, 4, 60)
        assert timeouts == 1 and proved + timeouts <= tried == 24 * passes
        assert undecided == (1 if passes == 1 else 0)
        seen.add(passes > 1)
    assert seen == {True, False}


def test_the_cli_does_not_resume_into_rows_of_other_settings(tmp_path):
    out = tmp_path / "g.jsonl"
    region.main(["4", "1", "2", "2", "4", "60", str(out)])
    with pytest.raises(ValueError, match="other settings"):
        region.main(["4", "1", "2", "3", "4", "60", str(out)])
    assert len(out.read_text().splitlines()) == 2


def test_the_cli_writes_one_line_per_string_and_skips_done_ones(tmp_path):
    out = tmp_path / "g.jsonl"
    region.main(["4", "1", "3", "2", "4", "60", str(out)])
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    assert [r["index"] for r in rows] == [0, 1, 2] and all(r["undecided"] <= r["timeouts"] for r in rows)
    region.main(["4", "1", "3", "2", "4", "60", str(out)])
    assert len(out.read_text().splitlines()) == 3
    starts = tmp_path / "starts.txt"
    starts.write_text("\n".join(r["end_string"] for r in rows) + "\n")
    out2 = tmp_path / "f.jsonl"
    region.main(["file", str(starts), "2", "4", "60", str(out2)])
    rows2 = [json.loads(line) for line in out2.read_text().splitlines()]
    assert [r["source"] for r in rows2] == ["starts.txt"] * 3 and all(r["seed"] is None for r in rows2)
    assert [r["end_string"] for r in rows2] == [r["end_string"] for r in rows]


def test_the_cli_seed_also_seeds_the_regions(tmp_path, monkeypatch):
    seen = []
    real = region.sweep

    def spy(s, size, maxw=4, seconds=60.0, seed=1):
        seen.append(seed)
        return real(s, size, maxw, seconds, seed=seed)

    monkeypatch.setattr(region, "sweep", spy)
    region.main(["4", "7", "1", "2", "4", "60", str(tmp_path / "g.jsonl")])
    starts = tmp_path / "s.txt"
    starts.write_text(json.loads((tmp_path / "g.jsonl").read_text())["end_string"] + "\n")
    region.main(["file", str(starts), "2", "4", "60", str(tmp_path / "f.jsonl")])
    assert seen == [7, 1]
