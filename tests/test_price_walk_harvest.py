"""Tests of the price-walk harvest of issue 226 (data/price_walk_harvest/): one walk from each published class with
experiments/price_walk/price_walk.py, every step of it, the strings taken, the summary, the new strings, the descents
from strings the walks took, and replays of the first steps of one walk and of one descent."""
from __future__ import annotations

import gzip
import json
import lzma
import random
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "price_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))

import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import region_relink as RL  # noqa: E402
import stored_strings as SS  # noqa: E402

DATA = ROOT / "data" / "price_walk_harvest"
COUNTS = ("L", "X", "Y", "w3", "w4", "more")
SETTINGS = dict(D=2, MU=1, size=80, seconds=60, cap=None)
STEPS = 150


@pytest.fixture(scope="module")
def runs():
    out = {}
    for line in gzip.open(DATA / "harvest_runs.jsonl.gz", "rt"):
        r = json.loads(line)
        out.setdefault(r["run"], []).append(r)
    return out


@pytest.fixture(scope="module")
def descents():
    out = {}
    for line in gzip.open(DATA / "descent_runs.jsonl.gz", "rt"):
        r = json.loads(line)
        out.setdefault(r["run"], []).append(r)
    return out


@pytest.fixture(scope="module")
def below():
    out = {}
    for line in gzip.open(DATA / "below_runs.jsonl.gz", "rt"):
        r = json.loads(line)
        out.setdefault(r["run"], []).append(r)
    return out


@pytest.fixture(scope="module")
def summary():
    return json.loads((DATA / "harvest_summary.json").read_text())


@pytest.fixture(scope="module")
def new_lines():
    return [x.split() for x in lzma.decompress((DATA / "new_strings.txt.xz").read_bytes()).decode().splitlines()]


HEX = re.compile("[0-9a-f]{16,}")


def names_in(t, names):
    """The names that occur in t (as `name in t` would find them, but in one pass over t)."""
    out = {n for n in names if n.isdigit() and n in t}
    for m in HEX.findall(t):
        if not m.isdigit():  # a run of digits holds no name with a letter in it
            out.update(m[j:j + 16] for j in range(len(m) - 15) if m[j:j + 16] in names)
    return out


def taken(steps):
    return [r for r in steps if r["status"] == "found"]


def rows_of(c):
    return 1 + c["w3"] + c["w4"] + c["more"]


def test_one_walk_from_every_published_class_with_its_regions_from_its_seed(runs):
    cycles = sorted(R.neighbours(7))
    assert sorted(runs) == [f"D2_from_{a:02d}" for a in range(98)]
    for run, rows in runs.items():
        a = int(run[-2:])
        head, steps = rows[0], rows[1:]
        assert head["step"] == 0 and head["start"] == f"published:{a}" and head["seed"] == 1000 + a
        assert {k: head[k] for k in SETTINGS} == SETTINGS
        assert [r["step"] for r in steps] == list(range(1, STEPS + 1))
        rng = random.Random(head["seed"])
        for r in steps:
            assert (r["cycle"], r["region_seed"]) == (rng.choice(cycles), rng.randrange(10 ** 9))
            assert r["status"] in ("found", "none", "time") and (r["status"] == "found") == ("string" in r)
            assert r["by"] == "sat" or r["status"] == "none"


def test_every_string_taken_is_a_superpermutation_with_its_counts_and_a_lower_cost(runs, below):
    for rows in list(runs.values()) + list(below.values()):
        head = rows[0]
        d, mu = head["D"], head["MU"]
        route = PW.settle(PW.start_string(head["start"]))
        assert {k: head[k] for k in COUNTS} == PW.counts(route) and head["cost"] == PW.cost_of(route, d, mu)
        prev = head["cost"]
        for r in taken(rows[1:]):
            s = r["string"]
            route = R.route_of(s, 7)
            assert N.is_superpermutation(s, 7) and len(s) == r["L"] and R.string_of(route) == s
            assert {k: r[k] for k in COUNTS} == PW.counts(route)
            assert r["cost"] == PW.cost_of(route, d, mu) == d * r["L"] + mu * r["Y"] <= prev - 1
            prev = r["cost"]


def test_the_summary_counts_the_runs(runs, descents, below, summary):
    assert set(summary) == set(runs) | set(descents) | set(below) | {"published_met", "known_met", "new_strings",
                                                                       "stored_before"}
    for run, rows in runs.items():
        s, head, steps = summary[run], rows[0], rows[1:]
        status = [r["status"] for r in steps]
        assert s["start"] == int(run[-2:]) and s["start_counts"] == {k: head[k] for k in COUNTS}
        assert s["start_rows"] == rows_of(head)
        assert (s["regions"], s["found"], s["none"], s["time"]) == (
            len(steps), status.count("found"), status.count("none"), status.count("time"))
        assert s["none_bound"] == sum(r["status"] == "none" and r["by"] != "sat" for r in steps)
        assert s["none_bound"] + s["none_sat"] == s["none"]
        assert s["path"] == [[r["step"], r["L"], rows_of(r), 720 - 5 * r["X"]] for r in taken(steps)]


def test_the_strings_of_5905_are_published_and_the_longer_ones_known_or_new(runs, below, summary, new_lines):
    pub = {N.canon(s): i for i, s in enumerate(RL.published())}
    met = {}
    for run, rows in list(runs.items()) + list(below.items()):
        for r in taken(rows[1:]):
            met.setdefault(N.canon(r["string"]), (run, r["step"]))
    short = {c: v for c, v in met.items() if len(c) <= 5905}
    assert set(short) <= set(pub)
    assert summary["published_met"] == sorted(
        [dict(name=RL.sha(c), published=pub[c], first_run=v[0], first_step=v[1]) for c, v in short.items()],
        key=lambda e: e["name"])
    known = {e["name"] for e in summary["known_met"]}
    new = {x[4] for x in new_lines}
    assert {RL.sha(c) for c in new} | known == {RL.sha(c) for c in met if len(c) > 5905}
    assert not known & {RL.sha(c) for c in new}
    for length, name, run, step, s in new_lines:
        assert len(s) == int(length) > 5905 and RL.sha(s) == name and N.canon(s) == s and met[s] == (run, int(step))
    assert new_lines == sorted(new_lines, key=lambda x: (int(x[0]), x[1]))
    assert summary["new_strings"] == [dict(length=int(x[0]), name=x[1], run=x[2], step=int(x[3])) for x in new_lines]


def test_the_string_of_issue_140s_walks_met_again_is_listed_as_stored_before(runs, descents, below, summary):
    """Issue 140's price walks listed their strings as new (`data/price_walk/new_strings.txt`); the one these walks
    met again is listed here among the strings stored before, with that file.  So `tests/test_price_walk.py` leaves
    this folder out when it looks for those strings in the other data files."""
    lines = (ROOT / "data" / "price_walk" / "new_strings.txt").read_text().splitlines()
    earlier = {x.split()[4] for x in lines if len(x.split()) == 5}
    assert len(earlier) == 32
    met = {N.canon(r["string"]) for rows in list(runs.values()) + list(descents.values()) + list(below.values())
           for r in taken(rows[1:])}
    again = {RL.sha(c) for c in met & earlier}
    known = {e["name"]: e for e in summary["known_met"]}
    assert again == {"cc4a20a0544fa755"}
    assert all("data/price_walk/new_strings.txt" in known[name]["files"] for name in again)


def test_names_are_found_as_a_plain_search_finds_them():
    names = {"0123456789abcdef", "1234123412341234", "abcdefabcdefabcd"}
    for t in ("x0123456789abcdefx", "ff0123456789abcdef00", "1234123412341234", "7" * 40, "abcdefabcdefabcdef",
              "0123456789abcde", "1111234123412341234", "a1234123412341234"):
        assert names_in(t, names) == {n for n in names if n in t}


def test_the_new_strings_are_in_no_other_data_file_and_the_known_ones_are(summary, new_lines):
    new = {x[4] for x in new_lines}
    names = {x[1] for x in new_lines} | {e["name"] for e in summary["known_met"]}
    lengths = {len(s) for s in new} | {e["length"] for e in summary["known_met"]}
    pat = re.compile("(?<![0-9])[1-7]{%d,%d}(?![0-9])" % (min(lengths), max(lengths)))
    words, seen = set(), set()
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and not p.is_relative_to(DATA):
            for t in SS.texts(p, DATA):  # but for the corpus's copies of this folder's
                words.update(w for w in pat.findall(t) if len(w) in lengths)
                seen |= names_in(t, names)
    stored = {RL.sha(N.canon(w)) for w in words if len(set(w)) == 7 and N.is_superpermutation(w, 7)}
    assert not (stored | seen) & {x[1] for x in new_lines}
    for e in summary["known_met"]:
        assert (e["name"] in stored) == e["by_string"] and (e["name"] in seen) == bool(e["files"])
        assert e["name"] in stored | seen


def test_the_tool_replays_the_first_steps_of_the_walk_from_class_1(runs, tmp_path):
    pytest.importorskip("numba")  # the Lagrangian bound compiled; the plain one gives the same numbers, slowly
    rows = runs["D2_from_01"]
    head = rows[0]
    first = [r["step"] for r in taken(rows[1:])][:2]
    upto = first[-1]
    assert not any(r["status"] == "time" for r in rows[1:upto + 1])
    out = tmp_path / "walk.jsonl"
    # a longer time limit than the run's 60 seconds, so that a slow machine answers as the run did
    PW.walk(head["start"], 2, 1, 80, 600, upto, head["seed"], str(out))
    got = [json.loads(x) for x in open(out)]

    def same(r):
        return {k: v for k, v in r.items() if k not in ("run", "seconds")}

    assert [same(r) for r in got[1:]] == [same(r) for r in rows[1:upto + 1]]
    assert [r["step"] for r in taken(got[1:])] == first


def test_the_descents_start_from_strings_the_walks_took_and_find_nothing_shorter(runs, descents, summary):
    cycles = sorted(R.neighbours(7))
    assert sorted(descents) == ["descent_from_51_1", "descent_from_78_0", "descent_from_91_0"]
    for run, rows in descents.items():
        head, steps = rows[0], rows[1:]
        src, i = head["start"].rsplit(":", 1)
        a = int(src[-2:])
        assert run == f"descent_from_{a:02d}_{i}" and src == f"D2_from_{a:02d}"
        s0 = [r["string"] for r in taken(runs[src][1:])][int(i)]
        assert PW.start_string(head["start"]) == s0  # the tool reads the start from the harvest's runs
        c = PW.counts(PW.settle(s0))
        assert (head["D"], head["MU"], head["size"], head["seconds"], head["seed"]) == (1, 0, 80, 60, 5000 + a)
        assert head["cap"] == c["Y"] and {k: head[k] for k in COUNTS} == c and head["cost"] == c["L"]
        assert [r["step"] for r in steps] == list(range(1, 1001))
        rng = random.Random(head["seed"])
        for r in steps:
            assert (r["cycle"], r["region_seed"]) == (rng.choice(cycles), rng.randrange(10 ** 9))
            assert r["status"] in ("none", "time") and (r["status"] == "time") <= (r["seconds"] >= 60)
        d = summary[run]
        assert (d["start_run"], d["start_index"], d["start_name"]) == (src, int(i), RL.sha(N.canon(s0)))
        assert d["start_counts"] == c
        assert (d["start_rows"], d["start_main_path"], d["cap"]) == (rows_of(c), 720 - 5 * c["X"], c["Y"])
        assert (d["regions"], d["time"]) == (len(steps), sum(r["status"] == "time" for r in steps))
        assert d["none_bound"] == sum(r["status"] == "none" and r["by"] != "sat" for r in steps)
        assert d["none_sat"] == sum(r["status"] == "none" and r["by"] == "sat" for r in steps)
    # a 5,905 with Y at most the cap would be new: every published string has more letters of joins beyond two
    assert max(summary[run]["cap"] for run in descents) < min(PW.counts(PW.settle(s))["Y"] for s in RL.published())


def test_the_tool_replays_the_first_steps_of_the_descent_from_class_51(descents, tmp_path):
    pytest.importorskip("numba")
    rows = descents["descent_from_51_1"]
    head = rows[0]
    upto = 14  # two regions settled by SAT among them (steps 10 and 14)
    assert sum(r["by"] == "sat" for r in rows[1:upto + 1]) == 2
    out = tmp_path / "descent.jsonl"
    PW.walk(head["start"], 1, 0, 80, 600, upto, head["seed"], str(out), cap="start")
    got = [json.loads(x) for x in open(out)]

    def same(r):
        return {k: v for k, v in r.items() if k not in ("run", "seconds")}

    assert same(got[0]) == same(head)
    assert [same(r) for r in got[1:]] == [same(r) for r in rows[1:upto + 1]]


def test_the_walks_below_the_line_start_on_it_and_count_their_regions(runs, below, summary):
    cycles = sorted(R.neighbours(7))
    starts = ["published:78", "published:91", "D2_from_51:1", "D2_from_42:2", "D2_from_78:5", "D2_from_42:5",
              "D2_from_51:7"]
    assert sorted(below) == sorted(f"below_D4_from_{x.replace(':', '_')}" for x in starts)
    for j, start in enumerate(starts):
        run = f"below_D4_from_{start.replace(':', '_')}"
        head, steps = below[run][0], below[run][1:]
        assert (head["start"], head["D"], head["MU"], head["size"], head["seconds"], head["seed"], head["cap"]) == (
            start, 4, 1, 80, 60, 6000 + j, None)
        assert head["cost"] == 4 * 5905 + 66  # on the line: each start has Y = 66 - 4 (L - 5905)
        d = summary[run]
        # 300 regions each, unless the memory limit stopped the walk (the summary says where)
        assert [r["step"] for r in steps] == list(range(1, (300 if "stopped" not in d else d["stopped"]) + 1))
        rng = random.Random(head["seed"])
        for r in steps:
            assert (r["cycle"], r["region_seed"]) == (rng.choice(cycles), rng.randrange(10 ** 9))
            assert r["status"] in ("found", "none", "time") and (r["status"] == "time") <= (r["seconds"] >= 60)
        s0 = PW.start_string(start)
        c = PW.counts(PW.settle(s0))
        assert (d["start"], d["start_name"], d["start_counts"], d["start_cost"]) == (
            start, RL.sha(N.canon(s0)), c, head["cost"])
        assert (d["start_rows"], d["start_main_path"]) == (rows_of(c), 720 - 5 * c["X"])
        status = [r["status"] for r in steps]
        assert (d["regions"], d["found"], d["time"]) == (len(steps), status.count("found"), status.count("time"))
        assert d["none_bound"] == sum(r["status"] == "none" and r["by"] != "sat" for r in steps)
        assert d["none_bound"] + d["none_sat"] == status.count("none")
        assert d["path"] == [[r["step"], r["L"], rows_of(r), 720 - 5 * r["X"], r["cost"]] for r in taken(steps)]


def test_the_least_letters_of_joins_beyond_two_lie_on_one_line(runs, below):
    line = 4 * 5905 + 66
    assert min(PW.counts(PW.settle(s))["Y"] for s in RL.published()) == 66  # the line starts at the published strings
    least = {}
    for rows in list(runs.values()) + list(below.values()):
        for r in taken(rows[1:]):
            least[r["L"]] = min(least.get(r["L"], r["Y"]), r["Y"])
            assert 4 * r["L"] + r["Y"] >= line  # no string taken lies below the line
    assert [least[L] for L in range(5905, 5911)] == [66, 62, 58, 54, 50, 46]  # and from 5,905 to 5,910 it is reached
