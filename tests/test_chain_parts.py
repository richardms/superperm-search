"""Closed chains of rows in place of loops: touching and floating chains, mirror pairs (issue 112)."""
import collections
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "chain_parts"))
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))
sys.path.insert(0, str(ROOT / "experiments" / "long_rings"))

pytest.importorskip("numba")

import chain_verdicts  # noqa: E402
import pal_chain  # noqa: E402
import parts  # noqa: E402
import read_back  # noqa: E402
import ring_centre  # noqa: E402
import two_chains  # noqa: E402
from mirror import search_pairs, setup  # noqa: E402
from rings import grow as grow_rings  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import lay  # noqa: E402

DATA = ROOT / "data" / "chain_parts"
CHAIN16, CYCLE3 = "4666466646664666", "66666"


@pytest.fixture(scope="module")
def chains():
    return parts.Chains(CHAIN16), parts.Chains(CYCLE3)


def stored_strings():
    return [json.loads(x) for x in open(DATA / "strings.jsonl")]


def test_the_two_chains(chains):
    c16, c3 = chains
    assert (len(c16.items), c16.rows, c16.value, int(c16.mask[0].sum())) == (1260, 16, 8, 88)
    assert (len(c3.items), c3.rows, c3.value, int(c3.mask[0].sum())) == (1008, 5, 5, 30)
    assert len(c16.walks) == 1260                  # one walk on every set of 1-cycles
    assert len(c3.walks) == 504 and all(len(w) == 2 for w in c3.walks.values())    # a 3-cycle is walked two ways
    a, b = c3.walks[c3.mask[0].tobytes()]
    assert c3.tcs[a] != c3.tcs[b]                  # with other rows


def test_packing_of_the_16_row_chain(chains):
    p = two_chains.packing(chains[0])
    assert 1 not in p["overlaps"] and p["overlaps"][0] == 72 and p["overlaps"][88] == 1
    assert p["disjoint_sets_by_size"] == {1: 1, 2: 72, 3: 273, 4: 350, 5: 69, 6: 9}     # never seven
    cl = two_chains.classes(chains[0])
    assert len(cl) == 14 and sum(size for b, size, swaps in cl) == 72


def test_a_floating_chain_at_n6():
    """main path `5` with the closed chain `5555` tied to it by loops only: strings of 873, the n = 6 record"""
    c = parts.Chains("5555", 6)
    k = lay("5", 6, 0)
    fl = parts.floating(k, c)
    assert (len(c.items), c.value, len(fl)) == (180, 4, 110)
    made = 0
    for b in fl[:6]:
        hm, use, on = parts.tree_problem(k, [], [c.items[int(b)]], 6)
        res, chosen, tool, steps = parts.decide(hm, on, 1e5)
        assert res == "works"
        w = parts.build("5", [c.items[int(b)][2]], sorted(int(use[o]) for o in chosen), 6, 0)
        made += w is not None and len(w) == 873 and is_superpermutation(w, 6)
    assert made == 6


def test_stored_strings_are_what_they_say(chains):
    rows = stored_strings()
    assert len(rows) >= 4 and len({r["string"] for r in rows}) == len(rows)
    t = tables(7)
    for r in rows:
        s = r["string"]
        assert is_superpermutation(s, 7) and len(s) == r["length"] == 5908 - r["T"] // 5
        c = {CHAIN16: chains[0], CYCLE3: chains[1]}[r["chain"]]
        walks = [c.items[c.by_start[x]][2] for x in r["chain_starts"]]
        k = lay(r["main_path"], 7, 0)
        assert k.score == r["value"] and r["T"] == r["value"] + len(walks) * (c.value - 6)
        assert parts.build(r["main_path"], walks, r["loops"]) == s
        on = np.zeros(t.n_cycles, bool)
        on[k.cycles] = True
        meet = [int((c.mask[c.by_start[x]] & on).sum()) for x in r["chain_starts"]]
        assert meet == [{"touching": 1, "floating": 0}[r["kind"]]] * len(walks)
        # read back without the tools that built it: the chains are excursions over 29 1-cycles
        d = read_back.read(s)
        sizes = collections.Counter(size for size, level in d["excursions"])
        assert d["main_cycles"] == len(k.cycles)
        assert sizes == {5: len(r["loops"]), c.rows * 6 - 1: len(walks)}
        assert len(k.cycles) + 5 * len(r["loops"]) + 29 * len(walks) == t.n_cycles


def test_independent_walks_of_the_two_stored_pairs():
    def renamed(word):
        return word.translate(str.maketrans(word[:7], "1234567"))

    rows = {(r["main_path"], tuple(r["chain_starts"])): r for r in stored_strings() if r["chain"] == CYCLE3}
    for digits, first, second, expected in (
        ("66664666466466646666", (402, 637), (403, 636), "0dbd2a415b0afe46"),
        ("666646646664466646646666", (120, 290), (121, 291), "44ac546bd0164dce"),
    ):
        a, b = rows[digits, first], rows[digits, second]
        assert all(renamed(r["string"]) == renamed(r["string"][::-1]) for r in (a, b))
        assert renamed(a["string"]) != renamed(b["string"])
        assert sorted(a["loops"]) == sorted(b["loops"])
        left, right = [[lay(CYCLE3, 7, p) for p in r["chain_starts"]] for r in (a, b)]
        assert all(set(x.cycles) == set(y.cycles) for x, y in zip(left, right))
        mixed = []
        for walks in ([left[0], right[1]], [right[0], left[1]]):
            word = parts.build(digits, walks, a["loops"])
            assert word and len(word) == 5906 and is_superpermutation(word, 7)
            mixed.append(renamed(word))
        assert mixed[0] != mixed[1] and mixed[0] == renamed(mixed[1][::-1])
        stored = rows[digits, (first[0], second[1])]
        assert renamed(stored["string"]) == mixed[0]
        assert sorted(stored["loops"]) == sorted(a["loops"])
        assert hashlib.sha256(min(mixed).encode()).hexdigest()[:16] == expected


def test_the_first_string_is_found_again(chains):
    r = stored_strings()[0]
    D, why = setup(r["main_path"])
    t = tables(7)
    lo = int(min(int(x[0]) for x in t.tc_names))
    case = [(T, chosen, pr) for T, chosen, pr in chain_verdicts.pair_cases(D, r["value"], [10], 1, chains)
            if [x[1:3] for x in chain_verdicts.describe(chosen)] == [r["chain_starts"]]]
    assert len(case) == 1
    T, chosen, (hm, use, on) = case[0]
    assert T == 10 and chosen[0][3] == "touching"
    assert tuple(r["barred"]) in chain_verdicts.families(D, 1)
    barred = set(r["barred"]) | {int(D["relabel"][z]) - 1 for z in r["barred"]}
    keep = ~np.isin(np.array([int(t.tc_names[q][0]) - lo for q in use]), list(barred))
    res, ch, steps = search_pairs(hm[keep], on, 300_000, 0)
    assert res == "works" and steps == 164_912
    assert parts.lift(use[keep], D["sq"], ch) == r["loops"]


def test_palindromes_with_chains_are_listed(chains):
    old = (0, 6, 4)                                # the first lists had no middle row of two 1-cycles
    found, hist, nodes, tot = pal_chain.grow(pal_chain.MODES["touch"], 13, 13, CHAIN16, centres=old)
    assert (nodes, sum(a for a, b in hist.values()), int(tot[0]), int(tot[1])) == (1232, 8, 14, 2)
    found, hist, nodes, tot = pal_chain.grow(pal_chain.MODES["pair"], 12, 6, CHAIN16, centres=old)
    assert (nodes, sum(a for a, b in hist.values()), int(tot[0]), int(tot[1])) == (6509, 255, 281, 76)
    found, hist, nodes, tot = pal_chain.grow(pal_chain.MODES["pair"], 12, 7, CYCLE3, centres=old)
    assert (nodes, sum(a for a, b in hist.values()), int(tot[0]), int(tot[1])) == (5353, 375, 30368, 8710)
    assert "66664666466466646666" in {text for text, value, rows, left in found if value == 12}
    every, hist, nodes, tot = pal_chain.grow(pal_chain.MODES["pair"], 12, 7, CYCLE3)
    assert (nodes, sum(a for a, b in hist.values()), int(tot[0]), int(tot[1])) == (6525, 464, 37108, 10732)
    two, hist, nodes, tot = pal_chain.grow(pal_chain.MODES["pair"], 12, 7, CYCLE3, centres=(2,))
    assert len(two) == 89 and set(two) == set(every) - set(found)
    assert "666466626664666" in {text for text, value, rows, left in two}


def test_same_palindromes_as_the_lister_with_end_parts():
    sys.path.insert(0, str(ROOT / "experiments" / "long_palindromes"))
    import lister
    ends = dict(end_joins=["213", "132", "312", "231"], end_rows=[5], end_most=12, end_special=4)
    for kmax, e in ((18, ends), (20, {})):
        f1, h1, n1 = lister.grow(kmax, 15, ["321", "4321"], [6, 4, 3], keep_all=True, **e)
        f2, h2, n2, tot = pal_chain.grow(pal_chain.MODES["pair"], kmax, 15, CYCLE3, **e)
        assert n1 == n2 and {k: v[0] for k, v in h1.items()} == {k: v[0] for k, v in h2.items()}
        assert {x[0] for x in f2} <= {x[0] for x in f1}
    assert len(f1) > 0


def test_two_chains_without_a_main_path():
    lines = two_chains.run(CHAIN16, cap=2e3)
    assert len(lines) == 14 and all(x["T"] == 10 for x in lines)
    by = {x["second"]: x for x in lines}
    assert by[143]["tool"] == "first test" and by[143]["result"] == "dead"
    assert {s for s, x in by.items() if x["result"] == "dead"} >= {86, 143, 150, 162, 290, 302, 390}
    assert not any(x["result"] == "works" for x in lines)
    # the symmetries that swap the two chains: every centre loop of placement 126 fails the first test
    assert by[126]["symmetric"] == [["1452367r", {"fails the first test": 22}]]


def test_a_ring_as_the_centre(tmp_path):
    found, counts, nodes = grow_rings(2, 16, 3, ["321", "4321"], [6, 4, 3], keep_all=True, step=1)
    inp = tmp_path / "rings.jsonl"
    inp.write_text("".join(json.dumps({"route": text}) + "\n" for unit, text, *rest in found))
    tot = ring_centre.run(str(inp), str(tmp_path / "out.jsonl"), 2e5, 1, 0, (5, 10, 15), 1)
    assert tot == {"rings": 63, "rings of a fitting value": 46, "symmetries": 59, "T 10 fit": 120,
                   "T 10 fail the first test": 111, "T 10 dead": 9, "T 15 fit": 20, "T 15 fail the first test": 20}


def test_stored_verdicts_and_counts():
    counts = json.load(open(DATA / "counts.json"))
    seen = collections.defaultdict(collections.Counter)
    works = collections.Counter()
    for x in gzip.open(DATA / "verdicts.jsonl.gz", "rt"):
        r = json.loads(x)
        seen[r["run"]][r["result"]] += 1
        works[r["run"]] += r["result"] == "works"
    assert set(seen) <= set(counts)          # a run whose cases all fail the first test has counts and no line
    for run, c in counts.items():
        assert c["cases"] == sum(seen[run].values())
        by_result = collections.Counter()
        for key, n in c["results"].items():
            by_result[[w for w in key.split(", ") if w in ("works", "dead", "open")][0]] += n
        assert by_result == seen[run]
    # the only runs with a finish are those of the palindromes of value 12 and 7 with a mirror pair of 3-cycles,
    # and the record's main paths with one join a letter longer (loops only, no chain)
    assert {run for run, n in works.items() if n} <= {"pair_palindromes_3cycle_value12_long",
                                                      "pair_palindromes_3cycle_value12_harvest",
                                                      "pair_palindromes_3cycle_value7_long",
                                                      "one_change_value10_loops_only"}
    assert works["one_change_value10_loops_only"] == 39
