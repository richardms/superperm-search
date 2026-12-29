"""Tools of issue 50: the step profile census and the extension of known main paths."""
import json
import lzma
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "between_ends"))
sys.path.insert(0, str(ROOT / "experiments" / "sym_chains"))

import census6  # noqa: E402
import extend  # noqa: E402
import usable  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import build_string, lay, mirror, parse, unparse  # noqa: E402
from chains import join_codes  # noqa: E402


def test_profile_of_a_six_symbol_optimum():
    # the main path 5555 with 25 whole 2-cycles: 3 heavier steps, 141 steps of two, 575 of one
    res, loops, nodes = settle("5555", 6, 0, 1_000_000)
    assert res == "works"
    s = build_string("5555", loops, 6, 0)
    shifts, rep, distinct = census6.profile(s)
    assert len(s) == 872 and distinct == 720 and rep == 0
    assert shifts == [575, 141, 3, 0, 0]
    assert census6.as_main_path(*shifts, rep) == (4, 0, 20, 25, True)


def test_profile_counts_a_repeat_as_a_join():
    # a main path with a join 132 repeats one permutation and still fits the counts
    text = "5553[132]4[312]3555"
    res, loops, nodes = settle(text, 6, 0, 1_000_000)
    assert res == "works"
    s = build_string(text, loops, 6, 0)
    shifts, rep, distinct = census6.profile(s)
    assert len(s) == 872 and distinct == 720 and rep == 1
    R, X, M, B, fits = census6.as_main_path(*shifts, rep)
    assert (R, X, M, fits) == (len(parse(text)), 0, len(lay(text, 6).cycles), True)


def test_extensions_keep_the_value_and_find_a_known_end_again():
    routes = extend.known_routes(5905)
    assert len(routes) == 91
    record = "4666446666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666446664"
    assert record in routes
    codes = join_codes("all3")
    # value-neutral extensions lay without a collision and keep the score
    ext = extend.extensions(record, 3, 0, codes)
    assert ext and all(lay(e, 7).score == 15 and e.startswith(record[:-1]) for e in ext)
    # control: cut the last three rows and ask for their value back; the record's own end is among the answers
    rows = parse(record)
    stem = unparse(rows[:-3])
    back = extend.extensions(stem, 3, sum(d - 5 for d, j in rows[-3:]), codes)
    assert extend.ident(record) in {extend.ident(e) for e in back}


def test_ident_is_the_same_for_two_spellings_and_for_the_mirror():
    a = "65[213]46666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66664[312]6"
    b = "66[132]36666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66664[312]6"
    assert extend.ident(a) == extend.ident(b) == extend.ident(mirror(a))


def test_usable_counts_for_the_record():
    on, ok, off = usable.usable(
        "4666446666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666446664", 7)
    assert (on, ok, len(off), int(off.min())) == (390, 188, 330, 1)


def test_bare_truncation_is_an_opt_in_zero_row_replacement():
    # A real 5906 route from the #268 archive. The final three rows have value -5
    # (6, 3, 1 joined by three letters), so cutting them without replacement
    # raises the main path's score by 5, the value needed at 5905.
    base = ("4666446666[4321]6666466636666[4321]666646646666[4321]"
            "666646646666[4321]6666366646666[4321]66664[312]5[213]466")
    source = base + "63[213]1"
    assert lay(source, 7).score == 10 and lay(base, 7).score == 15
    codes = join_codes("all3")
    # Preserve the old counts by default; including the empty replacement
    # adds the actual bare prefix, once in the directed-candidate inventory.
    old = list(extend.candidates([source], 3, 5, codes, 3, {"extensions": 0}))
    assert len(old) == 8 and extend.ident(base) not in {extend.ident(e) for e in old}
    count = {"extensions": 0}
    new = list(extend.candidates([source], 3, 5, codes, 3, count, include_empty=True))
    assert set(old) <= set(new) and new.count(base) == 1 and count["extensions"] == len(new)
    only = list(extend.candidates([source], 0, 5, codes, 3, {"extensions": 0}, include_empty=True))
    assert base in only and all(lay(e, 7).score == 15 for e in only)
    assert extend.extensions(base, 0, 0, codes) == []
    assert extend.extensions(base, 0, 0, codes, include_empty=True) == [base]
    assert extend.extensions(base, 0, 5, codes, include_empty=True) == []
    assert settle(base, 7, 0, 1_000_000)[0] == "dead"


def test_record_range_bare_truncations_complete():
    """The missing zero-row slice of #268, checked by both direct truncation and the opt-in enumerator."""
    record = extend.known_routes(5905)
    archive = ROOT / "data/record_range/stored_5906_main_paths.jsonl.xz"
    with lzma.open(archive, "rt") as f:
        stored = [json.loads(line)["route"] for line in f if line.strip()]
    assert len(record) == 91 and len(stored) == 772
    known = {extend.ident(r) for r in record}
    codes = join_codes("all3")
    for sources, delta, expected in (
        (record, 0, [(7, 0), (13, 13), (14, 0), (0, 0), (7, 0)]),
        (stored, 5, [(32, 0), (2, 0), (15, 0), (9, 0), (5, 0)]),
    ):
        for strip, (total, working) in zip((3, 5, 8, 10, 12), expected):
            # Independently lay each bare truncation and keep exactly the 5905 score.
            direct = set()
            for r in sources:
                for text in (r, mirror(r)):
                    rows = parse(text)
                    bare = unparse(rows[:-strip - 1] + [(rows[-strip - 1][0], "")])
                    k = lay(bare, 7)
                    assert k is not None
                    if k.score == 15:
                        direct.add(extend.ident(bare))
            c = {"extensions": 0}
            routes = extend.candidates(sources, 0, delta, codes, strip, c, include_empty=True)
            canonical = {extend.ident(r): r for r in routes}
            assert set(canonical) == direct and len(canonical) == total
            works = set()
            for key, r in canonical.items():
                status, _, _ = settle(r, 7, 0, 100_000_000)
                assert status in ("works", "dead")
                if status == "works":
                    works.add(key)
            assert len(works) == working and works <= known
            if delta == 5 and strip == 3:
                nonempty = extend.candidates(sources, 3, 5, codes, 3, {"extensions": 0})
                assert len(set(canonical) - {extend.ident(r) for r in nonempty}) == 24
