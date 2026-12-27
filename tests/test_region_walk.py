"""Tests of experiments/region_walk (issues 194 and 197): equal-length re-solves, walks, the novelty search."""
from __future__ import annotations

import io
import itertools
import json
import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))

import region  # noqa: E402
import region_novel as novel  # noqa: E402
import region_plateau as plateau  # noqa: E402
import region_walk as walk  # noqa: E402

SHORTEST5 = ROOT / "data" / "region_control" / "shortest_n5_153.txt"


def every_route(route, free, maxw, target):
    """Every order of the nodes (freed permutations and kept pieces) of length at most target, as routes."""
    nodes = region.pieces(route, free)
    n = len(route[0])
    inner = sum(region.weight(p, q) for nd in nodes for p, q in zip(nd, nd[1:]))
    out = []
    for order in itertools.permutations(range(len(nodes))):
        cost = 0
        for a, b in zip(order, order[1:]):
            w = region.weight(nodes[a][-1], nodes[b][0])
            if w > maxw:
                break
            cost += w
        else:
            if n + inner + cost <= target:
                out.append([p for v in order for p in nodes[v]])
    return out


def small_cases(count):
    nb = region.neighbours(4)
    rng = random.Random(5)
    cases = []
    while len(cases) < count:
        route = region.route_of(region.greedy(4, rng), 4)
        free = region.region_around(rng.choice(sorted(nb)), rng.choice([1, 2]), nb, rng)
        if len(region.pieces(route, free)) <= 8:
            cases.append((route, free))
    return cases


def test_a_different_route_exists_exactly_when_trying_every_order_finds_one():
    for route, free in small_cases(25):
        L = region.length_of(route)
        others = [r for r in every_route(route, free, 4, L) if r != route]
        status, new, _ = plateau.resolve(route, free, 4, 60, target=L, different=True)
        if others:
            assert status == "improved" and new != route and region.length_of(new) <= L
            assert sorted(new) == sorted(route)
        else:
            assert status == "none"


def test_the_novelty_search_lists_every_route_once():
    for route, free in small_cases(25):
        L = region.length_of(route)
        want = {tuple(r) for r in every_route(route, free, 4, L)}
        status, found, _, _, again = novel.novel(route, free, [], set(), 4, 60, most=10 ** 6)
        assert status == "none" and again == 0
        assert {tuple(r) for r in found} == want and len(found) == len(want)


def test_forbidden_and_known_strings_do_not_come_back():
    for route, free in small_cases(25):
        L = region.length_of(route)
        routes = every_route(route, free, 4, L)
        strings = {region.string_of(r) for r in routes}
        known = {novel.canon(t) for t in strings}
        # every string known: nothing new, and the routes not forbidden come back as `again`
        status, found, _, expressible, again = novel.novel(route, free, [region.string_of(route)], known, 4, 60,
                                                           most=10 ** 6)
        assert status == "none" and found == [] and expressible == 1
        assert again == len(routes) - 1
        # nothing known: every route but the start comes back as new
        status, found, _, _, again = novel.novel(route, free, [region.string_of(route)], set(), 4, 60, most=10 ** 6)
        assert status == "none" and again == 0 and len(found) == len(routes) - 1


def test_near_counts_the_broken_steps_of_every_renaming():
    rng = random.Random(2)
    a, b = region.greedy(5, rng), region.greedy(5, rng)
    P = novel.Perms(5)
    route = region.route_of(a, 5)
    got = novel.near(route, [b], P, 10 ** 6)
    labelled = set()
    for perm in itertools.permutations("12345"):
        m = dict(zip("12345", perm))
        for u in (b, b[::-1]):
            labelled.add("".join(m[c] for c in u))
    assert {lab for _, lab in got} == labelled
    for idx, lab in got[::17]:
        rb = region.route_of(lab, 5)
        succ = {p: q for p, q in zip(rb, rb[1:])}
        broken = [i for i in range(len(route) - 1) if succ.get(route[i]) != route[i + 1]]
        assert list(idx) == broken


def test_walks_keep_their_lengths_and_meet_superpermutations():
    rng = random.Random(4)
    s = region.greedy(5, rng)
    fh = io.StringIO()
    route, seen = walk.walk(s, 5, 4, 40, 60, 1, 0.5, fh)
    rows = [json.loads(x) for x in fh.getvalue().splitlines()]
    lengths = [len(s)] + [r["length"] for r in rows]
    assert all(x >= y for x, y in zip(lengths, lengths[1:])) and rows
    assert sum(r["fresh"] for r in rows) == len(seen) - 1
    for r in rows:
        if r["string"]:
            assert walk.is_superpermutation(r["string"], 5)
    fh = io.StringIO()
    route, seen = walk.walk_up(s, 5, 4, 40, 60, 1, 1, 0.5, fh)
    rows = [json.loads(x) for x in fh.getvalue().splitlines()]
    best = len(s)
    for r in rows:
        assert r["length"] <= best + 1
        best = min(best, r["length"])


def test_a_hidden_shortest_string_comes_back_where_a_region_can_express_it():
    xs = [x.strip() for x in SHORTEST5.read_text().splitlines() if x.strip()]
    P = novel.Perms(5)
    route = region.route_of(xs[0], 5)
    nb = region.neighbours(5)
    cand = novel.near(route, xs[1:2], P, 60)
    known = {novel.canon(x) for x in xs} - {novel.canon(xs[1])}
    forbid_all = novel.near(route, [x for x in xs if novel.canon(x) in known], P, 60)
    hits = 0
    for c in sorted(nb)[:12]:
        free = region.region_around(c, 6, nb, random.Random(f"1:6:{c}"))
        inside = {p for p in region.route_of(xs[0], 5) if region.one_cycle(p) in free}
        ok = [lab for idx, lab in cand
              if all(route[i] in inside or route[i + 1] in inside for i in idx)]
        forbid = [lab for idx, lab in forbid_all
                  if all(route[i] in inside or route[i + 1] in inside for i in idx)]
        status, found, _, _, _ = novel.novel(route, free, forbid, known, 5, 60, most=200)
        assert status == "none" and {region.string_of(f) for f in found} == set(ok)
        hits += bool(ok)
    assert hits >= 3


def test_the_novelty_cli_resumes_and_writes_one_line_per_region(tmp_path):
    out = tmp_path / "n.jsonl"
    nb = sorted(region.neighbours(5))
    args = ["--n", "5", "--start", str(SHORTEST5), "--stored", str(SHORTEST5), "--size", "4", "--seconds", "60",
            "--maxw", "5", "--out", str(out), "--cycles"] + nb[:3]
    novel.main(args)
    novel.main(args)
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert [r["cycle"] for r in rows] == nb[:3]
    assert all(r["status"] == "none" and r["found"] == [] and r["forbidden"] >= 1 for r in rows)


def test_a_forbidden_word_whose_order_spells_a_shorter_string_does_not_hide_that_string():
    # the order of first occurrences of 1231213211 spells 123121321, a letter shorter and not known here
    word, short = "1231213211", "123121321"
    assert region.string_of(region.route_of(word, 3)) == short
    route = region.route_of(short, 3)
    status, found, _, expressible, again = novel.novel(route, set(), [word], set(), 4, 60)
    assert (status, expressible, again) == ("none", 1, 0)
    assert [region.string_of(f) for f in found] == [short]


def test_near_with_nothing_stored_lists_nothing():
    route = region.route_of(SHORTEST5.read_text().split()[0], 5)
    assert novel.near(route, [], novel.Perms(5), 60) == []


def test_stored_words_shorter_than_the_start_are_read_when_asked(tmp_path):
    s153 = SHORTEST5.read_text().split()[0]
    s154 = (ROOT / "data" / "region_control" / "near_n5_154.txt").read_text().split()[0]
    f = tmp_path / "w.txt"
    f.write_text(f"{s153}\n{s154}\n{'12345' * 30}\n")
    assert novel.words([str(f)], 154, 5) == [s154]
    assert sorted(novel.words([str(f)], 154, 5, shorter=True), key=len) == [s153, s154]


def test_the_novelty_cli_refuses_a_file_of_other_settings(tmp_path):
    out = tmp_path / "n.jsonl"
    nb = sorted(region.neighbours(5))
    args = ["--n", "5", "--start", str(SHORTEST5), "--stored", str(SHORTEST5), "--size", "4", "--seconds", "60",
            "--maxw", "5", "--out", str(out), "--cycles", nb[0]]
    novel.main(args)
    with pytest.raises(SystemExit):
        novel.main(args[:-4] + ["--maxw", "4", "--out", str(out), "--cycles", nb[0]])
    with pytest.raises(SystemExit):
        novel.main(args + ["--seed", "2"])
    assert len(out.read_text().splitlines()) == 1


def test_a_different_route_below_the_old_length_is_asked_for_without_a_fault():
    # with a target below the old route's length the bound may drop an old join; the old route cannot come back then
    route = region.route_of("43214324132431243412341342134231423", 4)
    status, new, _ = plateau.resolve(route, {"1234"}, 4, 60, target=34, different=True)
    assert status in ("improved", "none")
    if new is not None:
        assert region.length_of(new) <= 34 and sorted(new) == sorted(route)
