"""Loops crossed three times (issue 117): the n = 6 strings, the order rule, the lists and the stored counts."""
import collections
import gzip
import json
import sys
from pathlib import Path

import numpy as np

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
MIDDLE = "6666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666"


def stored_strings():
    return [json.loads(x) for x in (DATA / "strings_n6.jsonl").read_text().splitlines()]


def test_a_crossed_loop_gives_strings_at_n6():
    res = cross_small.run(6, 2, 4)
    want = COUNTS["n6_value2_to_4_rows"]
    assert res["main_paths"] == want["main_paths"] == 10
    assert res["counts"] == want["results"] == {"not one walk": 40, "works": 16, "no crossing loop": 3}
    assert len(res["works"]) == want["main_paths_with_a_string"] == 7
    stored = stored_strings()
    assert [w["route"] for w in res["works"]] == [s["route"] for s in stored]
    assert res["works"][0]["string"] == stored[0]["string"] and stored[0]["route"] == "55"


def test_stored_strings_are_valid_and_are_no_trees():
    t = tables(6)
    perms, place, index = _perm(6)
    lo = int(perms.min())
    for s in stored_strings():
        w = s["string"]
        assert len(w) == s["length"] == 875 and is_superpermutation(w, 6)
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
        assert breaks == len(s["loops"]) + 2                   # every loop one break, the crossed loop three
        # a main path with loops reads as excursions of four 1-cycles each; this string does not
        sizes = {size for size, level in read_back.read(w, 6)["excursions"]}
        assert sizes != {4}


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
    inp, out = tmp_path / "in.jsonl", tmp_path / "out.jsonl"
    inp.write_text("")
    partial = json.dumps(dict(route="66", counts={"cover, not one walk": 1})) + "\n"
    out.write_text(partial)
    with np.testing.assert_raises_regex(ValueError, "incomplete wider output"):
        crossed.main(["crossed.py", "wider", str(inp), str(out), "1000", "0"])
    assert out.read_text() == partial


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


def test_counts_are_the_tallies_of_the_stored_verdicts():
    tally = collections.defaultdict(collections.Counter)
    routes = collections.defaultdict(set)
    with gzip.open(DATA / "verdicts.jsonl.gz", "rt") as fh:
        for x in fh:
            d = json.loads(x)
            routes[d["run"]].add(d["route"])
            if "counts" in d:
                tally[d["run"]].update(d["counts"])
            elif "wider" in d["run"]:
                tally[d["run"]]["covers found"] += 1
            else:
                tally[d["run"]][d["result"]] += 1
    for run, c in COUNTS.items():
        if run.startswith("n7") and "results" in c:
            assert dict(tally[run]) == c["results"], run
            assert len(routes[run]) == c["main_paths"], run
    # nothing works anywhere at n = 7
    assert not any("works" in c for c in tally.values())
    assert COUNTS["n7_strict_value32_to_80_rows"]["listing"]["kept"] == 0
