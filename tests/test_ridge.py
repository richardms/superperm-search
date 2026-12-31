"""Tests for experiments/between_ends/lay_each.py (issue 289, docs/ridge.md): the ends of each main path laid anew
one start at a time, every laid main path decided; checked against the runs in data/ridge."""
from __future__ import annotations

import json
import lzma
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
BETWEEN = str(ROOT / "experiments" / "between_ends")
if BETWEEN not in sys.path:   # last: experiments/between_ends has its own walk.py (tests/test_symbol_reinsert.py)
    sys.path.append(BETWEEN)
import extend  # noqa: E402
import lay_each  # noqa: E402
from chains import join_codes  # noqa: E402
from satfin import finish  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import build_string, lay  # noqa: E402

DATA = ROOT / "data" / "ridge"
STARTS = [json.loads(x) for x in lzma.open(DATA / "starts.jsonl.xz", "rt")]
PER = {(r["run"], r["start"]): r for r in (json.loads(x) for x in lzma.open(DATA / "start_runs.jsonl.xz", "rt"))}
LAID = [json.loads(x) for x in lzma.open(DATA / "laid.jsonl.xz", "rt")]
VERDICTS = ("works", "dead", "sat_works", "sat_dead", "sat_open")
ALL3 = join_codes("all3")


def start(run, i):
    return next(r for r in STARTS if r["run"] == run and r["i"] == i)


def test_a_start_with_nothing_working_is_laid_again_the_same():
    i = 26        # 73 main paths of 5,909 laid, every one dead
    want = PER[("u10_9", i)]
    assert want["sat_limit"] == 60
    rows, summ = lay_each.lay_start(start("u10_9", i)["route"], 10, 5, ALL3, 8, 10000, 60, i)
    assert rows == [] and summ["start"] == i and summ["extensions"] == want["laid"]
    assert summ["summary"] == {k: want[k] for k in VERDICTS if k in want}


def test_a_start_with_working_main_paths_gives_the_same_main_paths():
    """Start 25 laid 15,536 main paths of 5,909, 24 of them work (the SAT finisher found each): the same candidates,
    and the same verdicts for the main paths written (the whole start takes about 90 s; see the test above)."""
    i = 25
    want = PER[("u10_9", i)]
    route = start("u10_9", i)["route"]
    count = {"extensions": 0}
    laid = list(extend.candidates([route], 10, 5, ALL3, 8, count))
    assert len(laid) == len(set(laid)) == count["extensions"] == want["laid"]
    mine = [r for r in LAID if r["run"] == "u10_9" and r["start"] == i]
    assert {r["route"] for r in mine} <= set(laid)
    assert sum(r["sat"] == "works" for r in mine) == want["sat_works"] == 24
    target = lay(route, 7).score + 5
    for r in mine:
        assert lay(r["route"], 7).score == target
        verdict, loops, nodes = settle(r["route"], 7, 0, 10000)
        assert verdict == r["settle"] == "open"
    for r in [r for r in mine if r["sat"] == "works"][:4]:
        f = finish(r["route"], "full", 60, "cadical195")
        assert f["result"] == "works"
        s = build_string(r["route"], f["loops"])
        assert s == f["string"] and len(s) == 5909 and is_superpermutation(s, 7)


def test_lay_each_can_stop_and_start_again(tmp_path):
    src = tmp_path / "starts.jsonl"
    src.write_text("".join(json.dumps(dict(route=start("u10_9", i)["route"])) + "\n" for i in (26, 26)))
    out = tmp_path / "out.jsonl"
    lay_each.main([str(src), "0", "1", "10", "5", "8", "all3", "10000", "60", str(out)])
    first = out.read_text()
    lay_each.main([str(src), "0", "2", "10", "5", "8", "all3", "10000", "60", str(out)])
    lines = [json.loads(x) for x in out.read_text().splitlines()]
    assert out.read_text().startswith(first) and [r["start"] for r in lines] == [0, 1]
    assert lines[0]["summary"] == lines[1]["summary"] and lines[0]["extensions"] == lines[1]["extensions"]
