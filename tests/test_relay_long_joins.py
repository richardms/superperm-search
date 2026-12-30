"""Regression for #300: cut/re-lay uses the full cost of every removed join."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "between_ends"))
import extend as E
import lay_other as O
from chains import join_codes
from superperm.routes import lay, mirror, parse, unparse

# A standard score-5 main path read from a checked length-5907 source.
FIVE = ("65[213]46666[4321]6666466636666[4321]666646646666[4321]"
        "666646646666[4321]6666366646666[4321]6666446664[32451]6[312]4")
SIX = ("6666466636666[4321]666646646666[4321]666646646666[4321]"
       "6666366646666[4321]66664[132]5[312]46664[645321]4666446666")


def test_cut_value_is_score_difference_in_both_directions():
    for route in (FIVE, SIX, "1[4321]1[312]1"):
        for text in (route, mirror(route)):
            for strip in (0, 1, min(10, len(parse(text)) - 1), len(parse(text)) - 1):
                base, want = E.cut_end(text, strip, 10)
                assert lay(base, 7).score + want == lay(text, 7).score + 10
                if strip:
                    assert not parse(base)[-1][1]
    # Count the long join entering the cut, even if it isn't on a removed row.
    for route, cost in (("1[32451]1", 10), ("1[645321]1", 15)):
        assert E.cut_end(route, 1, 0) == ("1", -4 - cost)


def test_long_join_relay_targets_score_15_in_both_callers():
    codes = join_codes("all3")
    assert lay(FIVE, 7).score == 5
    base, want = E.cut_end(FIVE, 8, 10)
    assert want == 0
    emitted = E.extensions(base, 10, want, codes, True)
    assert len({key for _, key in emitted}) == 322
    assert all(lay(text, 7).score == 15 for text, _ in emitted)
    # Both public entry points must use the corrected budget.
    count = {"extensions": 0}
    normal = list(E.candidates([FIVE], 10, 10, codes, 8, count))
    other = list(O.keyed(FIVE, 10, 10, codes, 8))
    first_by_key = {}
    for text, key in other:
        first_by_key.setdefault(key, text)
        assert lay(text, 7).score == 15
    assert normal == list(first_by_key.values())
    assert count["extensions"] == len(normal) >= 322


def test_explicit_long_joins_use_full_extension_cost():
    for code in ("321", "4321", "32451", "645321"):
        base = "1"
        delta = 1 - 5 - 5 * (len(code) - 3)
        got = E.extensions(base, 1, delta, [code])
        assert got == [unparse([(1, code), (1, "")])]
        assert lay(got[0], 7).score == lay(base, 7).score + delta
