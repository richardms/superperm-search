"""Set first, walk second: the best main path through a given set of 1-cycles."""
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("ortools")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "set_walk"))

from cuts import (extra_rows, links, one_path, partition_of, pieces, rows_of, tight_cuts,  # noqa: E402
                  walks_at_the_bound)
from refine import ring_partitions  # noqa: E402
from same_states import joined, same_states  # noqa: E402
from rewalk import (D, N, blocks_in, budget_for, cost_of, fewest_links, lay, least_rows, prices, rows_in, search,  # noqa: E402
                    shortest_join, walk_on_rows)

TWO = "66666[4321]66666"                  # two whole 3-cycles, value 5
EGAN = "666466646646664666"               # one of Egan's main paths of 5,906, value 10
ONE_FOUR = "664666466[4321]664666466"     # 100 1-cycles in 18 rows (the fewest) and one four-letter join, value 5


def cycles(route):
    return sorted(set(lay(route, N, 0).cycles))


def test_cost_and_budget():
    assert cost_of(TWO) == 11 and cost_of(EGAN) == 18 and cost_of("6[4321]6[54321]6") == 6
    assert budget_for(60, 5) == 11 and budget_for(60, 10) == 10
    for route in (TWO, EGAN):
        k = lay(route, N, 0)
        assert k.score == len(k.cycles) - 5 * cost_of(route)


def test_a_whole_2_cycle_is_a_row_from_each_of_its_six_1_cycles():
    S = cycles("6")
    rows = rows_in(S)
    assert sum(1 for p, run in rows if len(run) == 6) == 6
    assert sum(1 for b in blocks_in(S) if len(b) == 6) == 1
    assert all(len(run) == len({int(q) for q in run}) for p, run in rows)


def test_egans_main_path_has_as_few_rows_as_any_partition():
    S = cycles(EGAN)
    assert least_rows(S, 30, 1) == (18, True)          # 18 rows and no join beyond three letters: cost 18 is least


def test_prices_never_charge_a_row_more_than_one_row():
    S = cycles(TWO)
    U, best = prices(S)
    assert abs(best - 10) < 1e-6
    assert max(sum(U[c] for c in b) for b in blocks_in(S)) <= D
    assert -(-sum(U.values()) // D) == 10              # so ten rows at least, as least_rows says
    assert least_rows(S, 30, 1) == (10, True)


def test_the_search_finds_the_known_walk_and_proves_there_is_no_better():
    S = cycles(TWO)
    same = search(S, 11, procs=1)
    assert not same["out_of_steps"] and same["found"] == 8
    assert ("1234567", TWO) in same["walks"]
    for start, text in same["walks"]:
        k = lay(text, N, start)
        assert set(k.cycles) == set(S) and k.score == 5
    better = search(S, 10, procs=1)
    assert better["found"] == 0 and not better["out_of_steps"] and better["starts"] == 7 * len(S)


def test_limits_on_rows_and_extra_letters_are_kept():
    S = cycles(TWO)
    assert search(S, 11, max_extra=0, procs=1)["found"] == 0        # the known walks need their four-letter join
    assert search(S, 11, max_rows=9, procs=1)["found"] == 0         # and ten rows


def test_fewest_links_is_a_lower_bound_of_the_known_walk():
    S = cycles(EGAN)
    res = fewest_links(S, 18, seconds=60, threads=1)
    assert res["status"] == "optimal" and res["links"] == 0          # Egan's walk has only three-letter joins
    assert fewest_links(S, 17, seconds=60, threads=1)["status"] == "infeasible"


def test_walk_on_rows_returns_a_checked_walk():
    S = cycles(EGAN)
    answer, walk, facts = walk_on_rows(S, 18, seconds=120, threads=1)
    assert answer == "walk" and facts["links"] == 0 and facts["cost"] == 18 and facts["value"] == 10
    k = lay(walk[1], N, walk[0])
    assert set(k.cycles) == set(S)


def test_ring_cut_keeps_a_walk_that_splits_a_ring_row():
    from rewalk import _ring_terms

    # The five-row ring plus two singletons and the open path both have seven rows and six links.
    ring = partition_of("66666")
    pair = partition_of("1[213]1", "5612437")
    path = partition_of("3666632", "4561237")
    assert sorted(cycles("66666") + lay("1[213]1", N, "5612437").cycles) == sorted(
        lay("3666632", N, "4561237").cycles)

    def links_of(rows):
        return {(run[-1], q) for (_, run), (q, _) in zip(rows, rows[1:])}

    links = links_of(ring + ring[:1])
    assert links <= links_of(path)
    for rows, edges, violates in [(ring + pair, links | links_of(pair), True), (path, links_of(path), False)]:
        # Evaluate the cut for the original ring on each selection of row and link variables.
        by_entry = {p: (run, int((p, run) in rows)) for p, run in ring}
        after = {a: (q, "321", int((a, q) in edges)) for a, q in links}
        terms = _ring_terms(ring[0][0], by_entry, after, set())
        assert (sum(terms) > len(terms) - 1) == violates


def test_shortest_join():
    k = lay("6[4321]6", N, 0)
    from superperm.kernel import tables
    t = tables(N)
    last_entry = k.entries[0]
    for _ in range(5):
        last_entry = int(t.w2[t.w1_inv[last_entry]])
    assert shortest_join(int(t.w1_inv[last_entry]), k.entries[1]) == ("4321", 4)


def test_the_search_keeps_every_walk_and_can_keep_to_the_states_of_one_partition():
    S = cycles(TWO)
    every = search(S, 11, procs=1, keep=8)
    assert every["found"] == 8 and len(every["walks"]) == 8
    parts, complete = ring_partitions(S, 10, 1, seconds=60, threads=1)
    assert complete and len(parts) == 4                 # each 3-cycle read with either of two hopping symbols
    seen = set()
    for part in parts:
        res = search(S, 11, procs=1, keep=8, five=False, states=[q for p, run in part for q in run])
        assert res["starts"] == 60 and not res["out_of_steps"]
        seen |= set(res["walks"])
    assert seen == set(every["walks"])                  # here every walk of cost 11 cuts a fewest-row partition


def test_pieces_of_cut_rows():
    prows = rows_of(partition_of("46"))
    assert [ring for run, ring in prows] == [False, True]
    choices, runs = pieces(prows, frozenset())
    assert [len(c) for c in choices] == [1, 6]          # a whole 2-cycle may be entered at any of its six 1-cycles
    cuts = frozenset({(0, 1), (1, 0), (1, 2)})          # the row of 4 after its first 1-cycle, the 2-cycle in two
    choices, runs = pieces(prows, cuts)
    assert sorted(len(run) for run, ring in runs) == [1, 2, 3, 4] and all(len(c) == 1 for c in choices)
    assert extra_rows(prows, cuts) == 2
    assert sorted(q for run, ring in runs for q in run) == sorted(q for run, ring in prows for q in run)


def test_a_cut_gains_at_most_two_three_letter_joins():   # the counting in the proof of the lemma
    import random

    rng = random.Random(7)
    for route in (ONE_FOUR, EGAN, TWO):
        prows = rows_of(partition_of(route))
        base = links(prows, frozenset())
        for _ in range(8):
            cuts = set()
            for r, (run, ring) in enumerate(prows):
                if rng.random() < 0.3:
                    cuts |= {(r, i) for i in rng.sample(range(6), rng.choice((2, 3)))} if ring else \
                        {(r, rng.randrange(1, len(run)))}
            cuts = frozenset(cuts)
            assert links(prows, cuts) >= base - extra_rows(prows, cuts)


def test_walks_at_the_bound_are_those_the_direct_search_finds():
    S = cycles(ONE_FOUR)
    assert least_rows(S, 30, 1) == (18, True) and fewest_links(S, 18, seconds=60, threads=1)["links"] == 1
    res = walks_at_the_bound(S, 18, 19, seconds=120, threads=1)
    assert res["list_complete"] and res["partitions"] >= 1
    mine = {(w[1], w[2]) for each in res["each"] for w in each["walks"]}
    assert ("1234567", ONE_FOUR) in mine
    parts, _ = ring_partitions(S, 18, 1, seconds=60, threads=1)
    direct = set()
    for part in parts:
        found = search(S, 19, procs=1, keep=50, five=False, states=[q for p, run in part for q in run])
        assert not found["out_of_steps"]
        direct |= set(found["walks"])
    assert mine == direct
    assert walks_at_the_bound(cycles(TWO), 10, 10, seconds=60, threads=1)["each"][0]["walks"] == []


def test_the_quick_list_of_partitions_is_the_plain_list():
    S = cycles("666646664466646666")              # 100 1-cycles, 18 rows; six partitions with at most two links missing

    def blocks(parts):
        return sorted(sorted(tuple(sorted(run)) for _, run in part) for part in parts)

    plain, whole = ring_partitions(S, 18, 2, seconds=60, threads=1, first=10**9)     # one run of the model each
    assert whole and len(plain) == 6
    for first in (1, 3):                           # shared rows fixed after the first one, or the first three
        quick, whole = ring_partitions(S, 18, 2, seconds=60, threads=1, first=first)
        assert whole and blocks(quick) == blocks(plain)
    mine = partition_of("666646664466646666")      # the list can begin with the rows of a known main path
    seeded, whole = ring_partitions(S, 18, 2, seconds=60, threads=1, known=[mine, partition_of(TWO)])
    assert whole and blocks(seeded) == blocks(plain) and blocks(seeded[:1]) == blocks([mine])


def test_one_path_needs_its_four_letter_join():
    part = partition_of(ONE_FOUR)
    prows = rows_of(part)
    base, levels, tried = tight_cuts(part)
    assert base == 1 and levels[0] == [frozenset()]
    assert one_path(prows, frozenset(), 0, every=True)[0] == "none"
    answer, walks = one_path(prows, frozenset(), 1, every=True)
    assert answer == "walks" and ("1234567", ONE_FOUR) in walks


def test_each_known_walk_on_its_own_states():
    part = partition_of(ONE_FOUR)

    def runs(p):
        return sorted(tuple(run) for _, run in p)

    assert runs(joined(part)) == runs(part)                    # 18 rows, the fewest: nothing to join
    halves = []
    for _, run in part:                                        # every row cut in two, the whole 2-cycles too
        halves += [(run[0], run[:2]), (run[2], run[2:])]
    assert runs(joined(halves)) == runs(part)
    res = same_states(ONE_FOUR, 60)
    assert (res["rows"], res["rows_joined"], res["links"], res["bound"], res["cost"]) == (18, 18, 1, 19, 19)
    assert res["complete"] and ("1234567", ONE_FOUR) in res["walks"]
    assert res["verdict"] in ("only this walk", "other walks")
    two = same_states(TWO, 60)                                 # all links fit, but they close two rings
    assert (two["bound"], two["cost"], two["walks"], two["verdict"]) == (10, 11, [], "no cheaper walk")


def test_joining_rows_does_not_always_reach_the_minimum():
    import json
    from collections import Counter

    data = ROOT / "data" / "set_walk"
    minima = {tuple(cycles(x["route"])): x["least_rows"]
              for x in map(json.loads, (data / "sets_with_a_finish.jsonl").read_text().splitlines())}
    counts = Counter()
    for x in map(json.loads, (data / "same_states.jsonl").read_text().splitlines()):
        part = partition_of(x["route"])
        n = len(joined(part))
        assert n == x["rows_joined"]
        counts[len(part) - n, n - minima[tuple(cycles(x["route"]))]] += 1
    # (rows saved by joining, rows still above the minimum), section 4
    assert counts == {(0, 0): 51, (1, 0): 15, (0, 1): 56, (0, 2): 19, (1, 1): 16, (1, 2): 4}


def test_a_mirror_image_of_a_walk_on_file_is_not_a_new_walk():
    from run_cuts import summary
    from superperm.routes import mirror
    known, other = "6664[132]56", "66[4321]466"
    back = mirror(known)
    assert back not in (known, other)
    line = {"route": known, "size": 0, "value": 15, "cost": 9, "least_rows": 4, "fewest": {"links": 5}}

    def lists(*walks):
        return {"list_complete": True, "each": [{"cuts_complete": True, "answers": [[0, [], "walks", len(walks)]],
                                                 "walks": [[0, "1234567", w] for w in walks]}]}

    out = summary(line, lists(known, back), [known])
    assert (out["on_file_among_them"], out["mirror_images_of_walks_on_file"], out["not_on_file"]) == (1, 1, [])
    assert out["complete"] and out["verdict"].startswith("the walks on file and mirror images")
    out = summary(line, lists(known, back, other), [known])
    assert out["not_on_file"] == [("1234567", other)] and out["verdict"] == "OTHER WALKS of the same cost"
    res = lists(known)
    res["each"][0]["cuts_complete"] = False
    assert summary(line, res, [known])["verdict"] == "open"
    none = summary(line, lists(), [known])         # the walk on file has other rows: say only what was shown
    assert none["complete"] and none["verdict"] == "no walk of the cost on file cuts a fewest-row partition"


def test_every_reduced_partition_is_listed_and_the_quick_bound_is_a_lower_bound():
    from cover_enum import enumerate_partitions, kept_partitions, reach

    def blocks(rows):
        return frozenset(frozenset(int(q) for q in run) for run in rows)

    S = cycles(TWO)                                # two whole 3-cycles: 4 partitions into 10 rows, 3,256 into 11
    res = enumerate_partitions(S, 10, 11, 0)
    assert res["nodes"] > 0 and [int(res["hist"][k].sum()) for k in (10, 11)] == [4, 3256]
    assert [len(p) for p in reach(S)] == [60]      # and no part of it is cut off for three-letter joins
    egan = "666646664466646666"                    # 100 1-cycles, 18 rows
    S = cycles(egan)
    res = enumerate_partitions(S, 18, 18, 99)
    listed = {blocks(run for run, _ in part): int(line[-1]) for part, line in zip(kept_partitions(res), res["keep"])}
    assert len(listed) == int(res["hist"][18].sum()) == 9
    exact, whole = ring_partitions(S, 18, 2, seconds=60, threads=1)      # those with at most two links missing
    assert whole and len(exact) == 6
    for part in exact:                             # each is listed, and its quick number is not above the exact one
        assert listed[blocks(run for _, run in part)] <= 2
    assert blocks(run for _, run in partition_of(egan)) in listed



def test_six_letter_join_cannot_improve_the_160_cycle_chains():
    # Cost <= 31 leaves room for a six-letter join only at 28 rows, with every other join of length three.
    for unit in ("46366663", "64466662", "66366661"):
        route = unit * 4
        assert cost_of(route) == 32 and len(cycles(route)) == 160
        assert fewest_links(cycles(route), 28, most=1, seconds=120, threads=1)["status"] == "infeasible"


def test_symmetric_closed_chains_walked_freely():
    from chains_free_walk import cut_chains, one

    chains = {(unit, k): cut for _, k, unit, cut in cut_chains()}
    assert len(chains) == 56 and chains["66646665[4213]", 3] == "66646665[4213]66646665[4213]66646665"
    a = one(chains["46", 3])                       # six rows and no fewer possible: nothing to search
    assert (a["size"], a["cost"], a["least_rows"], a["tries"]) == (30, 6, 6, []) and "better" not in a
    b = one(chains["112433", 5])                   # the chain of 5,924: the chain of 5,919 goes through the same set
    assert (b["cost"], b["least_rows"], b["better"]["cost"]) == (30, 25, 25)
    assert b["better"]["walk"][1] == "11633" * 5 and ("11633", 5) in chains
