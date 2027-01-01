"""Tools of issue 267: the record's middle, both ends laid anew at once, the bare middle, every finish."""
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
BETWEEN = str(ROOT / "experiments" / "between_ends")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, BETWEEN)
sys.path.insert(0, str(ROOT / "experiments" / "sym_chains"))

import bare_middle as BM  # noqa: E402
import decide_open  # noqa: E402
import extend  # noqa: E402
import finish_all  # noqa: E402
import record_middle as RM  # noqa: E402
import two_ends  # noqa: E402
from superperm.routes import lay, mirror, parse  # noqa: E402
from chains import join_codes  # noqa: E402

# Put between_ends last again (the tools above put it first when imported): it has a walk.py of its own, and
# tests/test_symbol_reinsert.py, collected before this file, imports experiments/symbol_reinsert/walk.py by the
# name `walk` only when its test runs.
while BETWEEN in sys.path:
    sys.path.remove(BETWEEN)
sys.path.append(BETWEEN)

RECORD = "4666446666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666446664"


def test_every_known_main_path_of_5905_is_the_middle_with_two_ends():
    routes = extend.known_routes(5905)
    assert RM.cycles(RM.MID) == 334 and len(RM.MID) == 64
    lefts, rights, ids = set(), set(), set()
    for r in routes:
        m = RM.read(r)
        if m["whole"]:
            assert RM.cycles(RM.tokens(r)) == 334 + m["left_M"] + m["right_M"]
            lefts.add(m["left_M"])
            rights.add(m["right_M"])
            ids.add(extend.ident(r))
        else:   # the other spellings write a join 132 or 213 the other way round
            assert m["kept"] < 64
    assert lefts == {10, 15, 30, 35, 40} and rights == {6, 11, 26, 31, 36}
    assert ids == {extend.ident(r) for r in routes} and len(ids) == 28


def test_a_main_path_that_changes_the_start_of_the_middle_reads_from_its_end():
    text = "663[231]266[4312]" + RM.MIDDLE[len("6666[4321]66"):] + "46664"
    m = RM.read(text)
    assert not m["whole"] and m["side"] == "end" and m["kept"] == 57 and m["left"] == "663[231]266[4312]"
    m = RM.read(mirror(text))
    assert m["kept"] == 57 and m["left"] == "663[231]266[4312]" and m["right"] == "46664"


def test_cutting_rows_gives_their_value():
    core, val = two_ends.cut(RECORD, 3)
    rows = parse(RECORD)
    assert core == RECORD[:-3] and val == sum(d - 5 for d, j in rows[-3:]) == 1   # rows 6, 6 and 4
    assert lay(core, 7).score == lay(RECORD, 7).score - val


def test_cutting_rows_charges_long_joins():
    text = "4[54321]6[654321]5"
    full = lay(text, 7)
    assert full is not None
    for strip, expected in ((1, -15), (2, -24)):
        core, val = two_ends.cut(text, strip)
        assert val == expected
        assert lay(core, 7).score == full.score - val


def test_both_ends_laid_anew_at_5905_give_the_known_main_paths_only(tmp_path):
    routes = extend.known_routes(5905)
    count = {"extensions": 0}
    texts = list(two_ends.candidates(routes, 3, 0, join_codes("all3"), 3, count))
    assert count["extensions"] == len(texts) == 1225 and len({extend.ident(t) for t in texts}) == 971
    assert all(lay(t, 7).score == 15 for t in texts)
    known = {extend.ident(r) for r in routes}
    res, distinct, new, sec = two_ends.search(texts, 100_000, 1, tmp_path / "t.jsonl", known)
    assert res == {"works": 32, "dead": 1193, "open": 0} and distinct == 28 and new == 0


def test_the_bare_middle_is_one_and_its_short_ends_are_known(tmp_path):
    routes = extend.known_routes(5905)
    used, cores = BM.cores_of(routes)
    assert len(used) == 81 and len(cores) == 1
    core_m, total = cores[0]
    assert core_m == "4" + RM.MIDDLE[:-1] and mirror(core_m) == RM.MIDDLE and total == 1   # a palindrome but one row
    count = {"extensions": 0}
    texts = list(BM.candidates(cores, 3, 0, join_codes("all3"), count))
    # the middle reads the same from its other end but for one row, so 19 main paths are laid from both readings
    assert count["extensions"] == len(texts) == 107 and len({extend.ident(t) for t in texts}) == 88
    known = {extend.ident(r) for r in routes}
    res, distinct, new, sec = two_ends.search(texts, 100_000, 1, tmp_path / "b.jsonl", known)
    assert res == {"works": 4, "dead": 103, "open": 0} and distinct == 3 and new == 0


def test_every_finish_of_a_main_path_of_5906(tmp_path):
    # the record's middle with the left end 23 and the right end 46664: M 365 at 5,906
    text = "23" + RM.MIDDLE + "46664"
    run = tmp_path / "run.jsonl"
    run.write_text(json.dumps(dict(route=text, rows=len(parse(text)), result="open", nodes=0, known=False)) + "\n")
    with open(tmp_path / "run_decide.out", "w") as fh:
        sys.stdout, old = fh, sys.stdout
        try:
            decide_open.main(str(run), 10 ** 6)
        finally:
            sys.stdout = old
    d = json.loads((tmp_path / "run_decide.out").read_text())
    assert d["result"] == "works" and RM.cycles(RM.tokens(text)) == 365
    (tmp_path / "data").mkdir()
    out = tmp_path / "strings.jsonl"
    finish_all.main(str(out), [str(run)], root=tmp_path)   # nothing is stored under tmp_path/data
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert len(rows) == rows[0]["finishes"] == 4 and all(r["every"] == "complete" for r in rows)
    assert {r["L"] for r in rows} == {5906} and all(r["new"] and r["M"] == 365 for r in rows)
    assert len({r["string"] for r in rows}) == 4


def test_finish_all_keeps_same_cycle_order_at_two_lengths(tmp_path):
    # Two working paths from data/menu/main_paths.jsonl.xz have the same
    # ordered 1-cycles, but their different row splits change the length.
    tail = ("6666[4321]6666466636666[4321]666646646666[4321]"
            "666646646666[4321]6666366646666[4321]66664[231]1")
    a = "65[213]4" + tail
    b = "1[132]56[132]3" + tail
    assert extend.ident(a) == extend.ident(b)
    assert (lay(a, 7).score, lay(b, 7).score) == (10, 5)
    first = tmp_path / "first.jsonl"
    second = tmp_path / "second.jsonl"
    first.write_text("".join(json.dumps(dict(route=r, result="works")) + "\n"
                             for r in (a, mirror(a))))
    second.write_text(json.dumps(dict(route=b, result="open")) + "\n")
    (tmp_path / "second_decide.out").write_text(
        json.dumps(dict(route=b, result="works")) + "\n")
    for runs in ([str(first), str(second)], [str(second), str(first)]):
        paths = finish_all.working(runs)
        assert set(paths) == {(5906, extend.ident(a)), (5907, extend.ident(b))}
    (tmp_path / "data").mkdir()
    out = tmp_path / "strings.jsonl"
    finish_all.main(str(out), [str(first), str(second)], root=tmp_path)
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert len(rows) == 8 and all(r["every"] == "complete" for r in rows)
    assert {L: sum(r["L"] == L for r in rows) for L in (5906, 5907)} == {5906: 4, 5907: 4}
    assert len({r["string"] for r in rows}) == 8
