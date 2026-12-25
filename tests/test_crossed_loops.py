"""Loops crossed three times and interleaved pairs (issue 117): the n = 6 strings, the two rules for one walk,
the lists and the stored counts."""
import collections
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
for sub in ("experiments/crossed_loops", "experiments/chain_parts", "experiments/sat_finish",
            "experiments/mirror_finish"):
    if str(ROOT / sub) not in sys.path:
        sys.path.insert(0, str(ROOT / sub))

import cross_lister  # noqa: E402
import cross_small  # noqa: E402
import crossed  # noqa: E402
import parts  # noqa: E402
import read_back  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import _perm, lay  # noqa: E402

DATA = ROOT / "data" / "crossed_loops"
COUNTS = json.loads((DATA / "counts.json").read_text())
# the middle that every known main path of 5,905 shares (58 rows, value 15)
PAIRS_CHECKED = 13_654                                        # pairs of loops that meet twice, on the four main paths
MIDDLE = "6666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666"


def stored_strings():
    return [json.loads(x) for x in (DATA / "strings_n6.jsonl").read_text().splitlines()]


def test_a_crossed_loop_gives_strings_at_n6():
    res = cross_small.run(6, 2, 4)
    want = COUNTS["n6_value2_to_4_rows"]
    assert res["main_paths"] == want["main_paths"] == 10
    assert res["counts"] == want["results"] == {"not one walk": 40, "works": 16, "no crossing loop": 3}
    assert len(res["works"]) == want["main_paths_with_a_string"] == 7
    stored = [s for s in stored_strings() if "crossing_loop" in s]
    assert [w["route"] for w in res["works"]] == [s["route"] for s in stored]
    assert res["works"][0]["string"] == stored[0]["string"] and stored[0]["route"] == "55"


def test_two_interleaved_loops_give_strings_at_n6():
    res = cross_small.run(6, 2, 4, twice=True)
    want = COUNTS["n6_interleaved_value2_to_4_rows"]
    assert res["main_paths"] == want["main_paths"] == 10
    assert res["counts"] == want["results"] == {"works": 240}
    assert len(res["works"]) == want["main_paths_with_a_string"] == 10
    stored = [s for s in stored_strings() if "loops_met_twice" in s]
    assert [(w["route"], w["loops_met_twice"]) for w in res["works"]] == [(s["route"], s["loops_met_twice"])
                                                                           for s in stored]
    first = res["works"][0]
    assert first["route"] == "55" and first["loops_met_twice"] == [4, 18] and first["length"] == 875
    assert first["string"] == stored[0]["string"]


def test_stored_strings_are_valid_and_are_no_trees():
    t = tables(6)
    perms, place, index = _perm(6)
    lo = int(perms.min())
    for s in stored_strings():
        w = s["string"]
        assert len(w) == s["length"] == (874 if "crossed_loop" in s else 875) and is_superpermutation(w, 6)
        assert parts.build(s["route"], [], s["loops"], 6, 0) == w
        # read without the tools: the visits of the 1-cycles and the steps of three and four letters
        arr = np.array([int(ch) - 1 + lo for ch in w])
        seq = [int(index[arr[i:i + 6] @ place]) for i in range(len(arr) - 5) if len(set(arr[i:i + 6].tolist())) == 6]
        assert len(seq) == len(set(seq)) == 720
        where = [i for i in range(len(arr) - 5) if len(set(arr[i:i + 6].tolist())) == 6]
        steps = collections.Counter(b - a for a, b in zip(where, where[1:]))
        visits = 1 + sum(1 for a, b in zip(seq, seq[1:]) if t.cyc[a] != t.cyc[b])
        breaks = visits - t.n_cycles
        assert steps[1] + steps[2] + steps[3] + steps[4] == 719
        assert len(w) == 720 + 120 + 6 - 2 + breaks + steps[3] + 2 * steps[4]
        # every loop one break; the crossed loop three, the two loops of an interleaved pair two each
        assert breaks == len(s["loops"]) + 2
        # a main path with loops reads as excursions of four 1-cycles each; this string does not
        sizes = {size for size, level in read_back.read(w, 6)["excursions"]}
        assert sizes != {4}


def test_the_strings_at_n7_that_are_no_trees():
    from mirror import setup
    from superperm.routes import mirror as mirror_text

    t = tables(7)
    perms, place, index = _perm(7)
    lo = int(perms.min())
    stored = [json.loads(x) for x in (DATA / "strings_n7.jsonl").read_text().splitlines()]
    assert stored and stored[0]["route"] == "66663664666466466646636666"
    for s in stored:
        w, text = s["string"], s["route"]
        assert len(w) == s["length"] == 5908 - s["T"] // 5 and is_superpermutation(w, 7)
        assert parts.build(text, [], s["loops"]) == w
        assert mirror_text(text) == text and s["T"] == s["value"] - 12
        kM = lay(text, 7, 0)
        root = np.zeros(t.n_cycles, bool)
        root[kM.cycles] = True
        a, b = s["loops_met_twice"]
        assert int(root[t.tc_cycles[a]].sum()) == int(root[t.tc_cycles[b]].sum()) == 2
        D, why = setup(text)
        assert int(D["sq"][a]) == b                           # the two loops are mirror images of each other
        # read without the tools: two breaks more than whole 2-cycles, and excursions that are no loops
        arr = np.array([int(ch) - 1 + lo for ch in w])
        where = [i for i in range(len(arr) - 6) if len(set(arr[i:i + 7].tolist())) == 7]
        seq = [int(index[arr[i:i + 7] @ place]) for i in where]
        assert len(seq) == len(set(seq)) == 5040
        steps = collections.Counter(y - x for x, y in zip(where, where[1:]))
        breaks = 1 + sum(1 for x, y in zip(seq, seq[1:]) if t.cyc[x] != t.cyc[y]) - t.n_cycles
        assert breaks == len(s["loops"]) + 2
        assert len(w) == 5040 + 720 + 5 + breaks + steps[3] + 2 * steps[4]
        assert {size for size, level in read_back.read(w, 7)["excursions"]} != {5}


def test_a_loop_and_its_mirror_image_in_the_wider_form():
    import cross_mirror
    from mirror import setup

    text = "66663664666466466646636666"                     # the palindrome of the string of 5,908
    D, why = setup(text)
    t = tables(7)
    root = np.zeros(t.n_cycles, bool)
    root[lay(text, 7, 0).cycles] = True
    cases = list(cross_mirror.pair_cases(D))
    strict = [(q, q2) for q, q2, pr in cases if not isinstance(pr, str)]
    assert (124, 627) in strict and len(strict) == 13
    assert collections.Counter(pr for q, q2, pr in cases if isinstance(pr, str)) == {"not one walk": 45}
    seen = collections.Counter()
    wide = set()
    for q, q2, new, pr in cross_mirror.wider_cases(D):
        on_path = int(root[t.tc_cycles[q]].sum())
        assert on_path <= 2 and len(new) == 4 and int(D["sq"][q]) == q2 and not root[list(new)].any()
        assert set(new) <= set(int(c) for c in t.tc_cycles[q])
        assert not set(new) & {int(D["sr"][c]) for c in new}   # the image brings four others
        seen[on_path, pr if isinstance(pr, str) else "search"] += 1
        if on_path == 2 and not isinstance(pr, str):
            wide.add((q, q2))
    # with two 1-cycles on the palindrome the wider form is the strict form before the walk rule: 13 + 45 pairs
    assert set(strict) <= wide and len(wide) == 58
    assert seen == {(2, "search"): 58, (1, "search"): 355, (0, "search"): 3006, (0, "first"): 39}
    # the stored counts of the wider runs: no cover at all, nothing open
    for run in ("n7_symmetric_wider_value17_to_45_rows", "n7_symmetric_wider_value17_46_to_61_rows",
                "n7_symmetric_wider_value22_27_to_61_rows"):
        c = COUNTS[run]
        assert set(c["cases_by_result"]) == {"fail the first test", "no mirror-symmetric finish"}
        assert sum(c["cases_by_result"].values()) == c["cases"]
    assert COUNTS["n7_symmetric_wider_value17_46_to_61_rows"]["palindromes"] == 33075
    assert not any(r["works"] for r in COUNTS["n7_symmetric_pairs_value7_to_19_rows"]["runs_by_result"].values())


def test_the_longer_searches_on_the_open_cases():
    c = COUNTS["n7_symmetric_pairs_value12_open_cases"]
    first = COUNTS["n7_symmetric_pairs_value12_17_to_45_rows"]
    assert c["cases"] == first["results"]["open"] == 102
    assert c["no_symbol_barred"] == {"dead": 56, "open": 45, "works": 1}
    assert c["one_symbol_barred"] == {"dead": 86, "open": 15, "works": 1}
    assert c["open_in_both"] + c["open_without_a_bar_and_dead_in_the_three_families"] == 45
    assert sum(c["open_by_rows"].values()) == 45
    lines = [json.loads(x) for x in gzip.open(DATA / "open_cases_value12.jsonl.gz", "rt")]
    assert len(lines) == c["lines"]
    key = lambda d: (d["route"], tuple(d["loops_met_twice"]))   # noqa: E731
    free = {key(d): d for d in lines if d["search"] == "no symbol barred"}
    assert len(free) == 155 and all(d["barred"] == [] for d in free.values())
    assert collections.Counter(d["result"] for d in free.values() if d["first_pass"] == "open") == c["no_symbol_barred"]
    # a case that the first pass refuted is refuted again
    assert all(d["result"] == "dead" for d in free.values() if d["first_pass"] == "dead")
    # both searches find the stored string and no other case
    works = {key(d) for d in lines if d["result"] == "works"}
    stored = [json.loads(x) for x in (DATA / "strings_n7.jsonl").read_text().splitlines()]
    assert works == {(s["route"], tuple(s["loops_met_twice"])) for s in stored} and len(stored) == 1
    barred = collections.defaultdict(list)
    for d in lines:
        if d["search"] == "one symbol barred":
            barred[key(d)].append(d)
    assert set(barred) == set(free)
    assert all(len(v) == 3 or any(d["result"] == "works" for d in v) for v in barred.values())


def test_wider_includes_the_stored_six_symbol_crossings():
    # Codex, pull request 121: at n = 6 the crossed loop brings two new 1-cycles, not three
    for record in stored_strings():
        if "crossing_loop" not in record:
            continue
        path = lay(record["route"], 6, 0)
        t = tables(6)
        root = set(path.cycles)
        q = record["crossing_loop"]
        expected = set(t.tc_cycles[q]) - root
        assert len(expected) == 2
        matches = [(new, on, barred) for loop, new, on, barred in crossed.wider_cases(path, 6) if loop == q]
        ((new, on, barred),) = matches
        assert set(new) == expected
        assert crossed.wider_problem(on, barred, q, new, 6) is not None


def test_the_wider_form_gives_874_at_n6():
    # the crossed loop has no 1-cycle on the main path: ordinary loops bring the three that it does not bring
    text = "5553553555"
    t = tables(6)
    kM = lay(text, 6, 0)
    assert int(kM.score) == 6 and len(kM.rows) == 10
    stored = {(s["crossed_loop"], tuple(s["new"])): s for s in stored_strings() if "crossed_loop" in s}
    assert sorted(stored) == [(8, (42, 82)), (21, (28, 79))]
    cases = list(crossed.wider_cases(kM, 6))
    assert len(cases) == 668
    for q, new, on, barred in cases:
        if (q, tuple(new)) not in stored:
            continue
        assert not on[t.tc_cycles[q]].any()
        hm, use, on2 = crossed.wider_problem(on, barred, q, new, 6)
        res, chosen, tool, steps = parts.decide(hm, on2, 2e5, 20.0, 1)
        assert res == "works"
        loops = sorted(int(use[o]) for o in chosen) + [q]
        w = parts.build(text, [], loops, 6, 0)
        assert w == stored[(q, tuple(new))]["string"] and len(w) == 874 and is_superpermutation(w, 6)
    want = COUNTS["n6_wider_value6_to_23_rows"]
    assert want["results"]["works"] == 2 and want["main_paths_with_a_string"] == 1 and want["main_paths"] == 228


def order_rule(n, text):
    """-> (the loops that the rule lets through, those that the walk lets through)"""
    t = tables(n)
    kM = lay(text, n, 0)
    base = crossed.path_walk(kM, n)
    pos, cur, i = {}, kM.start, 0
    while True:
        pos[cur] = i
        if cur == kM.end:
            break
        cur, i = int(base[cur]), i + 1
    good, bad, root, ex = crossed.crossing_loops(kM, n)
    barred = set(int(q) for q in t.tc[np.array(ex)])
    by_rule, three = [], 0
    for q in np.flatnonzero(root[t.tc_cycles].sum(axis=1) == 3):
        if int(q) in barred:
            continue
        three += 1
        exits = [int(e) for e in t.tc_exits[q]]
        of = {int(t.cyc[e]): e for e in exits}
        ring, e = [], exits[0]
        for _ in exits:                                       # the 1-cycles of the loop in the order it walks them
            ring.append(e)
            e = of[int(t.cyc[t.w2[e]])]
        met = [pos[e] for e in ring if root[t.cyc[e]]]
        k = met.index(min(met))
        if met[k:] + met[:k] == sorted(met):
            by_rule.append(int(q))
    assert len(by_rule) + bad == three
    return by_rule, good


def test_one_walk_when_the_order_along_the_walk_is_the_order_around_the_loop():
    for n, text, n_good in ((6, "55", 2), (6, "5535", 3), (7, "66664666466466646666", 0), (7, MIDDLE, 14)):
        by_rule, good = order_rule(n, text)
        assert by_rule == good and len(good) == n_good


def test_resume_preserves_recorded_crossings_and_fills_gaps(tmp_path):
    # Codex, pull request 122
    route = "6666466646664664466466646664636663666466646646664664666466446646666"
    inp, out = tmp_path / "in.jsonl", tmp_path / "out.jsonl"
    inp.write_text(json.dumps(dict(route=route, rows=67, value=27)) + "\n")
    expected = crossed.strict(route, 1000, 0)
    assert len(expected) == 15
    # Preserve a saved open verdict even if a new search could decide it.
    saved = dict(expected[1], result="open")
    out.write_text(json.dumps(saved))
    args = ["crossed.py", "strict", str(inp), str(out), "1000", "0"]
    crossed.main(args)
    complete = out.read_text()
    assert list(map(json.loads, complete.splitlines())) == [saved, expected[0], *expected[2:]]
    crossed.main(args)
    assert out.read_text() == complete


def test_resume_detects_missing_wider_cover(tmp_path):
    # Codex, pull request 122
    inp, out = tmp_path / "in.jsonl", tmp_path / "out.jsonl"
    inp.write_text("")
    partial = json.dumps(dict(route="66", counts={"cover, not one walk": 1})) + "\n"
    out.write_text(partial)
    with np.testing.assert_raises_regex(ValueError, "incomplete wider output"):
        crossed.main(["crossed.py", "wider", str(inp), str(out), "1000", "0"])
    assert out.read_text() == partial


def test_resume_of_the_interleaved_run(tmp_path):
    # a main path of value 22 with three pairs that pass the first test: a counts line and three lines
    route = "6666466646666[4321]6666466466646664664666466646366646666"
    inp, out = tmp_path / "in.jsonl", tmp_path / "out.jsonl"
    inp.write_text(json.dumps(dict(route=route, rows=50, value=22)) + "\n")
    args = ["crossed.py", "twice", str(inp), str(out), "1000", "0"]
    crossed.main(args)
    complete = out.read_text()
    rows = list(map(json.loads, complete.splitlines()))
    assert rows[0]["counts"] == {"dead": 3} and [r["result"] for r in rows[1:]] == ["dead"] * 3
    crossed.main(args)                                        # nothing left to do
    assert out.read_text() == complete
    out.write_text("".join(x + "\n" for x in complete.splitlines()[:3]))
    with np.testing.assert_raises_regex(ValueError, "incomplete twice output"):
        crossed.main(args)


def test_two_loops_that_meet_twice_are_one_walk_when_they_alternate():
    pairs = 0
    for n, text, n_good in ((6, "55", 20), (6, "5535", None), (7, "66664666466466646666", None), (7, MIDDLE, None)):
        t = tables(n)
        kM = lay(text, n, 0)
        loops, root, ex, base = crossed.twice_loops(kM, n)
        good = 0
        for i, (q1, a1, b1, new1) in enumerate(loops):
            for q2, a2, b2, new2 in loops[i + 1:]:
                if new1 & new2:
                    continue
                pairs += 1
                alternate = a1 < a2 < b1 < b2 or a2 < a1 < b2 < b1
                assert crossed.one_walk(kM, base, [q1, q2], 2 * (t.tc_cycles.shape[1] - 2), n) == alternate
                good += alternate
            assert not crossed.one_walk(kM, base, [q1], t.tc_cycles.shape[1] - 2, n)       # never alone
        assert n_good is None or good == n_good
        assert good == sum(1 for _ in crossed.interleaved_cases(kM, n))         # no 1-cycle is stranded here
    assert pairs == PAIRS_CHECKED


def test_the_largest_values_at_n6():
    joins, rows = cross_small.make(6, "wide")
    assert cross_small.main_paths(6, 8, 20, joins, rows)[0] == COUNTS["n6_largest_value"]["value8"]
    assert cross_small.main_paths(6, 9, 22, joins, rows)[0] == []
    assert cross_small.main_paths(6, 6, 10, joins, rows)[0] == ["5553553555"]


def test_the_list_of_value_22_and_its_first_verdicts():
    found, hist, nodes, gain = cross_lister.grow(50, 22, ["321", "4321"], [6, 4, 3])
    want = COUNTS["n7_strict_value22_to_50_rows"]
    assert sum(a[0] for a in hist.values()) == want["listing"]["listed"] == 1373
    assert len(found) == want["listing"]["kept"] == want["main_paths"] == 267
    wide = cross_lister.grow(50, 22, ["321", "4321"], [6, 4, 3], wider=True)[0]
    assert len(wide) == COUNTS["n7_wider_value22_to_50_rows"]["listing"]["kept"] == 325
    stored = collections.defaultdict(list)
    with gzip.open(DATA / "verdicts.jsonl.gz", "rt") as fh:
        for x in fh:
            d = json.loads(x)
            if d["run"] == "n7_strict_value22_to_50_rows":
                stored[d["route"]].append((d.get("crossing_loop"), d["result"]))
    assert set(stored) == {text for text, value, rows, ns in found}
    for text in sorted(stored)[:3]:
        lines = crossed.strict(text, 2e5, 30.0)
        assert [(ln.get("crossing_loop"), ln["result"]) for ln in lines] == stored[text]
        assert all(ln["T"] == 10 and ln["value"] == 22 for ln in lines)


def test_the_interleaved_list_of_value_22_and_its_first_verdicts():
    found = cross_lister.grow(50, 22, ["321", "4321"], [6, 4, 3], stranded=8)[0]
    want = COUNTS["n7_interleaved_value22_to_50_rows"]
    assert len(found) == want["listing"]["kept"] == want["main_paths"] == 1295
    stored, cases = {}, collections.defaultdict(list)
    with gzip.open(DATA / "verdicts.jsonl.gz", "rt") as fh:
        for x in fh:
            d = json.loads(x)
            if d["run"] == "n7_interleaved_value22_to_50_rows":
                if "counts" in d:
                    stored[d["route"]] = d["counts"]
                else:
                    cases[d["route"]].append((d["loops_met_twice"], d["result"]))
    assert set(stored) == {f[0] for f in found}
    assert sum(1 for c in stored.values() if c) == want["main_paths_with_a_pair"] == 297
    for text in sorted(text for text, c in stored.items() if c)[:3]:
        cnt, lines = crossed.interleaved(text, 2e5, 30.0)
        assert cnt == stored[text]
        assert [(ln["loops_met_twice"], ln["result"]) for ln in lines] == cases[text]
        assert all(ln["T"] == 10 and ln["value"] == 22 for ln in lines)


def test_counts_are_the_tallies_of_the_stored_verdicts():
    tally = collections.defaultdict(collections.Counter)
    cases = collections.defaultdict(collections.Counter)
    routes = collections.defaultdict(set)
    # the checks of the pairs run and of value 12 are Codex's, pull request 120
    pair_run = "n7_pairs_value14_19_to_44_rows"
    pair_rows = collections.Counter()
    with gzip.open(DATA / "verdicts.jsonl.gz", "rt") as fh:
        for x in fh:
            d = json.loads(x)
            if d["run"] == pair_run:
                assert len(lay(d["route"], 7, 0).rows) == d["rows"]
                pair_rows[d["rows"]] += 1
            routes[d["run"]].add(d["route"])
            if "counts" in d:
                tally[d["run"]].update(d["counts"])
            elif "interleaved" in d["run"]:
                cases[d["run"]][d["result"]] += 1             # also in the counts of its main path
            elif "wider" in d["run"]:
                tally[d["run"]]["covers found"] += 1
            else:
                tally[d["run"]][d["result"]] += 1
    for run, c in COUNTS.items():
        if run.startswith("n7") and "results" in c:
            assert dict(tally[run]) == c["results"], run
            assert len(routes[run]) == c["main_paths"], run
            if "interleaved" in run:
                rest = {k: v for k, v in c["results"].items() if k != "first test"}
                assert dict(cases[run]) == rest, run
    assert max(pair_rows) == COUNTS[pair_run]["max_rows"] == 45
    assert pair_rows[45] == 1
    short = tally["n7_strict_value12_to_24_rows"]
    assert (short["dead"], short["open"]) == (2, 162)
    # no finish in the stored verdicts at n = 7: the strings of `strings_n7.jsonl` come from longer searches
    assert not any("works" in c for c in tally.values())
    assert COUNTS["n7_strict_value32_to_80_rows"]["listing"]["kept"] == 0
    assert COUNTS["n7_interleaved_value32_to_80_rows"]["listing"]["kept"] == 0
