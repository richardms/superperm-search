"""Issue 75: carrying a finish to a main path with one end changed."""
import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("ortools")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "carry_finish"))
sys.path.insert(0, str(ROOT / "experiments" / "cross_finish"))

from carry import backwards, carry, end_changes  # noqa: E402
from every import every  # noqa: E402
from pool import known_finishes  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import build_string, lay  # noqa: E402

EGAN18 = "666466646646664666"


def test_end_changes_keep_the_value_and_meet_no_1_cycle_twice():
    assert len(end_changes(EGAN18, 2, 3)) == 8
    changed = end_changes(EGAN18, 3, 4)
    assert len(changed) == 17 and EGAN18 + "5" in changed
    sets = set()
    for v in changed:
        L = lay(v, 7, 0)
        assert L is not None and L.score == 10 and v.startswith(EGAN18[:15])
        sets.add(frozenset(L.cycles))
    assert len(sets) == 17 and frozenset(lay(EGAN18, 7, 0).cycles) not in sets
    up = end_changes(EGAN18, 2, 12, 5)
    assert len(up) == 4 and all(lay(v, 7, 0).score == 15 for v in up)


def test_reading_backwards_twice_gives_the_finish_back():
    f = sorted(min(known_finishes()[EGAN18], key=sorted))
    m, g = backwards(EGAN18, f)
    assert m == EGAN18 and build_string(m, g) is not None
    assert backwards(m, g) == (EGAN18, f)


def test_carry_between_known_main_paths_of_5905():
    rows = [json.loads(x) for x in open(ROOT / "data" / "cross_finish" / "every_finish_5905.jsonl")]
    by = {}
    for r in rows:
        by.setdefault(frozenset(lay(r["route"], 7, 0).cycles), r)
    a = rows[0]
    known = [v for v in end_changes(a["route"], 6, 7) if frozenset(lay(v, 7, 0).cycles) in by]
    assert len(known) == 5
    for v in known:
        want = {tuple(f) for f in by[frozenset(lay(v, 7, 0).cycles)]["finishes"]}
        got = set()
        for f in a["finishes"]:
            c = carry(a["route"], f, v)
            assert c["result"] == "complete"
            got |= {tuple(g) for g in c["finishes"]}
        assert got == want and len(got) == 4


def test_a_loop_read_as_an_end_row():
    """Egan's 18 rows with a row of 5 added: the finishes found are known finishes less one loop."""
    found = set()
    for f in sorted(map(sorted, known_finishes()[EGAN18])):
        for g in carry(EGAN18, f, EGAN18 + "5")["finishes"]:
            assert set(g) < set(f) and len(g) == len(f) - 1
            found.add(tuple(g))
    assert found
    for g in found:
        w = build_string(EGAN18 + "5", g)
        assert w and len(w) == 5906 and is_superpermutation(w, 7)


def test_nothing_left_to_bring_in():
    f = sorted(min(known_finishes()[EGAN18], key=sorted))
    r = every(EGAN18, keep=f)
    assert r["result"] == "complete" and r["finishes"] == [f]


def test_stored_strings():
    rows = [json.loads(x) for x in gzip.open(ROOT / "data" / "carry_finish" / "strings_carry.jsonl.gz", "rt")]
    assert len(rows) == 28 and sorted({r["length"] for r in rows}) == [5906, 5907]
    assert sum(r["length"] == 5906 for r in rows) == 4
    for r in rows:
        w = build_string(r["route"], r["loops"])
        assert w == r["string"] and len(w) == r["length"] and is_superpermutation(w, 7)
        assert 1 <= r["loops_added"] + r["loops_dropped"] <= 3
    up = [json.loads(x) for x in open(ROOT / "data" / "carry_finish" / "step_up_5906.jsonl")]
    assert up and all(r["plain_search"] in ("dead", "open") and r["carried_finishes"] == 0 for r in up)


def test_re_reading_controls():
    """Check the proposed issue 77 sets in the source orientation, including reversed finishes."""
    from superperm.kernel import tables
    from superperm.routes import mirror

    t = tables(7)

    def signature(text, loops, minimum):
        path = lay(text)
        return set(loops) | {int(t.tc[t.w1_inv[e]]) for e, row in zip(path.entries, path.rows)
                             if len(row) >= minimum}

    with gzip.open(ROOT / "data/carry_finish/strings_carry.jsonl.gz", "rt") as f:
        records = [json.loads(line) for line in f]
    sources = {r["source"] for r in records}
    pool = known_finishes()
    for text, finishes in list(pool.items()):
        if mirror(text) in sources:
            for finish in list(finishes):
                back, loops = backwards(text, finish)
                pool.setdefault(back, set()).add(frozenset(loops))

    differences = []
    for r in records:
        source, target, loops = r["source"], r["route"], set(r["loops"])
        matches = [f for f in pool[source] if len(f - loops) == r["loops_dropped"]
                   and len(loops - f) == r["loops_added"]
                   and signature(source, f, 3) == signature(target, loops, 3)]
        assert matches
        proposed = signature(target, loops, 5)
        if all(proposed != signature(source, f, 5) for f in matches):
            assert all(len(proposed) == len(signature(source, f, 5)) + 1 for f in matches)
            differences.append(len(proposed))
    assert sorted(differences) == [139] * 4 + [140]


def test_step_up_counts_by_visited_set():
    with open(ROOT / "data/carry_finish/step_up_5906.jsonl") as f:
        rows = [json.loads(line) for line in f]
    assert len(rows) == len({r["route"] for r in rows}) == 193
    assert sum(r["plain_search"] == "open" for r in rows) == 118
    groups = {}
    for r in rows:
        key = frozenset(lay(r["route"]).cycles)
        assert groups.setdefault(key, r["plain_search"]) == r["plain_search"]
    assert len(groups) == 179
    assert list(groups.values()).count("open") == 111
