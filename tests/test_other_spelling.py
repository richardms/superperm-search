"""Tests for experiments/between_ends/lay_other.py (issue 292, docs/other_spelling.md): the ends of the other spelling
of each main path laid anew; checked against the runs in data/other_spelling."""
from __future__ import annotations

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
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from chains import join_codes  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import build_string, lay, mirror  # noqa: E402

DATA = ROOT / "data" / "other_spelling"
STARTS = [json.loads(x) for x in lzma.open(DATA / "starts.jsonl.xz", "rt")]
PER = {(r["run"], r["start"]): r for r in (json.loads(x) for x in lzma.open(DATA / "start_runs.jsonl.xz", "rt"))}
LAID = [json.loads(x) for x in lzma.open(DATA / "laid.jsonl.xz", "rt")]
VERDICTS = ("works", "dead", "sat_works", "sat_dead", "sat_open")
ALL3 = join_codes("all3")


def census(s):
    """The census reading of a string: the main path read from it or from its reverse, the lower M (the first on a
    tie)."""
    best = None
    for t in (s, s[::-1]):
        got = G.main_path_of(t)
        if got:
            m = len(lay(got[0], 7).cycles)
            if best is None or m < best[0]:
                best = (m, got[0])
    return best


def start(run, i):
    return next(r for r in STARTS if r["run"] == run and r["i"] == i)


def string_of(row):
    """The string of a start, as the runs had it (its canonical form): the K-th word of L letters 1 to 7 in the
    texts of the file named in held_at, which holds its class."""
    f, L, k = row["held_at"]
    pat = re.compile(r"(?<![0-9])[1-7]{5909,5911}(?![0-9])")
    j = 0
    for t in SS.texts(ROOT / f):
        for w in pat.findall(t):
            if len(w) == L:
                if j == k:
                    return N.canon(w)
                j += 1
    raise AssertionError(row["held_at"])


def laid_rows(run, i):
    return sorted((r["route"], r["settle"], r["sat"], r["why"]) for r in LAID if r["run"] == run and r["start"] == i)


@pytest.mark.parametrize("run,i", [("o10_9", 3), ("o10_9", 8), ("o10_9", 58)])
def test_a_start_is_laid_again_the_same(run, i):
    """Small starts (laid first with the key alone, then the difference): the same other spellings, the same number
    of main paths decided, the same verdicts and the same lines."""
    row = start(run, i)
    s = string_of(row)
    assert census(s) == (row["M"], row["route"])
    want = PER[(run, i)]
    rows, summ = lay_other.lay_other_start(row["route"], s, 10, 5, ALL3, 8, 10000, want["sat_limit"], i)
    assert lay_other.other_spellings(row["route"], s) == row["others"] and summ["others"] == want["others"]
    assert summ["extensions"] == want["laid"] and summ["by_loops"] == want["by_loops"]
    assert summ["summary"] == {k: want[k] for k in VERDICTS if k in want}
    assert sorted((r["route"], r["settle"], r.get("sat"), r["why"]) for r in rows) == laid_rows(run, i)


def test_the_extra_pass_decides_only_what_the_key_alone_skips():
    """--extra on a start laid in two passes decides its main paths laid because of their loops, and no other."""
    (run, i), want = next((k, v) for k, v in sorted(PER.items(), key=lambda kv: kv[1]["laid"])
                          if v["two_passes"] and v["by_loops"])
    row = start(run, i)
    rows, summ = lay_other.lay_other_start(row["route"], string_of(row), 10, 5, ALL3, 8, 10000, want["sat_limit"], i,
                                           extra=True)
    assert summ["extensions"] == summ["by_loops"] == want["by_loops"] and summ["extra"]
    assert all(r["why"] == "loops" for r in rows)
    assert sorted((r["route"], r["settle"], r.get("sat"), r["why"]) for r in rows) == [
        x for x in laid_rows(run, i) if x[3] == "loops"]


def test_the_other_spelling_is_the_same_main_path_spelled_otherwise():
    for row in STARTS[:: max(1, len(STARTS) // 12)]:
        for o in row["others"]:
            assert o not in (row["route"], mirror(row["route"]))
            assert extend.ident(o) == extend.ident(row["route"]) and lay(o, 7).score == lay(row["route"], 7).score


def test_the_working_main_paths_are_new_extensions_of_the_other_spelling():
    """Each working main path of a start is an extension of an other spelling; laid for its key, none of the
    route's extensions has its 1-cycles in that order (so the census reading never lays it); laid for its loops, its
    eligible pure loops differ from those of the route's extension with that key."""
    works = [r for r in LAID if r["settle"] == "works" or r["sat"] == "works" or r["retry"] == "works"]
    byr = {}
    for r in works:
        byr.setdefault((r["run"], r["start"]), []).append(r)
    for (run, i), rs in sorted(byr.items(), key=lambda kv: PER[kv[0]]["laid"])[:2]:
        row = start(run, i)
        mine = {}
        for e, k in lay_other.keyed(row["route"], 10, 5, ALL3, 8):
            mine.setdefault(k, e)
        theirs = {e: k for o in row["others"] for e, k in lay_other.keyed(o, 10, 5, ALL3, 8)}
        for r in rs:
            assert r["route"] in theirs, r["route"]
            k = theirs[r["route"]]
            if r["why"] == "key":
                assert k not in mine, r["route"]
            elif k in mine:
                assert lay_other.loops_digest(r["route"]) != lay_other.loops_digest(mine[k]), r["route"]


def test_a_working_main_path_builds_a_string():
    works = sorted((r for r in LAID if r["sat"] == "works"), key=lambda r: (r["M"], r["route"]))
    from satfin import finish
    for r in works[:1] + works[-1:]:
        f = finish(r["route"], "full", 60, "cadical195")
        assert f["result"] == "works"
        s = build_string(r["route"], f["loops"])
        assert is_superpermutation(s, 7) and len(s) == {"o10_9": 5909, "o11_10": 5910, "o9_8": 5908,
                                                         "p9_8": 5908}[r["run"]]


def test_lay_other_can_be_stopped_and_started_again(tmp_path):
    rows = [start("o10_9", i) for i in (3, 8)]
    src = tmp_path / "starts.jsonl"
    src.write_text("".join(json.dumps(dict(route=r["route"], string=string_of(r))) + "\n" for r in rows))
    out = tmp_path / "out.jsonl"
    lay_other.main([str(src), "0", "1", "10", "5", "8", "all3", "10000", "3", str(out)])
    lay_other.main([str(src), "0", "2", "10", "5", "8", "all3", "10000", "3", str(out)])
    got = [json.loads(x) for x in out.read_text().split("\n") if x]
    assert [g["start"] for g in got if "summary" in g] == [0, 1]
    assert [g["extensions"] for g in got if "summary" in g] == [PER[("o10_9", 3)]["laid"], PER[("o10_9", 8)]["laid"]]
    assert [g["by_loops"] for g in got if "summary" in g] == [PER[("o10_9", 3)]["by_loops"],
                                                              PER[("o10_9", 8)]["by_loops"]]
