"""Regression for #313: charge every removed join in a middle window."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "experiments" / "between_ends"))
import mid_relay
from extend import ident
from chains import join_codes
from superperm.routes import lay


def test_middle_relay_long_join_budget():
    # The only window in each three-row route is its middle row.
    # The replacement suffix/prefix can be joined using only three-letter joins.
    for route, target, L in (("6[32451]66", "616", 1),
                             ("66[32451]6", "616", 1),
                             ("6[645321]66", "61146", 3)):
        old = lay(route, 7)
        expected = lay(target, 7)
        assert old is not None and expected is not None
        assert expected.score == old.score + 5
        found = mid_relay.relays(route, 1, L, 5, join_codes("all3"))
        assert ident(target) in found
        assert all(lay(r, 7).score == expected.score for r in found.values())
