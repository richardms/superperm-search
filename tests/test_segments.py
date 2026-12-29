"""Tests for the segment tools of issue 281: experiments/glue/stack.py, glue_keys.py and
experiments/between_ends/other_middles.py."""
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
GLUE = ROOT / 'experiments' / 'glue'
BETWEEN = ROOT / 'experiments' / 'between_ends'
for p in (str(ROOT), str(GLUE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import stack  # noqa: E402
import glue_keys  # noqa: E402

if str(BETWEEN) not in sys.path:   # last: experiments/between_ends has its own walk.py (tests/test_symbol_reinsert.py)
    sys.path.append(str(BETWEEN))
import extend  # noqa: E402
import other_middles  # noqa: E402
import record_middle  # noqa: E402

A, B, C = '6666466636666', '666646646666', '6666366646666'


def test_the_record_has_three_middle_pieces():
    routes = extend.known_routes(5905)
    assert len(routes) == 91
    assert stack.pieces(routes) == sorted({A, B, C})
    assert all(r.split('[4321]')[1:-1] in ([A, B, B, C], [C, B, B, A]) for r in routes)
    assert C == A[::-1]


def test_no_five_middle_segments_lay():
    runs = stack.runs([A, B, C], 5)
    name = {A: 'A', B: 'B', C: 'C'}
    four = sorted(''.join(name[p] for p in r) for r in runs[4])
    assert four == ['ABAB', 'ABBC', 'BABA', 'BABB', 'BBCB', 'BCBC', 'CBCB']
    assert runs[5] == []
    # a run lays only if the run without its last piece lays: every run of four starts with a run of three
    assert all(r[:-1] in runs[3] for r in runs[4])


def test_frame_is_the_record_middle():
    assert other_middles.core_of([A, B, B, C]) == record_middle.MIDDLE


def test_keyed_keeps_each_value_of_one_order():
    t = extend.known_routes(5905)[0]
    rows = [dict(route=t, value=15, join='321'), dict(route=t, value=10, join='4321'),
            dict(route=extend.mirror(t), value=15, join='231')]
    first, by = glue_keys.keyed(rows)
    assert [r['value'] for r in first] == [15, 10]       # the mirror image at 15 is the same main path
    assert by == {(3, 15): 2, (4, 10): 1}


def test_keyed_glue_of_two_spellings():
    words = extend.known_routes(5905)[:2]
    import glue
    rows = list(glue.glue(words, words, 'all4', 5, 8))
    first, by = glue_keys.keyed(rows)
    assert sum(by.values()) == len(rows)
    keys = {(r['value'], extend.ident(r['route'])) for r in rows}
    assert len(first) == len(keys)
    assert {(r['value'], extend.ident(r['route'])) for r in first} == keys
