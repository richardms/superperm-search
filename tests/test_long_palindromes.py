"""Checks for experiments/long_palindromes (issue 102): the compiled lister of mirror-symmetric main paths."""
from __future__ import annotations

import gzip
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "long_palindromes"))
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))

import list_paths  # noqa: E402
import lister  # noqa: E402

from superperm.forest import settle  # noqa: E402
from superperm.routes import lay, mirror, parse  # noqa: E402

PURE = (["321", "4321"], [6, 4, 3])
OTHER = ["213", "132", "312"]
KNOWN = "4666446666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666446664"
DATA = ROOT / "data" / "long_palindromes"


def python_list(kmax, vmin, joins, rows):
    out = []
    nodes = list_paths.grow(kmax, vmin, joins, rows, lambda text, total: out.append((text, total)))
    return sorted(out), nodes


def test_same_lists_as_the_python_lister():
    for kmax, vmin, joins, rows in [(9, 5, *PURE), (12, 10, *PURE), (6, 0, ["321", "4321", "4312"], [6, 5, 4, 3, 2]),
                                    (6, 5, ["321", "312", "231", "132", "213"], [6, 5, 4, 3])]:
        old, nodes_old = python_list(kmax, vmin, joins, rows)
        new, hist, nodes = lister.grow(kmax, vmin, joins, rows, keep_all=True)
        assert old == sorted((text, value) for text, value, _, _ in new) and nodes == nodes_old
        assert sum(a for a, b in hist.values()) == len(old)
        for text, value, rows_, _ in new[:50]:
            L = lay(text, 7, 0)
            assert (len(L.rows), int(L.score)) == (rows_, value) and mirror(text) == text
        parts = [p for i in range(3) for p in lister.grow(kmax, vmin, joins, rows, i, 3, keep_all=True)[0]]
        assert sorted(parts) == sorted(new)


def test_the_first_test_is_a_proof():
    new, hist, _ = lister.grow(10, 5, *PURE, keep_all=True)
    failing = [text for text, _, _, good in new if not good]
    assert failing and len(failing) == sum(a - b for a, b in hist.values())
    for text in failing[:60]:                          # no whole 2-cycle for some 1-cycle: the finisher needs no step
        assert settle(text, 7, 0, 1000)[::2] == ("dead", 0)
    passing = [text for text, _, _, good in new if good]
    assert any(settle(text, 7, 0, 1000)[2] > 0 for text in passing[:60])


def _right_half(text):
    rows = parse(text)
    k = len(rows) // 2
    return [(rows[i - 1][1], rows[i][0]) for i in range(len(rows) - k, len(rows))]       # (join before the row, row)


def _in_family(text, most, special):
    half = _right_half(text)
    first = next((i for i, (j, d) in enumerate(half) if j in OTHER), None)
    if first is None:
        return all(d != 5 for j, d in half)
    return (all(d != 5 for j, d in half[:first]) and len(half) - first <= most
            and sum(j in OTHER for j, d in half) <= special)


def test_end_parts_against_the_wide_python_list():
    wide, _ = python_list(7, 5, PURE[0] + OTHER, [6, 5, 4, 3])
    sizes = []
    for most, special in [(7, 7), (3, 1), (5, 2), (2, 2)]:
        want = [t for t in wide if _in_family(t[0], most, special)]
        new = lister.grow(7, 5, *PURE, keep_all=True, end_joins=OTHER, end_rows=[5], end_most=most,
                          end_special=special)[0]
        assert want == sorted((text, value) for text, value, _, _ in new)
        sizes.append(len(want))
    assert sizes[0] > sizes[2] > sizes[1] > 0 and len(wide) > sizes[0]


def test_the_known_palindrome_is_of_the_pure_kind_and_can_be_finished():
    assert mirror(KNOWN) == KNOWN and _in_family(KNOWN, 0, 0)
    assert {d for d, j in parse(KNOWN)} == {6, 4, 3} and {j for d, j in parse(KNOWN) if j} == {"321", "4321"}
    # by its path: experiments/sym_chains has a decide.py too, and tests/test_sym_chains.py loads that one first
    spec = importlib.util.spec_from_file_location("long_palindromes_decide",
                                                  ROOT / "experiments" / "long_palindromes" / "decide.py")
    decide = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(decide)
    r = decide.one(({"route": KNOWN, "rows": 70, "value": 15}, 100_000, 0))
    assert (r["result"], r["length"]) == ("works", 5905)


def _check_archive(rows, name, verdicts):
    counts = json.loads((DATA / f"counts_{name}.json").read_text())["counts"]
    assert Counter((r["rows"], r["value"]) for r in rows) == {
        (n, value): passed for n, value, _, passed in counts if passed
    }
    assert len({r["route"] for r in rows}) == len(rows)
    assert Counter(r["result"] for r in rows) == verdicts


def _central_twos(rows):
    return Counter(r["result"] for r in rows
                   if r["rows"] % 2 and parse(r["route"])[r["rows"] // 2][0] == 2)


@pytest.mark.skipif(not (DATA / "verdicts_pure.jsonl.gz").exists(), reason="data file not there")
def test_the_collector_wants_every_part_once(tmp_path):
    # A part without a passing main path leaves only its number to tell that it was given twice.
    collect = ROOT / "experiments" / "long_palindromes" / "collect.py"
    (tmp_path / "decided.jsonl").write_text("")
    for name, part in [("p0", 0), ("p1", 1), ("again", 0)]:
        (tmp_path / f"{name}.jsonl").write_text("")
        (tmp_path / f"{name}.jsonl.counts.json").write_text(json.dumps(dict(
            kmax=3, vmin=5, joins=["321"], rows=[6, 4, 3], ends={}, part=part, nparts=2, nodes=7, seconds=1.0,
            counts=[[6, 5, 1, 0]])))

    def run(*names):
        return subprocess.run([sys.executable, str(collect), "few", "out", "decided.jsonl",
                               *(f"{name}.jsonl" for name in names)], cwd=tmp_path, capture_output=True, text=True)

    assert run("p1", "p0").returncode == 0
    assert json.load(open(tmp_path / "out" / "counts_few.json"))["counts"] == [[6, 5, 2, 0]]
    for names in [("p0", "again"), ("p0",), ("p0", "p1", "again")]:
        r = run(*names)
        assert r.returncode != 0 and "exactly once" in r.stderr


def test_stored_verdicts_of_the_pure_list():
    rows = [json.loads(x) for x in gzip.open(DATA / "verdicts_pure.jsonl.gz", "rt")]
    works = [r for r in rows if r["result"] == "works"]
    assert [r["route"] for r in works] == [KNOWN] and works[0]["length"] == 5905
    assert all(r["result"] == "dead" for r in rows if r["rows"] >= 56 and r["route"] != KNOWN)
    still = [r for r in rows if r["result"] == "open"]          # the undecided short ones of issues 82 and 94
    assert len(still) == 14 and all(r["value"] == 15 and r["rows"] <= 37 for r in still)
    _check_archive(rows, "pure", dict(dead=27_872, works=1, open=14))
    assert _central_twos(rows) == dict(dead=1_702, open=1)


@pytest.mark.skipif(not (DATA / "verdicts_ends.jsonl.gz").exists(), reason="data file not there")
def test_with_end_parts_confirmed_finishes_match_known_palindromes_of_5905():
    rows = [json.loads(x) for x in gzip.open(DATA / "verdicts_ends.jsonl.gz", "rt")]
    _check_archive(rows, "ends", dict(dead=82_030, works=13, open=14))
    assert _central_twos(rows) == dict(dead=6_695, open=1)
    works = {r["route"] for r in rows if r["result"] == "works"}
    known = {json.loads(x)["route"] for x in open(ROOT / "data" / "cross_finish" / "every_finish_5905.jsonl")}
    assert len(known) == 91 and works == {t for t in known if mirror(t) == t} and len(works) == 13 and KNOWN in works
    # Section 9 allows rows of 5 throughout, but only joins 321 and [4321].
    extra_joins = {t for t in works if any(j not in ("", "321", "4321") for _, j in parse(t))}
    with_fives = {t for t in works if any(d == 5 for d, _ in parse(t))}
    assert extra_joins == works - {KNOWN}
    assert with_fives <= extra_joins and len(with_fives) == 7
    assert all(_in_family(t, 7, 2) for t in works)               # the known ends: at most 7 rows, 2 other joins
    pure = {r["route"]: r["result"] for r in gzip.open(DATA / "verdicts_pure.jsonl.gz", "rt").read().splitlines()
            for r in [json.loads(r)]}
    here = {r["route"]: r["result"] for r in rows}
    assert all(here[t] == res for t, res in pure.items())        # the wider list contains the first one
    still = sorted(t for t, res in here.items() if res == "open")
    assert still == sorted(t for t, res in pure.items() if res == "open")
    sat = {r["route"]: r["result"] for r in map(json.loads, gzip.open(
        ROOT / "data" / "sat_finish" / "mirror_value15_any_finish.jsonl.gz", "rt"))}
    pairs = [r for r in map(json.loads, gzip.open(ROOT / "data" / "mirror_finish" / "verdicts.jsonl.gz", "rt"))
             if r["route"] in still]
    assert len(still) == 14 and all(sat[t] == "open" for t in still)      # the ones issue 82 left open
    assert {r["route"] for r in pairs} == set(still) and all(r["result"] == "dead" for r in pairs)



SHORT_5906 = ["666466646646664666", "666366466646646664663666", "666646646636636646646666",
              "66466466466644666466466466"]


@pytest.mark.skipif(not (DATA / "verdicts_pure_value10.jsonl.gz").exists(), reason="data file not there")
def test_stored_verdicts_of_the_value_10_list():
    rows = [json.loads(x) for x in gzip.open(DATA / "verdicts_pure_value10.jsonl.gz", "rt")]
    counts = json.load(open(DATA / "counts_pure_value10.json"))
    assert counts["only_value"] == 10
    _check_archive(rows, "pure_value10", dict(dead=61_269, works=4, open=1_561))
    assert all(r["value"] == 10 and mirror(r["route"]) == r["route"] and lay(r["route"], 7, 0).score == 10
               for r in rows[::97])
    assert sorted(r["route"] for r in rows if r["result"] == "works") == sorted(SHORT_5906)
    known = {r["route"] for r in map(json.loads, gzip.open(ROOT / "data" / "mirror_finish" / "verdicts.jsonl.gz", "rt"))
             if r["result"] == "works"}
    assert set(SHORT_5906) <= known                              # main paths of 5,906 with a finish on file
    assert all(r["result"] == "dead" for r in rows if r["rows"] >= 46)
    assert max(r["rows"] for r in rows if r["result"] == "open") == 44
    found, hist, nodes = lister.grow(15, 10, *PURE)              # the short end of the list, made again
    assert {t for t, value, _, _ in found if value == 10} == {r["route"] for r in rows if r["rows"] <= 31}
    for r in [r for r in rows if r["result"] == "dead" and r.get("tool") == "settle" and r["steps"] <= 2000][::2500]:
        assert settle(r["route"], 7, 0, 100_000)[0] == "dead"
