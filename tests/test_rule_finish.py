"""Rule finish (issue 47): the rule behind the 5,908 string, the strings it gives, and the repair finisher."""
import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("ortools")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "rule_finish"))

from superperm.corpus import canonical, decode  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import lay  # noqa: E402


def test_rule_explains_the_5908_string():
    from read_rules import best_rule, parents

    s = (ROOT / "data/known/5908-egan.txt").read_text().split()[0]
    text, loops = decode(s, 7)
    par = parents(text, loops)
    agree, still, side, table = best_rule(par)
    assert (len(par), agree, side) == (715, 715, 1)
    assert sorted(table.values()) == sorted(table)  # the table is a single cycle through the six other symbols
    x, seen = next(iter(table)), set()
    while x not in seen:
        seen.add(x)
        x = table[x]
    assert len(seen) == 6


def test_best_rule_excludes_illegal_hops():
    from read_rules import best_rule, parents

    path = ROOT / "data/corpus/first_corpus/strings_5906.txt"
    for line in path.read_text().splitlines():
        text, loops = decode(line, 7)
        if text == "666646646636636646646666":
            break
    else:
        raise AssertionError("missing 5,906 control")
    par = parents(text, loops)
    agree, still, _, table = best_rule(par)
    assert (agree, len(par)) == (242, 590)
    assert set(table) == set(range(7)) - {still}
    assert all(x not in (still, b) for b, x in table.items())


def test_rule_strings_for_one_row():
    from rulefit import rule_strings

    res = rule_strings("5")
    assert len(res) == 12
    assert all(len(r[4]) == 5908 and is_superpermutation(r[4], 7) for r in res)
    classes = {canonical(r[4]) for r in res}
    assert len(classes) == 6
    stored = [json.loads(l) for l in open(ROOT / "data/rule_finish/strings_5908_by_rule.jsonl")]
    assert {r["string"] for r in stored} == classes
    assert sum(not r["known_before"] for r in stored) == 5


def test_whole_three_cycle_fits_but_leaves_rings():
    from rulefit import fits, rule_strings

    assert len(fits(lay("66666", 7, 0).cycles)) == 10
    assert rule_strings("66666", limit=200) == []
    assert fits(lay("666646664466646666", 7, 0).cycles) == []


def test_repair_finishes_the_record_main_path():
    from repair import repair

    text = None
    for line in gzip.open(ROOT / "data/route_training_set/routes.jsonl.gz", "rt"):
        r = json.loads(line)
        if r.get("n") == 7 and r["kind"] == "kernel" and r["label"] == "works" and r["goal"] == 5905:
            text = r["route"]
            break
    for seed in range(4):
        res, loops, used = repair(text, 7, 0, 30_000_000, 0.2, seed)
        if res == "works":
            break
    assert res == "works" and len(loops) == 66
