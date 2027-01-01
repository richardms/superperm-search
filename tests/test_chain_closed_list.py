"""Every closed chain to 40 rows with no symmetry asked (issue 112, section 3.16 of docs/chain_parts.md)."""
import collections
import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
for sub in ("experiments/chain_parts", "experiments/every_path"):
    if str(ROOT / sub) not in sys.path:
        sys.path.insert(0, str(ROOT / sub))

import numpy as np  # noqa: E402

import chain_beside  # noqa: E402
import closed_chains  # noqa: E402
import parts  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

DATA = ROOT / "data" / "chain_parts"
COUNTS = json.loads((DATA / "closed_chains_counts.json").read_text())
SHORT = "36636664666466466646646664666"                       # 29 rows, value 11: the shortest chain of the list


def stored():
    with gzip.open(DATA / "closed_chains_to_40.jsonl.gz", "rt") as fh:
        return [json.loads(x) for x in fh]


def test_the_lister_to_30_rows(tmp_path):
    found, nodes = closed_chains.closing_paths(30, 10)
    assert (len(found), nodes) == (207, 9_730_794)
    assert collections.Counter((how, cv) for _, _, _, how, cv in found) == {("321", 10): 120, ("321", 11): 87}
    for text, rows, value, how, chain_value in found:
        k = lay(text, 7, 0)
        assert (len(k.rows), int(k.score), bool(k.closes)) == (rows, value, True) and chain_value == value
    listed = tmp_path / "listed.jsonl"
    listed.write_text("".join(json.dumps(dict(route=t, rows=m, value=v, closes_by=how, chain_value=cv)) + "\n"
                              for t, m, v, how, cv in found))
    chains = closed_chains.classes([listed])
    assert [(d["chain"], d["rows"], d["chain_value"]) for d in chains] == [
        (SHORT, 29, 11),
        ("44664664666466466646646664666", 29, 11),
        ("336646664666466466646664664666", 30, 10),
        ("366466646646664666466446663666", 30, 10),
    ]
    # the stored list begins with the same chains
    short = [d for d in stored() if d["rows"] <= 30]
    assert sorted(d["chain"] for d in short) == sorted(d["chain"] for d in chains)
    assert all(not d["in_catalogue"] and d["stranded"] == 0 for d in chains)


def test_one_text_for_a_chain_and_its_mirror_image():
    for d in stored()[::97]:
        text = d["chain"]
        closing = "321"                                        # the stored text is cut at a join of three letters
        turned = closed_chains.turns(text, closing)
        assert len(turned) == d["rows"] - d["four_letter_joins"] and text in turned
        assert closed_chains.canonical(text) == text == min(turned + closed_chains.turns(mirror(text), closing))
        for other in (turned[len(turned) // 2], mirror(turned[-1])):
            k = lay(other, 7, 0)
            assert k.closes and int(k.score) == d["chain_value"]
            assert closed_chains.canonical(other) == text


def test_the_stored_list():
    chains = stored()
    assert len(chains) == len({d["chain"] for d in chains}) == 3059 == COUNTS["list"]["chains"]
    assert collections.Counter(d["chain_value"] for d in chains) == {10: 2797, 11: 154, 12: 87, 13: 3, 14: 15, 15: 3}
    assert sum(d["in_catalogue"] for d in chains) == 28 == COUNTS["list"]["in_catalogue"]
    assert sum(d["stranded"] == 0 for d in chains) == 1123 == COUNTS["list"]["strand_nothing"]
    assert collections.Counter(d["four_letter_joins"] for d in chains) == {0: 2186, 1: 792, 2: 80, 3: 1}
    assert min(d["rows"] for d in chains) == 29 and max(d["rows"] for d in chains) == 40
    for d in chains[::53]:
        k = lay(d["chain"], 7, 0)
        assert k.closes and int(k.score) == d["chain_value"] and len(k.rows) == d["rows"]
        assert closed_chains.stranded(d["chain"]) == (d["cycles"], d["stranded"]) == (len(set(k.cycles)), d["stranded"])
        # value = 1-cycles - 5 x (joins + four-letter joins); a closed chain has as many joins as rows
        assert d["chain_value"] == d["cycles"] - 5 * (d["rows"] + d["four_letter_joins"])


def test_the_counts_add_up():
    lines = collections.Counter()
    with gzip.open(DATA / "closed_chains_verdicts.jsonl.gz", "rt") as fh:
        for x in fh:
            d = json.loads(x)
            lines[d["run"], d["result"]] += 1
    runs = [k for k in COUNTS if "by_value" in COUNTS[k] and k.startswith("level")]
    assert len(runs) == 4
    for name in runs:
        c = COUNTS[name]
        assert c["main_paths"] == c["fail_the_first_test"] + c["dead"] and c["open"] == c["works"] == 0
        assert lines[name, "dead"] == c["dead"]
        for key in ("chains", "main_paths", "fail_the_first_test", "dead"):
            assert sum(r[key] for r in c["by_value"]) == c[key]
    assert COUNTS["level15_wide"]["chains"] == 3052 and COUNTS["level15_wide"]["main_paths"] == 9_690_246
    assert COUNTS["level20_record_make_more_rows"]["chains"] == 3059
    assert COUNTS["level20_record_make_more_rows"]["main_paths"] == 6_236_881
    for name in ("pairs_values_add_up_to_26", "pairs_values_10_and_11"):
        c = COUNTS[name]
        assert c["structures"] == (c["fail_the_first_test"] + c["leave_the_shared_cycle_from_one_permutation"]
                                   + c["dead"]) and c["open"] == c["works"] == 0
        assert lines[name, "dead"] == c["dead"]
    samples = COUNTS["level10_samples"]["samples"]
    assert len(samples) == 3 and all(c["open"] == c["works"] == 0 for c in samples)
    assert lines["level10_samples", "dead"] == sum(c["dead"] for c in samples) == 842 + 1718 + 1445
    assert {result for run, result in lines if run != "alone_with_loops"} == {"dead"}


def test_a_chain_alone_with_loops():
    c = COUNTS["alone_with_loops"]
    chains = {d["chain"]: d for d in stored()}
    lines = []
    with gzip.open(DATA / "closed_chains_verdicts.jsonl.gz", "rt") as fh:
        for x in fh:
            d = json.loads(x)
            if d["run"] == "alone_with_loops":
                lines.append(d)
    # one line for every chain whose value is a multiple of 5, as `closed_chains.alone` gives them
    paths = closed_chains.alone(stored())
    assert sorted(d["chain"] for d in lines) == sorted(p["route"] for p in paths) and len(lines) == 2800 == c["chains"]
    assert collections.Counter(d["value"] for d in lines) == {10: 2797, 15: 3}
    assert all(chains[d["chain"]]["stranded"] == d["stranded"] for d in lines)
    assert (c["strands_a_1_cycle"], c["dead_by_search"], c["dead_in_3_13"]) == (1781, 686, 9)
    assert c["dead_by_the_SAT_finisher"] + c["open"] == 324 and c["works"] == c["not_run"] == 0
    dead = c["strands_a_1_cycle"] + c["dead_by_search"] + c["dead_in_3_13"] + c["dead_by_the_SAT_finisher"]
    assert collections.Counter(d["result"] for d in lines) == {"dead": dead, "open": c["open"]}
    # a chain that strands a 1-cycle is dead, and the search says so at once
    assert all(d["result"] == "dead" and d["tool"] == "settle" for d in lines if d["stranded"])
    assert sum(1 for d in lines if d["stranded"]) == 1781
    # what stays open: chains of value 10 that repeat no unit
    left = [d for d in lines if d["result"] == "open"]
    assert all(d["value"] == 10 and not chains[d["chain"]]["in_catalogue"] for d in left)
    assert all(d["result"] == "dead" for d in lines if d["value"] == 15)
    # the search on one short chain: the first of the list that strands a 1-cycle
    from superperm.forest import settle
    first = next(d for d in lines if d["stranded"])
    assert settle(first["chain"], 7, 0, 1000)[0] == "dead"


def test_a_shared_cycle_counts_once_in_the_first_test():
    """Codex's regression test (pull request 123): loop 374 is the only one that brings 1-cycle 38, and it hangs on
    1-cycle 254, which the main path and the chain share; the compiled test counted 254 twice and failed the case"""
    chain = lay("364666466646646664666466466366636663666", 7, 0)
    path = lay("5[312]4666466466646666", 7, 2368)
    assert set(chain.cycles) & set(path.cycles) == {254}
    item = (np.array(chain.cycles), np.array(parts.exits_of(chain)), chain)
    rows, use, _ = parts.tree_problem(path, [item])
    assert list(use[(rows == 38).any(axis=1)]) == [374]
    cm, hits_c, bar_c = chain_beside.chain_arrays(item)
    through, tc = chain_beside.loop_tables()
    assert chain_beside.first_test(np.array(path.cycles), np.array(parts.exits_of(path)), cm, hits_c, bar_c, through,
                                   tc, np.empty_like(hits_c), np.empty_like(bar_c), np.empty_like(cm))


def test_main_paths_beside_the_shortest_chain():
    # T = 20 with the 29-row chain of value 11: main paths of value 15 of the record's make with up to 34 rows
    totals, lines = chain_beside.beside_one(SHORT, 15, 34, "record", check=10**6)
    assert totals == {"main paths": 7820, "sharing a 1-cycle": 460, "fails the first test": 7802, "dead": 18}
    assert not any(d["touching"] for d in lines)
    again, none = chain_beside.beside_one(SHORT, 15, 34, "record", only_shared=True)
    assert again == {"main paths": 7820, "sharing a 1-cycle": 460, "fails the first test": 460} and none == []
    assert len(lines) == 18 and all(d["result"] == "dead" and d["value"] == 15 for d in lines)
    assert all(lay(d["route"], 7, 0).score == 15 for d in lines)


def test_replay_restart_keeps_distinct_settings():
    pending = chain_beside.pending_replays
    old = dict(chain=SHORT, T=20, K=15, mmax=34, make="record",
               totals={"main paths": 7820, "sharing a 1-cycle": 460, "fails the first test": 460})
    longer = dict(old, mmax=40)
    wide = dict(old, make="wide")
    todo = [old, longer, wide, longer]
    assert list(pending(todo, [old], 0, 1, True)) == [longer, wide]
    assert list(pending(todo, [old], 1, 2, True)) == [longer]
    assert list(pending([old], [old], 0, 1, False)) == [old]
    legacy_full = dict(old, totals={"main paths": 7820, "sharing a 1-cycle": 460,
                                    "fails the first test": 7802, "dead": 17, "open": 1})
    assert list(pending([old], [legacy_full], 0, 1, False)) == []
    full = dict(legacy_full, only_shared=False)
    assert list(pending([old], [full], 0, 1, False)) == []
    assert list(pending([old], [full], 0, 1, True)) == [old]
    partial = dict(old, totals={"main paths": 7820, "sharing a 1-cycle": 460, "fails the first test": 459})
    for scope in (True, False):
        assert list(pending([old], [partial], 0, 1, scope)) == [old]


def test_two_chains_and_no_main_path():
    chains = [d for d in stored() if d["chain_value"] == 13]
    assert len(chains) == 3
    pairs, rows = chain_beside.fit(chains, [26])
    assert pairs == 6 and len(rows) == 1
    assert (rows[0]["placements"], rows[0]["touching"], rows[0]["a"] == rows[0]["b"]) == (1, 0, True)
    (row, totals, lines), = chain_beside.decide_pairs(rows)
    assert totals == {"structures": 1, "sharing a 1-cycle": 0, "fails the first test": 1} and lines == []
    c26, c21 = COUNTS["pairs_values_add_up_to_26"], COUNTS["pairs_values_10_and_11"]
    assert (c26["pairs_of_chains"], c26["pairs_that_fit"], c26["structures"], c26["fail_the_first_test"]) == (
        1773, 27, 105, 105)
    assert (c21["pairs_of_chains"], c21["pairs_that_fit"], c21["structures"], c21["structures_sharing_one_cycle"],
            c21["fail_the_first_test"], c21["leave_the_shared_cycle_from_one_permutation"], c21["dead"]) == (
        430738, 11815, 21129, 550, 20785, 338, 6)


def by_every_symmetry(row) -> int:
    """the different structures of a row of `fit`, by moving both walks with each of the 10,080 symmetries"""
    _, rev, on1 = parts.actions(7)
    keys = np.random.default_rng(3).integers(1, 2**63, (2, on1.shape[1]), dtype=np.int64).astype(np.uint64)
    first = chain_beside.walk_names(np.array(lay(row["a"], 7, 0).cycles), on1, rev, keys)
    CH = parts.Chains(row["b"], mirrored=True)
    own = np.array(sorted(lay(row["b"], 7, 0).cycles))
    found = set()
    for k in row["k"]:
        m = np.zeros(on1.shape[1], bool)
        m[on1[k][own]] = True
        for i in CH.walks[m.tobytes()]:
            second = chain_beside.walk_names(np.array(CH.items[i][2].cycles), on1, rev, keys)
            lo, hi = np.minimum(first, second), np.maximum(first, second)
            j = np.lexsort((hi, lo))[0]
            found.add((int(lo[j]), int(hi[j])))
    return len(found)


def test_each_structure_once():
    """a chain with a symmetry of its own meets a second chain in the same way under each of its symmetries"""
    three, four = dict(chain="66666", chain_value=5), dict(chain="4666466646664666", chain_value=8)
    for chains, total, sets, touching, structures, shared in (
            ([three], 10, 383, 40, 66, 5),                    # two whole 3-cycles
            ([four], 16, 72, 0, 13, 0),                       # two 16-row chains: the 13 classes of section 3.5
            ([three, dict(chain=SHORT, chain_value=11)], 16, 1140, 320, 126, 32)):
        pairs, rows = chain_beside.fit(chains, [total])
        assert pairs == 1 and (rows[0]["placements"], rows[0]["touching"]) == (sets, touching)
        (row, totals, lines), = chain_beside.decide_pairs(rows, count_only=True)
        assert totals == {"structures": structures, "sharing a 1-cycle": shared} and lines == []
        if len(chains) == 1:
            assert by_every_symmetry(rows[0]) == structures


def test_closing_a_stored_string():
    for name, heaviest, back in (("strings_5905.txt", 4, 6), ("strings_5906.txt", 3, 6),
                                 ("strings_5907.txt", 4, 4), ("strings_5908.txt", 2, 3)):
        with open(ROOT / "data" / "corpus" / "first_corpus" / name) as fh:
            assert closed_chains.closing_weight(fh.readline().strip()) == (heaviest, back)


def test_the_replay_of_the_first_test():
    """Every main path that shares a 1-cycle with its chain, run again with the corrected test: nothing was hidden."""
    r = COUNTS["first_test_replay"]
    assert (r["reference_check"]["chains"], r["reference_check"]["chains_that_differ"]) == (201, 0)
    assert [(x["chains"], x["sharing_a_1_cycle"], x["pass_with_the_corrected_test"]) for x in r["runs"]] == [
        (2851, 1417043, 1458), (3059, 87407, 0), (1, 173426, 0)]
    assert all(x["pass_only_with_the_corrected_test"] == 0 for x in r["runs"])
    assert [x["result"] for x in r["samples"][2]["the_six"]] == ["dead"] * 6
