"""Tests of the data of issue 191 (data/region_control): runs of the exact region re-solve, and the fewest 1-cycles
a re-solve must free to reach a known shortest string."""
from __future__ import annotations

import collections
import gzip
import json
import math
import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "region_control"
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))

import region_cover as cover  # noqa: E402
import region  # noqa: E402

ROWS = [json.loads(line) for line in gzip.open(DATA / "runs.jsonl.gz", "rt")]
SUMMARY = json.loads((DATA / "summary.json").read_text())
SHORTEST = {4: 33, 5: 153, 6: 872}


def holds_all(t: str, n: int) -> bool:
    perms = {t[i:i + n] for i in range(len(t) - n + 1) if len(set(t[i:i + n])) == n}
    return len(perms) == math.factorial(n)


def setname(r: dict) -> str:
    return "greedy" if r["seed"] is not None else r["source"][:-len(".txt")]


def lines(name: str) -> list:
    return ["".join(x.split()) for x in (DATA / name).read_text().splitlines() if x.strip()]


GREEDY = {}


def start_string(r: dict) -> str:
    if r["seed"] is None:
        return lines(r["source"])[r["index"]]
    have = GREEDY.setdefault((r["n"], r["seed"]), [random.Random(r["seed"]), []])
    while len(have[1]) <= r["index"]:
        have[1].append(region.greedy(r["n"], have[0]))
    return have[1][r["index"]]


def canon(s: str) -> str:
    out = []
    for t in (s, s[::-1]):
        m = {}
        out.append("".join(m.setdefault(c, str(len(m) + 1)) for c in t))
    return min(out)


def test_every_row_is_a_superpermutation_and_adds_up():
    assert ROWS
    for r in ROWS:
        s0 = start_string(r)
        assert len(s0) == r["start"] and holds_all(s0, r["n"])
        assert len(r["end_string"]) == r["end"] and holds_all(r["end_string"], r["n"])
        assert SHORTEST[r["n"]] <= r["end"] <= r["start"]
        assert sum(r["gains"]) == r["start"] - r["end"] and r["gains"][-1] == 0 and r["passes"] == len(r["gains"])
        assert r["regions"] == r["passes"] * math.factorial(r["n"] - 1)
        assert r["proved"] + r["timeouts"] <= r["regions"] and r["undecided"] <= r["timeouts"]
        assert r["maxw"] in (4, r["n"])


def test_no_row_twice_and_one_setting_per_group():
    keys = [(setname(r), r["n"], r["maxw"], r["size"], r["index"]) for r in ROWS]
    assert len(keys) == len(set(keys))
    by = collections.defaultdict(set)
    for r in ROWS:
        by[(setname(r), r["n"], r["maxw"], r["size"])].add(r["limit"])
    assert all(len(v) == 1 for v in by.values())


def test_the_summary_agrees_with_the_rows():
    groups = collections.defaultdict(list)
    for r in ROWS:
        groups[(r["n"], setname(r), r["maxw"], r["size"])].append(r)
    assert SUMMARY["shortest"] == {str(k): v for k, v in SHORTEST.items()}
    assert len(SUMMARY["groups"]) == len(groups)
    for g in SUMMARY["groups"]:
        rows = groups[(g["n"], g["set"], g["maxw"], g["size"])]
        assert g["strings"] == len(rows) and g["limit"] == rows[0]["limit"]
        assert g["start"] == {str(k): v for k, v in collections.Counter(r["start"] for r in rows).items()}
        assert g["end"] == {str(k): v for k, v in collections.Counter(r["end"] for r in rows).items()}
        assert g["shortened"] == sum(r["end"] < r["start"] for r in rows)
        assert g["reached_shortest"] == sum(r["end"] == SHORTEST[g["n"]] for r in rows)
        for k in ("regions", "proved", "timeouts", "undecided"):
            assert g[k] == sum(r[k] for r in rows)


def test_the_start_files():
    for name, length in (("near_n5_154.txt", 154), ("near_n5_155.txt", 155)):
        got = lines(name)
        assert len(got) == 10 and all(len(s) == length and holds_all(s, 5) for s in got)
        assert len({canon(s) for s in got}) == len(got)
    six = lines("near_n6.txt")
    assert all(873 <= len(s) <= 880 and holds_all(s, 6) for s in six) and len({canon(s) for s in six}) == len(six)
    sys.path.insert(0, str(ROOT))
    from superperm.constructions import recursive_superperm

    assert six[0] == recursive_superperm(6) and lines("std_n6_873.txt") == six[:1]


def test_rows_with_no_shorter_region_come_out_again():
    # a row in which every region was proved to have no shorter re-solve comes out the same with any SAT solver;
    # re-run a spread of the quick ones (rows that got shorter depend on which shorter route the solver met first)
    quick = [r for r in ROWS if r["gains"] == [0] and r["timeouts"] == 0 and r["seconds"] <= 2.0]
    picked = []
    for key in sorted({(r["n"], setname(r)) for r in quick}):
        some = [r for r in quick if (r["n"], setname(r)) == key]
        picked += some[:: max(1, len(some) // 3)][:3]
    assert len(picked) >= 6
    for r in picked:
        s, passes, gains, tried, proved, timeouts, undecided = region.sweep(start_string(r), r["size"], r["maxw"],
                                                                            r["limit"])
        assert (s, passes, gains, tried, proved, timeouts, undecided) == (start_string(r), 1, [0], r["regions"],
                                                                           r["regions"], 0, 0)
        assert r["end_string"] == s and r["proved"] == r["regions"]


COVER5 = [json.loads(line) for line in (DATA / "cover_n5.jsonl").read_text().splitlines()]
COVER6 = [json.loads(line) for line in (DATA / "cover_n6.jsonl").read_text().splitlines()]
SYM = "123456789"


def broken(query: str, target: str, relabel: str, n: int) -> tuple:
    """The steps of query that target does not take, after renaming query's symbols by relabel."""
    m = dict(zip(SYM[:n], relabel))
    sa = cover.steps(cover.order("".join(m[c] for c in query), n))
    sb = cover.steps(cover.order(target, n))
    back = dict(zip(relabel, SYM[:n]))
    own = {tuple(sorted(cover.one_cycle("".join(back[c] for c in x)) for x in (p, q)))
           for p, q in sa.items() if sb.get(p) != q}
    return sa, sb, own


def connected(cycles: list, n: int) -> bool:
    nb = region.neighbours(n)
    seen, stack = {cycles[0]}, [cycles[0]]
    while stack:
        for d in nb[stack.pop()]:
            if d in cycles and d not in seen:
                seen.add(d)
                stack.append(d)
    return len(seen) == len(cycles)


def test_the_shortest_strings_of_five_symbols():
    got = lines("shortest_n5_153.txt")
    assert len(got) == 6 and all(len(s) == 153 and holds_all(s, 5) for s in got)
    assert len({canon(s) for s in got}) == 6


def test_the_counts_at_five_symbols():
    targets = lines("shortest_n5_153.txt")
    assert sorted((r["set"], r["index"]) for r in COVER5) == sorted(
        (s, i) for s in ("near_n5_154", "near_n5_155") for i in range(10))
    for r in COVER5:
        query = lines(r["set"] + ".txt")[r["index"]]
        target = targets[r["target"]][::-1] if r["reversed"] else targets[r["target"]]
        sa, sb, own = broken(query, target, r["relabel"], 5)
        assert len(query) == r["length"] and sum(sb.get(p) == q for p, q in sa.items()) == r["shared"]
        assert cover.fewest(sa, sb) == r["fewest"] == len(r["cover"]) == r["connected"] == len(r["region"])
        for cycles in (r["cover"], r["region"]):
            assert all(a in cycles or b in cycles for a, b in own)
        assert connected(r["region"], 5) and r["reached"] == 153


def test_quick_regions_reach_the_shortest_string():
    quick = [r for r in COVER5 if r["seconds"] <= 1.5]
    assert len(quick) >= 3
    for r in quick:
        route = region.route_of(lines(r["set"] + ".txt")[r["index"]], 5)
        status, new, _ = region.resolve(route, set(r["region"]), 5, 60, target=153)
        assert status == "improved" and region.length_of(new) == 153 and holds_all(region.string_of(new), 5)


def test_the_counts_at_six_symbols():
    six = lines("near_n6.txt")
    assert [r["index"] for r in COVER6] == list(range(len(six)))
    for r in COVER6:
        target = r["target_string"]
        assert len(target) == 872 and holds_all(target, 6) and target.startswith("123456")
        sa, sb, own = broken(six[r["index"]], target, r["relabel"], 6)
        assert len(six[r["index"]]) == r["length"] and sum(sb.get(p) == q for p, q in sa.items()) == r["shared"]
        assert r["min_shared"] <= r["shared"] <= r["most_shared"] and r["min_shared"] >= r["most_shared"] - 47
        assert cover.fewest(sa, sb) == r["fewest"] == len(r["cover"])
        assert all(a in r["cover"] or b in r["cover"] for a, b in own) and connected(r["cover"], 6)
