"""Tests for experiments/between_ends/lay_spellings.py (issue 299, docs/right_of_gap.md): every spelling of a main
path among its stored classes, its ends laid anew; checked against the runs in data/right_of_gap."""
from __future__ import annotations

import functools
import json
import lzma
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
for d in ("sym_chains", "region_walk", "region_control", "price_walk", "gather_corpus", "sat_finish"):
    if str(ROOT / "experiments" / d) not in sys.path:
        sys.path.append(str(ROOT / "experiments" / d))
BETWEEN = str(ROOT / "experiments" / "between_ends")
if BETWEEN not in sys.path:   # last: experiments/between_ends has its own walk.py (tests/test_symbol_reinsert.py)
    sys.path.append(BETWEEN)
import extend  # noqa: E402
import gather as G  # noqa: E402
import lay_other  # noqa: E402
import lay_spellings as LS  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from chains import join_codes  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

DATA = ROOT / "data" / "right_of_gap"
STARTS = [json.loads(x) for x in lzma.open(DATA / "starts.jsonl.xz", "rt")]
PER = {(r["run"], r["start"]): r for r in (json.loads(x) for x in lzma.open(DATA / "start_runs.jsonl.xz", "rt"))}
LAID = [json.loads(x) for x in lzma.open(DATA / "laid.jsonl.xz", "rt")]
VERDICTS = ("works", "dead", "sat_works", "sat_dead", "sat_open")
ALL3 = join_codes("all3")
SPELLING_RUNS = ("a7_6", "a8_7")


@functools.lru_cache(maxsize=None)
def words_of(f, L):
    """The words of L letters 1 to 7 in the texts of a data file, in order."""
    pat = re.compile(r"(?<![0-9])[1-7]{%d}(?![0-9])" % L)
    return tuple(w for t in SS.texts(ROOT / f) for w in pat.findall(t))


def class_of(at):
    """A stored class (its canonical form): the K-th word of L letters in the file, as [file, L, K]."""
    f, L, k = at
    return N.canon(words_of(f, L)[k])


def start(run, i):
    return next(r for r in STARTS if r["run"] == run and r["i"] == i)


def laid_rows(run, i):
    return sorted((r["route"], r["settle"], r["sat"], r["why"]) for r in LAID if r["run"] == run and r["start"] == i)


def picks(run, want, k):
    """k starts of a run of lay_spellings.py that pass the test `want`, the fewest main paths laid first."""
    rs = [r for r in STARTS if r["run"] == run and (run, r["i"]) in PER and want(r, PER[(run, r["i"])])]
    return sorted(rs, key=lambda r: (PER[(run, r["i"])]["laid"], r["i"]))[:k]


def no_open(r, p):
    """Laid something, and the SAT finisher left nothing open (its verdicts do not hang on the clock)."""
    return p["laid"] and not p.get("sat_open") and not p.get("sat_works")


@pytest.mark.parametrize("run", SPELLING_RUNS)
def test_the_spellings_are_those_the_classes_read_as(run):
    """The classes of a start are stored classes of its main path; its spellings are those they and their reverses
    read as (not the route or its mirror image, a spelling and its mirror image once)."""
    for r in picks(run, lambda r, p: r["classes"] >= 2 and r["spellings"], 3):
        cs = [class_of(at) for at in r["class_at"]]
        assert len(set(cs)) == r["classes"] == len(cs)
        for c in cs:
            got = [G.main_path_of(t) for t in (c, c[::-1])]
            assert any(g and extend.ident(g[0]) == extend.ident(r["route"]) for g in got)
        assert LS.spellings(r["route"], cs) == r["spellings"]
        for o in r["spellings"]:
            assert o not in (r["route"], mirror(r["route"])) and mirror(o) not in r["spellings"]
            assert extend.ident(o) == extend.ident(r["route"]) and lay(o, 7).score == lay(r["route"], 7).score


def test_one_class_gives_the_spellings_of_lay_other():
    """For one class, the spellings are lay_other.py's other spellings of its string, a mirror image once; the
    reversed string and a class given twice give the same."""
    seen = 0
    for r in STARTS:
        if r["run"] not in SPELLING_RUNS or not r["spellings"]:
            continue
        s = class_of(r["class_at"][0])
        theirs = lay_other.other_spellings(r["route"], s)
        once = [o for j, o in enumerate(theirs) if mirror(o) not in theirs[:j]]
        mine = LS.spellings(r["route"], [s])
        assert mine == once and set(mine) <= set(r["spellings"])
        back = LS.spellings(r["route"], [s[::-1]])   # the same spellings, a mirror image perhaps in place of one
        assert {min(o, mirror(o)) for o in back} == {min(o, mirror(o)) for o in mine} and len(back) == len(mine)
        assert LS.spellings(r["route"], [s, s]) == mine
        seen += 1
        if seen == 4:
            break
    assert seen


@pytest.mark.parametrize("run", SPELLING_RUNS)
def test_a_start_is_laid_again_the_same(run):
    """The same spellings, the same number of main paths decided, the same verdicts and the same lines."""
    for r in picks(run, no_open, 2):
        want = PER[(run, r["i"])]
        cs = [class_of(at) for at in r["class_at"]]
        rows, summ = LS.lay_spellings_start(r["route"], cs, 10, 5, ALL3, 8, 10000, want["sat_limit"], r["i"])
        assert summ["others"] == want["spellings"] == len(r["spellings"]) and summ["classes"] == r["classes"]
        assert summ["extensions"] == want["laid"] and summ["by_loops"] == want["by_loops"]
        assert summ["summary"] == {k: want[k] for k in VERDICTS if k in want}
        assert sorted((x["route"], x["settle"], x.get("sat"), x["why"]) for x in rows) == laid_rows(run, r["i"])


def test_lay_spellings_can_be_stopped_and_started_again(tmp_path):
    rows = picks("a7_6", no_open, 2)
    src, classes = tmp_path / "starts.jsonl", tmp_path / "classes.jsonl"
    src.write_text("".join(json.dumps(dict(route=r["route"], string=class_of(r["held_at"]))) + "\n" for r in rows))
    with open(classes, "w") as fh:
        for r in rows:
            for at in r["class_at"]:
                fh.write(json.dumps(dict(route=r["route"], string=class_of(at))) + "\n")
    out = tmp_path / "out.jsonl"
    LS.main([str(src), str(classes), "0", "1", "10", "5", "8", "all3", "10000", "3", str(out)])
    LS.main([str(src), str(classes), "0", "2", "10", "5", "8", "all3", "10000", "3", str(out)])
    got = [json.loads(x) for x in out.read_text().split("\n") if x]
    assert [g["start"] for g in got if "summary" in g] == [0, 1]
    assert [g["extensions"] for g in got if "summary" in g] == [PER[("a7_6", r["i"])]["laid"] for r in rows]
    assert [g["classes"] for g in got if "summary" in g] == [r["classes"] for r in rows]
