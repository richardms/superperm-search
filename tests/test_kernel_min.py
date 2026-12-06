import pytest

pytest.importorskip("ortools")

from superperm import evaluate, route_to_string  # noqa: E402
from superperm.complete_tree import complete_tree  # noqa: E402
from superperm.kernel import make_kernel  # noqa: E402

SCORE15 = "4666446666-6666466636666-666646646666-666646646666-6666366646666-6666446664"


def test_kernel_scores():
    assert make_kernel("666646664466646666").score == 10
    k = make_kernel(SCORE15)
    assert k.score == 15 and len(k.cycles) == 390


@pytest.mark.parametrize("n,digits,length,seconds", [(5, "444", 153, 60), (6, "5555", 872, 60), (7, SCORE15, 5905, 120)])
def test_complete_tree_builds_valid_strings(n, digits, length, seconds):
    status, route, chosen, used = complete_tree(make_kernel(digits, n=n), seconds=seconds)
    assert status == "solved" and used <= seconds
    s = route_to_string(route, n)
    ev = evaluate(s, n)
    assert ev.valid and ev.length == length
