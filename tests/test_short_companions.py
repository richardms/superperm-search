"""Quick checks for docs/n7_restrictions/short_companions.md.  Run the script itself for the same checks
with printed counts, and with --search to exercise the compiled enumerator."""
import importlib.util
import itertools
import random
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "docs" / "n7_restrictions" / "short_companions.py"
THIRTEEN = "6646664666466[4231]"


@pytest.fixture(scope="module")
def sc():
    spec = importlib.util.spec_from_file_location("short_companions", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_forced_companion_as_in_the_report(sc):
    rows, joins = sc.walk(THIRTEEN, closed=True)
    companion = frozenset(sc.classes_of(rows))
    assert (len(rows), len(companion), joins[-1]) == (13, 72, "4231")
    assert sum(len(s & companion) <= 1 for s in sc.supports()) == 250
    holes = set()
    for row in rows:                       # the classes of each row's insertion circle that the row leaves out
        p, circle = row[0], set()
        for _ in range(6):
            circle.add(sc.cls(p))
            p = sc.rowstep(p)
        assert circle in sc.circles()
        holes |= circle - {sc.cls(m) for m in row}
    assert {"".join(map(str, c)) for c in holes} == {"1263745", "1526374", "1347526", "1374562", "1475263", "1745623"}
    assert not holes & companion


def test_reversed_companions_stay_in_their_lists(sc):
    assert sc.reversal_partners([THIRTEEN]) == [[0]]
    # two of the four 15-row readings are reversals of each other
    pair = ["466646664666466[3421]", "664666466646664[3421]"]
    assert sc.reversal_partners(pair) == [[1], [0]]
    assert sc.reversal_partners(pair[:1]) == [[]]
    # the two five-row readings occupy the same classes up to relabelling
    assert sc.reversal_partners(["66665[2431]", "56666[3241]"]) == [[0, 1], [0, 1]]


def test_relabellings_are_found_like_the_plain_loop(sc):
    import itertools
    words = [THIRTEEN, "466646664666466[3421]", "664666466646664[3421]"]
    sets = [frozenset(sc.classes_of(sc.walk(w, closed=True)[0])) for w in words]
    for a, b in ((0, 0), (1, 2), (2, 1), (1, 1)):
        mirror = frozenset(sc.reversed_class(c) for c in sets[a])
        plain = sorted(p for p in itertools.permutations(range(1, 8)) if sc.relabelled(mirror, p) == sets[b])
        assert sorted(sc.relabellings_onto(mirror, sets[b])) == plain
        assert bool(plain) == ((a, b) != (1, 1))


def planted(sc):
    """A class set that is NOT a path but has the shape the end test looks for: everything outside the
    companion and outside seven disjoint complete supports, plus one class of each support."""
    companion = frozenset(sc.classes_of(sc.walk(THIRTEEN, closed=True)[0]))
    chosen = []
    for s in sc.supports():
        if not s & companion and all(not s & other for other in chosen):
            chosen.append(s)
            if len(chosen) == 7:
                break
    assert len(chosen) == 7
    parents = frozenset(min(s) for s in chosen)
    main = sc.ALL_CLASSES - companion - frozenset().union(*chosen) | parents
    return main, companion, parents


def test_end_test_accepts_a_planted_tree_and_nothing_less(sc):
    main, companion, parents = planted(sc)
    eligible, forests, lead = sc.end_test(main, companion, 0)
    assert eligible >= 7 and forests >= 1 and lead
    circle = next(c for c in sc.circles() if c <= main and not c & parents)
    keep = min(circle)
    # one class fewer on the main: it has no supplier, so no seven supports complete the tree
    assert not sc.end_test(main - {max(circle)}, companion, 0)[2]
    # a whole insertion circle fewer, except one class: exactly one pure loop repairs it
    assert not sc.end_test(main - circle | {keep}, companion, 0)[2]
    assert sc.end_test(main - circle | {keep}, companion, 1)[2]


def test_supports_with_two_common_classes_do_not_fit_together(sc):
    main, companion, parents = planted(sc)
    assert sc.largest_forest(main, companion) == sc.largest_compatible(main, companion) == 7
    # two supports with a whole insertion circle in common: both eligible, but only one can be used
    a = next(s for s in sc.supports() if not s & companion)
    b = next(s for s in sc.supports() if len(s & a) == 6 and not s & companion)
    rest = sc.ALL_CLASSES - companion - a - b | {min(a)}
    assert sc.end_test(rest, companion, 0)[0] == 2
    assert sc.largest_compatible(rest, companion) == sc.largest_forest(rest, companion) == 1


def cycle_rank(pieces):
    """Edges - vertices + components of the graph that joins every piece to the classes it visits."""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    edges = 0
    for number, piece in enumerate(pieces):
        for c in piece:
            edges += 1
            parent[find(("piece", number))] = find(c)
    return edges - len(parent) + len({find(x) for x in parent})


def test_fewest_cycles_against_every_choice(sc):
    """The branch and bound finds the same minimum as trying every choice, with the cycles counted from the
    definition, and the supports it returns reach that minimum."""
    rnd = random.Random(7)
    classes = sorted(sc.ALL_CLASSES)
    for trial in range(12):
        main = frozenset(rnd.sample(classes, (60, 150, 300, 420)[trial % 4]))
        companion = frozenset(rnd.sample(sorted(sc.ALL_CLASSES - main), 54))
        if trial % 3 == 0:
            companion |= {min(main)}                       # main and companion may share one class
        assert cycle_rank([main, companion]) == 0
        pool = rnd.sample(sc.supports(), 10)
        for count in (1, 3, 7):
            want = min(cycle_rank([main, companion, *choice]) for choice in itertools.combinations(pool, count))
            got, chosen = sc.fewest_cycles(main, companion, count=count, pool=pool)
            assert got == want and len(set(chosen)) == count and set(chosen) <= set(pool)
            assert cycle_rank([main, companion, *chosen]) == want
            assert sc.fewest_cycles(main, companion, count=count, below=want, pool=pool) == (want, None)
            assert sc.fewest_cycles(main, companion, count=count, below=want + 1, pool=pool)[0] == want
        if trial < 3:                                      # one support out of all 504
            want = min(cycle_rank([main, companion, s]) for s in sc.supports())
            assert sc.fewest_cycles(main, companion, count=1)[0] == want


def test_fewest_cycles_beside_the_nearest_main_paths(sc):
    """A planted tree closes no cycle.  Beside the saved ten-row main paths that come nearest, the best seven
    of the 504 supports close five cycles and more, and six supports in a forest do not mean fewer cycles."""
    main, companion, parents = planted(sc)
    cycles, chosen = sc.fewest_cycles(main, companion)
    assert cycles == 0 and len(set(chosen)) == 7 and cycle_rank([main, companion, *chosen]) == 0
    runs = {row["run"]: row for row in sc.read_runs()}
    expected = {("10_6_0_r1", 73, (1, 2, 7, 3, 5, 4, 6)): {(6, 5): 1},
                ("10_6_0_r1", 74, (1, 2, 7, 6, 4, 5, 3)): {(5, 6): 4, (5, 9): 1, (5, 13): 1, (5, 18): 1},
                ("10_6_0_r1", 74, (1, 7, 6, 4, 5, 2, 3)): {(5, 9): 1, (6, 7): 4},
                ("10_6_0_r1_b", 78, (1, 7, 4, 5, 2, 3, 6)): {(6, 16): 1}}
    found = {key: {} for key in expected}
    for run in ("10_6_0_r1", "10_6_0_r1_b"):
        ten = frozenset(sc.classes_of(sc.walk(runs[run]["word"], closed=True)[0]))
        for r, m, start, word in sc.read_mains()[run]:
            if (run, r, tuple(start)) in expected:
                path = frozenset(sc.classes_of(sc.walk(word, start=start)[0]))
                cycles, chosen = sc.fewest_cycles(path, ten)
                assert cycle_rank([path, ten, *chosen]) == cycles
                assert sc.fewest_cycles(path, ten, below=sc.NEAR_CYCLES)[0] == min(cycles, sc.NEAR_CYCLES)
                pair = (sc.largest_forest(path, ten), cycles)
                found[run, r, tuple(start)][pair] = found[run, r, tuple(start)].get(pair, 0) + 1
    assert found == expected


def test_block_bounds(sc):
    assert [sc.ceiling(k) for k in (1, 5, 6, 8, 9, 12, 13, 19, 20, 23, 24, 30, 31, 90)] == \
        [5, 25, 25, 25, 29, 29, 33, 33, 36, 36, 40, 40, 43, 43]
    assert [sc.score_cap(k) for k in (45, 46, 69, 70, 88, 89, 95, 96)] == [20, 14, 14, 13, 13, 14, 14, 20]
    assert sc.blocks_ok([6] * 5, False) and not sc.blocks_ok([6] * 6, False)
    # the published chain row allows 34 marks on six rows where the ceilings allow 35
    assert sc.blocks_ok([6, 6, 6, 6, 6, 5], False) and not sc.blocks_ok([6, 6, 6, 6, 6, 5], False, chain=True)
    assert sc.blocks_ok([6, 6, 6, 6, 4, 6], False, chain=True)
    assert sc.check_chain_row(verbose=False) == (48, 48)


def test_saved_main_paths_have_no_lead(sc):
    assert sc.check_saved(verbose=False) == 0


def test_runs_are_options_of_the_report(sc):
    """Every run is an option of mixed_options.csv with the right score, and the sixteen profiles that the
    note calls empty, and no others, have every one of their options searched or settled by nesting."""
    profiles = sc.check_profiles(verbose=False)
    empty = {(92, 10), (91, 11), (90, 12), (89, 13), (88, 14), (87, 12), (86, 13), (85, 14), (84, 6), (83, 7),
             (83, 10), (82, 11), (82, 14), (81, 9), (81, 12), (80, 7)}
    assert {profile for profile, (options, searched) in profiles.items() if options == searched} == empty
    assert all(profiles[profile][0] > 0 for profile in empty)
    assert profiles[82, 8] == (3, 2)          # the 15-row companion with 12 holes is still open there
    own = {(row["t"], row["h"], row["y"], row["main_rows"]) for row in sc.read_runs()
           if (int(row["t"]), int(row["h"]), int(row["y"])) not in sc.PARTIAL_TYPES}
    with open(sc.HERE / "mixed_options.csv", newline="") as f:
        options = {(o["companion_rows"], o["companion_holes"], o["companion_excess"], o["r"])
                   for o in sc.csv.DictReader(f) if o["x"] == "0"}
    # one run is no option of its own type: the four-row companion at 88 rows, a smaller companion for others
    assert own - options == {("4", "0", "1", "88")}
    assert sum(settled for _, settled in profiles.values()) == len(own & options) + len(sc.settled_by_nesting())


def test_every_reading_is_needed_at_every_target(sc, monkeypatch):
    """An option is one main target, so readings searched only for another main length do not complete it.
    Two cases: readings 0 and 5 of the 16-row companion with 14 holes dropped at 81 rows only (a mirror pair,
    so no mirror image goes missing), and the first ten-row reading dropped at 78 rows only."""
    real = sc.read_runs()
    assert not any(gap for (t, h, y, r, m), gap in sc.target_gaps(real).items() if (t, h, y) not in sc.PARTIAL_TYPES)
    cases = [(lambda row: row["run"].startswith("16_14_0_") and row["main_rows"] == "81" and row["reading"] in ("0", "5"),
              (16, 14, 0, 81, 436), (0, 5)),
             (lambda row: row["run"] == "10_6_0_r0_b" and row["main_rows"] == "78", (10, 6, 0, 78, 419), (0,))]
    for drop, target, readings in cases:
        partial = [row for row in real if not drop(row)]
        assert len(real) - len(partial) == len(readings)
        gaps = {key: gap for key, gap in sc.target_gaps(partial).items() if gap and key[:3] not in sc.PARTIAL_TYPES}
        assert gaps == {target: readings}
        monkeypatch.setattr(sc, "read_runs", lambda partial=partial: partial)
        with pytest.raises(AssertionError, match="not searched at this target"):
            sc.check_profiles(verbose=False)
        with pytest.raises(AssertionError, match="not searched at this target"):
            sc.check_saved(verbose=False)
    # A saved main path must belong to a row of the table at its own target.  The run beside the 15-row
    # companion with 12 holes has 23 main paths of 82 rows, and its type is only partly searched.
    partial = [row for row in real if not (row["run"] == "15_12_0_r2" and row["main_rows"] == "82")]
    assert len(real) - len(partial) == 1
    monkeypatch.setattr(sc, "read_runs", lambda: partial)
    with pytest.raises(AssertionError, match="does not list"):
        sc.check_saved(verbose=False)


def test_reading_word_must_match_at_each_target(sc, monkeypatch):
    """The right word at 77 to 81 rows must not hide a duplicate word at 76 rows."""
    runs = sc.read_runs()
    at_76 = {row["reading"]: row for row in runs
             if row["run"].startswith("14_11_0_") and row["main_rows"] == "76"}
    assert at_76["0"]["word"] != at_76["2"]["word"]
    at_76["0"]["word"] = at_76["2"]["word"]
    monkeypatch.setattr(sc, "read_runs", lambda: runs)
    for check in (sc.check_profiles, sc.check_saved):
        with pytest.raises(AssertionError, match="word does not match the listed reading"):
            check(verbose=False)


def test_options_settled_by_nesting(sc, monkeypatch):
    """The six options of the 16-row companion with 13 holes are settled by the run beside a 15-row companion
    that all four readings contain.  The two options of the 14-row companion with main paths of 82 and 83 rows
    have no run of their own and are settled by the second run beside the ordinary 13-row companion, which
    every 14-row reading contains.  Ten options of three types follow from the two runs beside the four-row
    class set, and seven of three more types from the run beside the one-row class set.  The 15-row type with
    12 holes is searched in 18 of its 20 class sets; the other two contain the
    ordinary 13-row companion, one of them the 14-row companion as well, so its six options with main paths
    of 76 to 81 rows are settled, and at 82 rows only seven of its 24 readings are.  Without the 14-row runs
    their six other options are settled in the same way, by the first 13-row run.  Without the 16-row runs
    with a four that option is open: only six of the eighteen readings contain a smaller searched companion."""
    real = sc.read_runs()
    before = sc.check_profiles(verbose=False)
    partly = {}
    nested = sc.settled_by_nesting(partly)
    four_row = [(5, 1, 1, 89, 2), (6, 7, 0, 88, 3), (6, 7, 0, 89, 2), (7, 8, 0, 88, 2), (7, 8, 0, 89, 1)]
    four_row_b = [(5, 1, 1, 90, 1), (5, 1, 1, 91, 0), (6, 7, 0, 90, 1), (6, 7, 0, 91, 0), (7, 8, 0, 90, 0)]
    one_row = ([(2, 2, 0, r, 95 - r) for r in (85, 86, 87)] + [(6, 6, 0, r, 91 - r) for r in (85, 86, 87)]
               + [(12, 12, 0, 85, 0)])
    fifteen = [(15, 12, 0, r, 82 - r) for r in range(76, 82)]
    older = [(14, 11, 0, 82, 1), (14, 11, 0, 83, 0)] + [(16, 13, 0, r, 81 - r) for r in range(76, 82)]
    assert sorted(nested) == sorted(four_row + four_row_b + one_row + fifteen + older)
    assert all(nested[key] == dict.fromkeys(range({2: 4, 6: 4, 12: 23}[key[0]]), "1_1_0_r0") for key in one_row)
    assert all(nested[key] == dict.fromkeys(range(4), "15_12_0_r2" if key[0] == 16 else "13_10_0_r0_b") for key in older)
    assert all(nested[key] == dict.fromkeys(range({5: 2, 6: 4, 7: 16}[key[0]]), "4_0_1_r0") for key in four_row)
    assert all(nested[key] == dict.fromkeys(range({5: 2, 6: 4, 7: 16}[key[0]]), "4_0_1_r0_b") for key in four_row_b)
    # readings 3 to 7 of the 15-row type are one class set, which contains the 14-row companion; reading 23
    # contains the ordinary 13-row companion only; every other reading has a run of its own
    source = {k: "15_12_0_r2" if k == 2 else "14_11_0_r0" if 3 <= k <= 7 else "13_10_0_r0" if k == 23 else f"15_12_0_r{k}_a"
              for k in range(24)}
    assert all(nested[key] == source for key in fifteen)
    assert sorted(partly) == [(15, 12, 0, 82, 0)] and sorted(partly[15, 12, 0, 82, 0]) == [2, 3, 4, 5, 6, 7, 23]
    monkeypatch.setattr(sc, "read_runs", lambda: [row for row in real if not row["run"].startswith("14_11_0")])
    nested = sc.settled_by_nesting()
    fourteen = {key: via for key, via in nested.items() if key[:3] == (14, 11, 0)}
    assert sorted(key[3] for key in fourteen) == [76, 77, 78, 79, 80, 81, 82, 83]
    assert all(via == dict.fromkeys(range(4), "13_10_0_r0" if key[3] <= 81 else "13_10_0_r0_b") for key, via in fourteen.items())
    assert all(nested[key] == {**source, **dict.fromkeys(range(3, 8), "13_10_0_r0")} for key in fifteen)
    assert sc.check_profiles(verbose=False) == before
    monkeypatch.setattr(sc, "read_runs", lambda: [row for row in real if not row["run"].startswith("16_9_1")])
    assert not any(key[:3] == (16, 9, 1) for key in sc.settled_by_nesting())
    # a source whose list has a main path with seven supports in a forest settles nothing
    spoiled = [dict(row, mains_with_forest="1") if row["run"] == "13_10_0_r0" and row["main_rows"] == "77" else row
               for row in real if not row["run"].startswith("14_11_0")]
    monkeypatch.setattr(sc, "read_runs", lambda: spoiled)
    nested = sc.settled_by_nesting()
    assert sorted(key[3] for key in nested if key[:3] == (14, 11, 0)) == [76, 78, 79, 80, 81, 82, 83]
    assert sorted(key[3] for key in nested if key[:3] == (15, 12, 0)) == [76, 78, 79, 80, 81]
    # one class set of the 17 without its run at one length: the option of that length is open again
    monkeypatch.setattr(sc, "read_runs", lambda: [row for row in real if (row["run"], row["main_rows"]) != ("15_12_0_r9_a", "80")])
    partly = {}
    assert sorted(key[3] for key in sc.settled_by_nesting(partly) if key[:3] == (15, 12, 0)) == [76, 77, 78, 79, 81]
    assert sorted(set(range(24)) - set(partly[15, 12, 0, 80, 2])) == [9]


def test_a_run_that_is_only_a_smaller_companion(sc, monkeypatch):
    """The four-row companion has no option with main paths of 88 rows.  Its run at that length is in the
    table for the nesting rule only: every reading of the companions of 6 rows with 7 holes and of 7 rows with
    8 holes contains its classes, and so does every 5-row reading with a four.  The run has the chain row as
    its only block bound, so it also stands for the ordinary companions among them.  With the report's score
    bounds it would stand only for those with a four, and a run that is no option of its own and settles none
    by nesting is refused.  That holds for a partly searched type as well, whose runs cover no option directly."""
    real = sc.read_runs()
    four = [row for row in real if row["run"] == "4_0_1_r0"]
    assert sorted(row["main_rows"] for row in four) == ["88", "89"] and all(row["bounds"] == "chain" for row in four)
    with open(sc.HERE / "mixed_options.csv", newline="") as f:
        own = {int(o["r"]) for o in sc.csv.DictReader(f)
               if (o["companion_rows"], o["companion_holes"], o["companion_excess"], o["x"]) == ("4", "0", "1", "0")}
    assert own == {89, 90, 91, 92}
    via = {key for key, readings in sc.settled_by_nesting().items() if set(readings.values()) == {"4_0_1_r0"}}
    assert via == {(6, 7, 0, 88, 3), (7, 8, 0, 88, 2), (6, 7, 0, 89, 2), (7, 8, 0, 89, 1), (5, 1, 1, 89, 2)}
    profiles = sc.check_profiles(verbose=False)
    assert profiles[88, 14] == (2, 2) and profiles[89, 13] == (4, 4)
    # with the score bounds the run would say nothing about the ordinary companions
    scored = [dict(row, bounds="report") if row["run"] == "4_0_1_r0" else row for row in real]
    monkeypatch.setattr(sc, "read_runs", lambda: scored)
    assert {key for key, readings in sc.settled_by_nesting().items() if "4_0_1_r0" in readings.values()} == {(5, 1, 1, 89, 2)}
    with pytest.raises(AssertionError, match="settles none by nesting"):
        sc.check_profiles(verbose=False)
    # and a main path with seven supports in a forest at 88 rows would leave that row without a use
    spoiled = [dict(row, mains_with_forest="1") if row["run"] == "4_0_1_r0" and row["main_rows"] == "88" else row
               for row in real]
    monkeypatch.setattr(sc, "read_runs", lambda: spoiled)
    with pytest.raises(AssertionError, match="settles none by nesting"):
        sc.check_profiles(verbose=False)
    # a row of the partly searched 15-row type at 75 rows: no option of the report, and nothing follows from it
    base = next(row for row in real if (row["run"], row["main_rows"]) == ("15_12_0_r9_a", "76"))
    stray = dict(base, main_rows="75", main_marks="405", pure_loops="7", complete_mains="0",
                 max_eligible_supports="0", mains_with_seven_eligible="0")
    monkeypatch.setattr(sc, "read_runs", lambda: real + [stray])
    with pytest.raises(AssertionError, match="settles none by nesting"):
        sc.check_profiles(verbose=False)


def test_rows_of_a_run_are_one_search(sc, monkeypatch):
    """The nesting tests take the companion, the bounds and the start marks of a run from its rows.  If only the
    89-row entry of the four-row run said that it used the report's score bounds, the chain label of the 88-row
    entry must not stand for it at 89 rows.  A run whose rows differ in such a label is refused."""
    real = sc.read_runs()
    assert sc.check_profiles(verbose=False)[89, 13] == (4, 4)
    for field, value in (("bounds", "report"), ("start_marks", "orbits")):
        mixed = [dict(row, **{field: value}) if (row["run"], row["main_rows"]) == ("4_0_1_r0", "89") else row
                 for row in real]
        assert sum(a != b for a, b in zip(real, mixed)) == 1
        monkeypatch.setattr(sc, "read_runs", lambda: mixed)
        for check in (sc.settled_by_nesting, sc.check_profiles, sc.check_nested):
            with pytest.raises(AssertionError, match="rows of a run differ"):
                check()


def test_no_short_companion_with_a_four_is_left(sc, monkeypatch):
    """The second run beside the four-row class set lists the main paths of 90, 91 and 92 rows.  These are the
    last three options of the four-row companion itself.  By nesting the run settles the last two of the 5-row
    companion with a four and three of the ordinary companions of 6 and 7 rows.  Then every option of a short
    companion with a four is settled, and the profiles (90,12), (91,11) and (92,10) are empty.  Without the
    run all eight options are open again."""
    real = sc.read_runs()
    later = [row for row in real if row["run"] == "4_0_1_r0_b"]
    assert sorted((row["main_rows"], row["main_marks"], row["pure_loops"]) for row in later) == [
        ("90", "484", "2"), ("91", "489", "1"), ("92", "494", "0")]
    assert all(row["bounds"] == "chain" and row["word"] == "6666[3421]" for row in later)
    assert all(row["mains_with_forest"] == row["leads"] == "0" for row in later)
    via = {key for key, readings in sc.settled_by_nesting().items() if set(readings.values()) == {"4_0_1_r0_b"}}
    assert via == {(5, 1, 1, 90, 1), (5, 1, 1, 91, 0), (6, 7, 0, 90, 1), (6, 7, 0, 91, 0), (7, 8, 0, 90, 0)}
    profiles = sc.check_profiles(verbose=False)
    assert (profiles[90, 12], profiles[91, 11], profiles[92, 10]) == ((4, 4), (3, 3), (1, 1))
    with open(sc.HERE / "mixed_options.csv", newline="") as f:
        with_four = {(int(o["companion_rows"]), int(o["companion_holes"]), 1, int(o["r"]), int(o["pure_loops"]))
                     for o in sc.csv.DictReader(f) if o["x"] == "0" and o["companion_excess"] == "1"
                     and int(o["companion_rows"]) <= 16}
    own = {(int(row["t"]), int(row["h"]), int(row["y"]), int(row["main_rows"]), int(row["pure_loops"])) for row in real}
    assert len(with_four) == 14 and with_four <= own | set(sc.settled_by_nesting())
    monkeypatch.setattr(sc, "read_runs", lambda: [row for row in real if row["run"] != "4_0_1_r0_b"])
    profiles = sc.check_profiles(verbose=False)
    assert (profiles[90, 12], profiles[91, 11], profiles[92, 10]) == ((4, 0), (3, 0), (1, 0))
    assert not via & set(sc.settled_by_nesting())


def packed_only(sc, monkeypatch, change=None):
    """The checker on the rows of the packed run alone, optionally with one field of its first row changed."""
    rows = [dict(row) for row in sc.read_runs() if row["saved_main_paths"] == "seven_eligible_packed"]
    if change:
        rows[0].update(change)
    monkeypatch.setattr(sc, "read_runs", lambda: rows)
    monkeypatch.setattr(sc, "read_mains", lambda: {})
    return rows


def test_one_row_class_set_and_its_packed_main_paths(sc, monkeypatch):
    """The run beside the one-row class set has too many main paths with seven or more eligible supports for
    the text file.  They are in a gzip file whose unpacked text is pinned.  The checker counts all of them
    against the table and tests every 200th like any saved main path."""
    real = sc.read_runs()
    rows = [row for row in real if row["run"] == "1_1_0_r0"]
    assert sorted((row["main_rows"], row["main_marks"], row["pure_loops"]) for row in rows) == [
        ("85", "458", "11"), ("86", "463", "10"), ("87", "468", "9")]
    assert all(row["word"] == "5[231]" and row["bounds"] == "chain" and row["start_marks"] == "all"
               and row["parts"] == "5040" and row["saved_main_paths"] == "seven_eligible_packed" for row in rows)
    assert [row["run"] for row in real if row["saved_main_paths"] == "seven_eligible_packed"] == ["1_1_0_r0"] * 3
    assert all(row["mains_with_forest"] == row["leads"] == "0" for row in rows)
    packed = sc.read_packed()
    assert set(packed) == {"1_1_0_r0"} and "1_1_0_r0" not in sc.read_mains()
    for row in rows:
        target = int(row["main_rows"]), int(row["main_marks"])
        assert sum(1 for x in packed["1_1_0_r0"] if x[:2] == target) == int(row["mains_with_seven_eligible"]) > 0
    assert len(set(packed["1_1_0_r0"])) == len(packed["1_1_0_r0"])
    # the class set: five classes, in every reading of the three types that the run settles by nesting
    small = frozenset(sc.classes_of(sc.walk("5[231]", closed=True)[0]))
    assert len(small) == 5 and tuple(sc.listed_readings(1, 1, 0)) == ("5[231]",)
    for typ, readings in (((2, 2, 0), 4), ((6, 6, 0), 4), ((12, 12, 0), 23)):
        words = sc.listed_readings(*typ)
        assert len(words) == readings
        assert all(sc.relabellings_into(small, frozenset(sc.classes_of(sc.walk(word, closed=True)[0]))) for word in words)
    # a packed main path is found by its class sequence, and its reverse is not there under the direction rule
    r, m, start, word = packed["1_1_0_r0"][0]
    sequence = tuple(sc.classes_of(sc.walk(word, start=start)[0]))
    assert sc.packed_has("1_1_0_r0", r, m, sequence)
    assert not sc.packed_has("1_1_0_r0", r, m, sequence[1:] + sequence[:1])
    # the rows of the packed run alone pass, and the test re-walks a sample of them
    packed_only(sc, monkeypatch)
    assert sc.check_saved(verbose=False) == 0


def test_packed_lookup_confirms_digest_matches(sc, monkeypatch):
    run = "1_1_0_r0"
    r, m, start, word = sc.read_packed()[run][0]
    sequence = sc.classes_of(sc.walk(word, start=start)[0])
    monkeypatch.setattr(sc, "_packed_walked", {})
    monkeypatch.setattr(sc, "sequence_digest", lambda seq: b"collision")
    assert sc.packed_has(run, r, m, sequence)
    assert not sc.packed_has(run, r, m, sequence[:-1] + sequence[:1])


def test_packed_main_paths_are_pinned_and_counted(sc, monkeypatch):
    """What the checker refuses: another packed text, a count in the table that differs from the packed lines,
    a packed row that claims a forest, and a run that is in both files."""
    first = next(row for row in sc.read_runs() if row["saved_main_paths"] == "seven_eligible_packed")
    count = int(first["mains_with_seven_eligible"])
    for change in ({"mains_with_seven_eligible": str(count - 1)}, {"mains_with_seven_eligible": str(count + 1)},
                   {"complete_mains": str(count - 1)}, {"mains_with_forest": "1"}, {"leads": "1"}):
        with monkeypatch.context() as m:
            packed_only(sc, m, change)
            with pytest.raises(AssertionError):
                sc.check_saved(verbose=False)
    with monkeypatch.context() as m:
        packed_only(sc, m)
        r, m2, start, word = sc.read_packed()["1_1_0_r0"][0]
        m.setattr(sc, "read_mains", lambda: {"1_1_0_r0": [(r, m2, start, word)]})
        with pytest.raises(AssertionError, match="packed or in the text file"):
            sc.check_saved(verbose=False)
    with monkeypatch.context() as m:
        m.setattr(sc, "PACKED_SHA256", "0" * 64)
        sc.read_packed.cache_clear()
        with pytest.raises(AssertionError, match="not the pinned ones"):
            sc.read_packed()
    sc.read_packed.cache_clear()
    assert set(sc.read_packed()) == {"1_1_0_r0"}


def test_open_types_that_would_follow_by_nesting(sc):
    """The note's table of open cases: every reading of the companion of 7 rows and 8 holes contains a reading
    of the companion of 6 rows and 7 holes, both 5-row readings with a four contain the 4-row companion, and
    in both cases the larger type asks for main rows and marks that the smaller type asks for as well."""
    def class_sets(t, h, y):
        return [frozenset(sc.classes_of(sc.walk(word, closed=True)[0])) for word in sc.listed_readings(t, h, y)]

    def targets(t, h, y):
        with open(sc.HERE / "mixed_options.csv", newline="") as f:
            return {(int(o["r"]), 518 - 5 * int(o["pure_loops"]) - (6 * t - h)) for o in sc.csv.DictReader(f)
                    if o["x"] == "0" and (o["companion_rows"], o["companion_holes"], o["companion_excess"]) == (str(t), str(h), str(y))}

    for small, large, readings in (((6, 7, 0), (7, 8, 0), (4, 16)), ((4, 0, 1), (5, 1, 1), (1, 2))):
        inner, outer = class_sets(*small), class_sets(*large)
        assert (len(inner), len(outer)) == readings
        assert all(any(sc.relabellings_into(a, b) for a in inner) for b in outer)
        assert len(targets(*large)) == 3 and targets(*large) <= targets(*small)
    # and it is not true of every pair: no 7-row reading contains a reading of 6 rows and 6 holes
    assert not any(sc.relabellings_into(a, b) for a in class_sets(6, 6, 0) for b in class_sets(7, 8, 0))


def test_nested_companions_have_nested_lists(sc):
    """A companion inside another one: the larger has exactly the main paths of the smaller that fit beside it.
    Also the plain definition of 'inside' on one pair, and a pair that is not nested."""
    small = frozenset(sc.classes_of(sc.walk("6664666466633", closed=True)[0]))
    large = frozenset(sc.classes_of(sc.walk("666466646662[213]6[312]3", closed=True)[0]))
    other = frozenset(sc.classes_of(sc.walk("664664664664", closed=True)[0]))
    assert small < large and sc.relabellings_into(small, large) == [(1, 2, 3, 4, 5, 6, 7)]
    assert sc.relabellings_into(other, large) == [] and sc.relabellings_into(large, small) == []
    twisted = sc.relabelled(large, (2, 1, 3, 4, 5, 6, 7))
    assert sc.relabellings_into(small, twisted) == [(2, 1, 3, 4, 5, 6, 7)]
    pairs = sc.check_nested(verbose=False)
    names = {(a, b) for a, b, _, _ in pairs}
    assert ("13_10_0_r0", "14_11_0_r0") in names and ("13_10_0_r0", "14_11_0_r2") in names
    assert sum(1 for a, b in names if a.startswith("13_6_1")) == 9
    assert all(targets > 0 for _, _, targets, _ in pairs)
    # Two ten-row readings with ten holes lie inside the searched 11-row readings.  Their lists are shortened and
    # no 11-row main path has seven eligible supports, so nothing is compared line by line: only the counts are.
    assert {(a, b) for a, b, _, compared in pairs if not compared and not a.startswith("1_1_0")} == {
        ("10_10_0_r0", "11_11_0_r2"), ("10_10_0_r1", "11_11_0_r0")}
    # The one-row class set lies inside every searched reading of 10 and 11 rows with as many holes.  The
    # 11-row lists are complete, and each of their main paths with seven or more eligible supports beside the
    # one-row class set must be in its packed list: ONE_ROW_COMPARED main paths, found by two other searches.
    one_row = {b: compared for a, b, _, compared in pairs if a == "1_1_0_r0"}
    assert one_row == {"10_10_0_r0": 0, "10_10_0_r1": 0, "10_10_0_r2": 0, "11_11_0_r0": 1171, "11_11_0_r2": 1180}


def test_independent_sets_are_certificates(sc):
    assert sc.check_independent_sets(verbose=False) > 0


def test_reference_search_against_brute_force(sc):
    """Three rows beside the 13-row companion: every row word tried one by one."""
    import itertools
    start = (1, 3, 2, 4, 5, 6, 7)
    companion = frozenset(sc.classes_of(sc.walk(THIRTEEN, closed=True)[0]))
    codes = ["321", "312", "231", "213", "132"]
    for direction in (False, True):
        for marks in (14, 16, 17):
            expected = []
            for lengths in itertools.product(range(1, 7), repeat=3):
                if sum(lengths) != marks or not sc.blocks_ok(lengths, True):
                    continue
                if direction and not sc.first_half_at_least_last(lengths):
                    continue
                for a, b in itertools.product(codes, repeat=2):
                    word = f"{lengths[0]}[{a}]{lengths[1]}[{b}]{lengths[2]}".replace("[321]", "")
                    main = sc.classes_of(sc.walk(word, start=start)[0])
                    if len(set(main)) == marks and len(set(main) & companion) <= 1:
                        expected.append((3, marks, word))
            found, _ = sc.reference_search(THIRTEEN, [(3, marks)], start, direction=direction)
            assert sorted(found) == sorted(expected) and (expected or marks == 17)
