"""Issues 48, 70, 75, 79, 82: the clause-learning finisher with minutes of time (docs/sat_finish_second_pass.md).
The tests of the data files run everywhere; building formulas needs Numba, and solving them also needs PySAT."""
import collections
import gzip
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))

from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import build_string, lay, mirror  # noqa: E402

DATA = ROOT / "data" / "sat_finish"
MIRROR = ROOT / "data" / "mirror_finish"
needs_solver = pytest.mark.skipif(importlib.util.find_spec("pysat") is None, reason="PySAT is not installed")
SHORTEST_15 = "666646664664666466466646666"          # 27 rows, the shortest listed mirror-symmetric main path of value 15


def read(path):
    with (gzip.open(path, "rt") if str(path).endswith(".gz") else open(path)) as f:
        return [json.loads(x) for x in f]


def row_lengths(text):
    return [len(r) for r in lay(text, 7, 0).rows]


CHAIN_15 = "6666364666466646666[4321]6666364666466646666"
CHAIN_10 = "44466646664466646664446664666446664666"


# numbers of the passes as recorded (docs/sat_finish_second_pass.md)
V15_ANY = {("search", "dead"): 644, ("solver", "dead"): 220, ("solver", "open"): 18}
V15_UNDECIDED = 18
V15_UNDECIDED_ROWS = {27: 1, 29: 1, 31: 4, 32: 2, 33: 6, 35: 3, 37: 1}
V10_PAIRS = {"dead": 14, "works": 3, "open": 29}
V10_WORKS = ["6646646646663[213]66[132]3666466466466", "6646646646664[312]55[312]4666466466466", "666366466646646664663666"]
PIECES_RUN = 725
PIECES_AGAINST_OURS = {"dead": 623, "open": 102}


def test_both_two_fold_chains_are_dead_for_two_solvers():
    rows = [json.loads(x) for x in open(DATA / "two_fold_chains.jsonl")]
    assert collections.Counter((r["route"], r["solver"]) for r in rows) == {
        (CHAIN_15, "cadical195"): 1, (CHAIN_15, "glucose4"): 1, (CHAIN_10, "cadical195"): 1, (CHAIN_10, "glucose4"): 1}
    assert all(r["result"] == "dead" and r["mode"] == "full" and r["cuts"] == 0 and r["solves"] == 1 for r in rows)
    for text, value in ((CHAIN_15, 15), (CHAIN_10, 10)):
        L = lay(text, 7, 0)
        assert len(L.rows) == 38 and L.score == value and mirror(text) != text
    # Align the open path with the permutation immediately after the first four-letter join.
    chain = lay("364666466646666[4321]6666" * 2)
    cut = lay(CHAIN_15, start=chain.entries[15])
    assert chain.closes and chain.score == 10 and len(chain.cycles) == 210
    assert set(cut.cycles) == set(chain.cycles) and cut.forbidden == chain.forbidden
    assert lay(CHAIN_10).closes


def test_initial_formula_already_excludes_two_loop_rings():
    pytest.importorskip("numba")
    import satfin
    for text, expected in ((CHAIN_15, 1032), (CHAIN_10, 940)):
        hm, on, _ = satfin.full(text)
        clauses, hang, brings, _, _ = satfin.clauses(hm, on)
        # A pair bringing disjoint classes cannot conflict by exact coverage alone.
        rings = set()
        for clause in clauses:
            if len(clause) == 2 and max(clause) < 0:
                a, b = sorted(-v - 1 for v in clause)
                if set(brings[a]).isdisjoint(brings[b]):
                    assert hang[a] in brings[b] and hang[b] in brings[a]
                    rings.add((a, b))
        assert len(rings) == expected


@needs_solver
def test_a_quick_proof_again():
    pytest.importorskip("numba")
    import satfin
    # a mirror-symmetric main path of value 15 with 31 rows: no finish of any kind, proved in seconds
    text = "5666466646646664666466466646665"
    L = lay(text, 7, 0)
    assert L.score == 15 and len(L.rows) == 31 and mirror(text) == text
    r = satfin.finish(text, "full", 120)
    assert r["result"] == "dead" and r["cuts"] == 0


def test_value15_mirror_paths_any_finish():
    rows = read(DATA / "mirror_value15_any_finish.jsonl.gz")
    listed = [r for r in rows if not r.get("row_of_2")]
    paths = [r["route"] for r in read(MIRROR / "paths_value15_to_41_rows.jsonl.gz")]
    assert len(paths) == 882 and sorted(r["route"] for r in listed) == sorted(paths)
    assert collections.Counter((r["tool"], r["result"]) for r in listed) == V15_ANY
    proofs = [r for r in rows if r["tool"] == "solver" and r["result"] == "dead"]
    assert all(r["cuts"] == 0 for r in proofs) and max(r["seconds"] for r in proofs) == 433.0
    undecided = [r for r in listed if r["result"] == "open"]
    assert collections.Counter(r["rows"] for r in undecided) == V15_UNDECIDED_ROWS and len(undecided) == V15_UNDECIDED
    assert collections.Counter(r["limit_seconds"] for r in listed if r["tool"] == "solver") == {600: 229, 900: 9}
    assert min(r["rows"] for r in listed) == 27 and [r["route"] for r in listed if r["rows"] == 27] == [SHORTEST_15]
    for r in rows[::25]:
        L = lay(r["route"], 7, 0)
        assert L.score == 15 == r["value"] and len(L.rows) == r["rows"] and mirror(r["route"]) == r["route"]
    # the 12 main paths with rows of 2 (section 4)
    twos = [r for r in rows if r.get("row_of_2")]
    assert collections.Counter(r["result"] for r in twos) == {"dead": 9, "open": 3}
    assert sorted(r["route"] for r in twos) == sorted(r["route"] for r in read(MIRROR / "paths_rows_of_2.jsonl") if r["V"] == 15)


def test_value15_list_continued_to_47_rows():
    paths = read(MIRROR / "paths_value15_42_to_47_rows.jsonl.gz")
    ver = read(DATA / "mirror_value15_42_to_47_rows_any_finish.jsonl.gz")
    earlier = {r["route"] for r in read(MIRROR / "paths_value15_to_41_rows.jsonl.gz")}
    assert [r["route"] for r in paths] == [r["route"] for r in ver] and len({r["route"] for r in paths}) == 8901
    assert not earlier & {r["route"] for r in paths}
    assert collections.Counter(r["rows"] for r in paths) == {42: 218, 43: 932, 44: 512, 45: 2082, 46: 1082, 47: 4075}
    assert collections.Counter((r["tool"], r["result"]) for r in ver) == {("search", "dead"): 8818, ("solver", "dead"): 83}
    assert all(r["cuts"] == 0 for r in ver if r["tool"] == "solver")
    assert [a["V"] for a in paths] == [b["value"] for b in ver]
    # two of the 46-row main paths have value 20: the two shortest of the value-20 list
    twenty = sorted(r["route"] for r in paths if r["V"] == 20)
    assert len(twenty) == 2 and all(r["V"] in (15, 20) for r in paths)
    assert twenty == sorted(r["route"] for r in read(MIRROR / "paths_value20_to_52_rows.jsonl") if r["rows"] == 46)
    assert sum("[4321]" in r["route"] for r in paths) == 1810
    for r in paths[::150] + [r for r in paths if r["V"] == 20]:
        L = lay(r["route"], 7, 0)
        assert L.score == r["V"] and len(L.rows) == r["rows"] and mirror(r["route"]) == r["route"]
    # three-letter joins; the only four-letter join is [4321], and only as the centre join
    for r in paths:
        joins = re.findall(r"\[(\d+)\]", r["route"])
        assert all(j in ("312", "231", "132", "213", "4321") for j in joins) and joins.count("4321") <= 1
        if "4321" in joins:
            half = r["route"].split("[4321]")
            assert len(half) == 2 and mirror(half[0]) == half[1]


def test_known_main_paths_of_5905_are_of_another_kind():
    known = [r for r in read(ROOT / "data" / "never_hop" / "known_5905_paths.jsonl") if "route" in r]
    assert len(known) == 91 and all(r["route"].count("[4321]") == 5 for r in known)
    assert min(r["rows"] for r in known) == 62 and max(r["rows"] for r in known) == 74


def test_set_symmetries():
    import symmetries
    table, names = symmetries.maps()
    assert table.shape == (10080, 720)
    order = lambda text: len(symmetries.symmetries(text, table, names))  # noqa: E731
    corpus = "66666[4321]66666[4321]66666[4321]66666"
    assert order("66666") == 20 and order(corpus) == 48
    # Issue 95. Two commuting involutions, the second with reversal, act freely on the 720 classes.
    group = [table[names.index(key)] for key in [("1234567", 0), ("1234576", 0), ("1432567", 1), ("1432576", 1)]]
    on = set(lay(corpus).cycles)
    assert len(on) == 120 and all(set(g[list(on)]) == on for g in group)
    orbits = {frozenset(g[c] for g in group) for c in range(720) if c not in on}
    assert len(orbits) == 150 and all(len(o) == 4 for o in orbits)
    assert (group[1][group[2]] == group[3]).all()
    assert symmetries.symmetries(SHORTEST_15, table, names) == [("1234567", 0), ("1635427", 1)]
    assert order("6646646646663[213]66[132]366646646664664666466466") == 1          # a step-up main path
    rows = read(MIRROR / "set_symmetries.jsonl")
    assert len(rows) == 19 and collections.Counter(r["value"] for r in rows) == {5: 14, 10: 3, 15: 2}
    for r in rows:
        assert order(r["route"]) == r["order"] > 2 and lay(r["route"], 7, 0).score == r["value"]
        assert (r["value"] == 5) == ("any_finish_by_solver" not in r)
        assert r["value"] == 5 or r["any_finish_by_solver"]["result"] == "dead"
    summary = json.load(open(MIRROR / "set_symmetries_summary.json"))
    by_order = collections.Counter()
    for counts in summary["by_list_and_order"].values():
        for k, v in counts.items():
            by_order[int(k)] += v
    assert summary["main_paths"] == 42400 == sum(by_order.values())
    assert by_order[1] == 986 and by_order[2] == 41395 and sum(v for k, v in by_order.items() if k > 2) == 19
    assert summary["text_not_palindrome_but_set_mirror_symmetric"] == {"known 5,905": 13, "pieces": 12}


def mirror_renaming(text):
    # Reversal must rename the starting permutation 1234567 to the reversed end.
    from superperm.perms import all_perms
    return [int(z) + 1 for z in all_perms(7)[lay(text).end][::-1]]


def test_value15_one_barred_symbol():
    rows = read(DATA / "mirror_value15_one_bar.jsonl")
    assert len(rows) == 122 and len({r["route"] for r in rows}) == 24
    assert all(r["result"] == "dead" and r["cuts"] == 0 and len(r["never_hop"]) == 1 for r in rows)
    slowest = max(rows, key=lambda r: r["seconds"])
    assert (slowest["route"], slowest["never_hop"], slowest["seconds"]) == (SHORTEST_15, [3], 3107.5)
    # one symbol of every pair that the mirror renaming swaps, and every symbol it keeps
    any_finish = {r["route"]: r for r in read(DATA / "mirror_value15_any_finish.jsonl.gz")}
    by_route = collections.defaultdict(set)
    for r in rows:
        by_route[r["route"]].add(r["never_hop"][0])
    for text, barred in by_route.items():
        rel = mirror_renaming(text)
        assert barred == {z for z in range(1, 8) if z <= rel[z - 1]}
    assert mirror_renaming(SHORTEST_15) == [1, 6, 3, 5, 4, 2, 7]          # symbol 3 is kept
    # the 24 are the 18 undecided main paths and six that the solver proved dead late
    undecided = {t for t, r in any_finish.items() if r["result"] == "open" and not r.get("row_of_2")}
    assert undecided <= set(by_route) and len(undecided) == V15_UNDECIDED
    assert all(any_finish[t]["result"] == "dead" for t in set(by_route) - undecided)


@needs_solver
def test_a_barred_case_again():
    pytest.importorskip("numba")
    import satfin
    hm, on, _ = satfin.full(SHORTEST_15, (6,))                         # symbol 7 never hops
    r = satfin.sat_finish(hm, on, 120)
    assert r["result"] == "dead" and r["cuts"] == 0


def test_value10_mirror_pairs():
    rows = read(DATA / "mirror_value10_pairs.jsonl")
    assert len(rows) == 46 and len({r["problem"] for r in rows}) == 39
    assert collections.Counter(r["result"] for r in rows) == V10_PAIRS
    for r in rows:
        L = lay(r["route"], 7, 0)
        assert L.score == 10 and len(L.rows) == r["rows"] and mirror(r["route"]) == r["route"]
    # two spellings of one main path: the same 1-cycles on the path
    groups = collections.defaultdict(list)
    for r in rows:
        groups[r["problem"]].append(r)
    for g in groups.values():
        assert len({frozenset(lay(r["route"], 7, 0).cycles) for r in g}) == 1 and len({r["result"] for r in g}) == 1
    assert sum(len(g) == 2 for g in groups.values()) == 7
    assert collections.Counter(g[0]["result"] for g in groups.values()) == {"dead": 12, "works": 2, "open": 25}
    # every finish is a checked string of 5,906 that is its own mirror image
    works = [r for r in rows if r["result"] == "works" and "string" in r]
    assert sorted(r["route"] for r in works) == V10_WORKS
    for r in works:
        w = build_string(r["route"], r["loops"], 7, 0)
        assert w == r["string"] and len(w) == 5906 and is_superpermutation(w, 7)
        assert w.translate(str.maketrans(w[:7], w[-7:][::-1])) == w[::-1]


def test_rows_of_2():
    paths = read(MIRROR / "paths_rows_of_2.jsonl")
    assert len(paths) == 385 and collections.Counter(r["V"] for r in paths) == {10: 373, 15: 12}
    earlier = set()
    for name in ("paths_value10_to_35_rows.jsonl.gz", "paths_value10_36_to_41_rows.jsonl.gz", "paths_value15_to_41_rows.jsonl.gz"):
        earlier |= {r["route"] for r in read(MIRROR / name)}
    kinds = collections.Counter()
    for r in paths:
        L = row_lengths(r["route"])
        assert mirror(r["route"]) == r["route"] and lay(r["route"], 7, 0).score == r["V"] and len(L) == r["rows"]
        assert r["route"] not in earlier and min(L) <= 2
        kinds[(r["V"], L.count(2), L.count(1))] += 1
    assert kinds == {(10, 2, 0): 332, (10, 4, 0): 2, (10, 0, 2): 39, (15, 2, 0): 12}
    ver = read(MIRROR / "verdicts_rows_of_2.jsonl.gz")
    assert collections.Counter((r["value"], len(r["never_hop"]), r["result"]) for r in ver) == {
        (10, 0, "dead"): 336, (10, 0, "open"): 37, (10, 1, "dead"): 1114, (10, 1, "open"): 5,
        (15, 0, "dead"): 12, (15, 1, "dead"): 36}


def test_step_ups():
    rows = read(DATA / "step_up.jsonl")
    undecided = {r["route"] for r in read(ROOT / "data" / "carry_finish" / "step_up_5906.jsonl") if r["plain_search"] == "open"}
    assert len(undecided) == 118 and {r["route"] for r in rows} <= undecided and len(rows) == 40
    assert collections.Counter(r["result"] for r in rows) == {"dead": 37, "open": 3}
    assert all(r["cuts"] == 0 and r["value"] == 15 and 36 <= r["rows"] <= 39 for r in rows)
    assert sorted(r["route"] for r in rows if r["result"] == "open") == [
        "666466466644666466466646663[312]646646666",
        "666466466644666466466646664664[132]5[312]46666",
        "666466466644666466466646664664[312]6[132]36666"]
    assert all(r["rows"] == 36 for r in rows if r["result"] == "open")

    # Two unrun texts have full negative verdicts in the mirror pass. A third is open in both.
    other = {r["route"]: r["result"] for r in read(DATA / "mirror_value15_any_finish.jsonl.gz") if not r.get("row_of_2")}
    remaining = undecided - {r["route"] for r in rows if r["result"] == "dead"}
    shared = remaining & other.keys()
    assert len(shared) == 3
    excluded = {t for t in shared if other[t] == "dead"}
    assert excluded == {"5666466646646664666466466646665", "6666466644666466646664466646666"}
    assert len(remaining - excluded) == 79
    assert len((remaining - excluded) | {t for t in other if other[t] == "open"}) == 96


def test_step_ups_with_one_barred_symbol():
    rows = read(DATA / "step_up_one_bar.jsonl.gz")
    dead = {r["route"] for r in read(DATA / "step_up.jsonl") if r["result"] == "dead"}
    undecided = {r["route"] for r in read(ROOT / "data" / "carry_finish" / "step_up_5906.jsonl") if r["plain_search"] == "open"}
    per = collections.Counter(r["route"] for r in rows)
    assert set(per) == undecided - dead and len(per) == 81 and len(rows) == 561
    assert collections.Counter(per.values()) == {7: 78, 5: 3}
    for t in per:
        symbols = set(range(1, 8))
        if mirror(t) == t:
            symbols = {z for z, image in enumerate(mirror_renaming(t), 1) if z <= image}
        assert {r["never_hop"][0] for r in rows if r["route"] == t} == symbols
    assert all(r["result"] == "dead" and r["cuts"] == 0 for r in rows)


def test_barred_pieces():
    rows = read(DATA / "pieces_value10_one_bar.jsonl.gz")
    ours = {(r["route"], r["never_hop"][0]): r["result"] for r in read(ROOT / "data" / "path_pieces" / "value10_barred.jsonl.gz")}
    assert len(ours) == 1757 and collections.Counter(ours.values()) == {"dead": 1036, "open": 721}
    assert len({(r["route"], r["never_hop"][0]) for r in rows}) == PIECES_RUN
    assert len(rows) == PIECES_RUN and all(r["result"] == "dead" for r in rows)
    assert collections.Counter(ours[(r["route"], r["never_hop"][0])] for r in rows) == PIECES_AGAINST_OURS


def test_a_barred_symbol_does_not_find_egans_finishes():
    """Section 8: Egan's 24-row main path has 8 published strings, all with symbol 5 never hopping."""
    rows = read(DATA / "egan_24_rows_one_bar.jsonl")
    text = "666646646636636646646666"
    assert all(r["route"] == text and r["limit_seconds"] == 240 and r["cuts"] == 0 for r in rows)
    assert {r["never_hop"][0]: r["result"] for r in rows} == {1: "open", 2: "dead", 3: "open", 5: "open", 7: "dead"}
    assert mirror_renaming(text) == [1, 4, 6, 2, 5, 3, 7]                  # 2 and 4, 3 and 6 are swapped
