import copy
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments/region_walk"))
import replay_record100 as replay  # noqa: E402


def test_exact_cap4_filter_and_complete_replay():
    cert, word, row = replay.load_instance()
    _, _, nodes = replay.instance(cert, word, row)
    weights, bound = replay.verify_dual(cert, nodes)
    assert len(nodes) == 758 and len(weights) == 11703
    assert bound["value"] == 1005583727 and bound["room"] == 657
    assert sum(r <= bound["room"] for r in bound["reduced"].values()) == 2240
    result = replay.replay(cert, word, row, seconds=120)
    assert result["status"] == "none" and result["found"] == []
    assert result["joins"] == 2240 and result["by"] == "sat"


@pytest.mark.parametrize("fault", ["cut", "inequality", "region", "parent", "ledger"])
def test_corrupt_certificate_refused(fault):
    cert, word, row = replay.load_instance()
    bad = copy.deepcopy(cert)
    if fault == "cut":
        bad["cuts"][0]["multiplier"] = -1
    elif fault == "inequality":
        # Shift between two rows, preserving the total, to break an arc constraint.
        bad["row"][0] += 100 * bad["scale"]
        bad["row"][1] -= 100 * bad["scale"]
    elif fault == "region":
        bad["region"].pop()
    elif fault == "parent":
        bad["parent_sha256"] = "0" * 64
    else:
        bad["ledger_row_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        _, _, nodes = replay.instance(bad, word, row)
        replay.verify_dual(bad, nodes)


def test_partial_replay_is_not_an_exclusion():
    result = replay.replay(*replay.load_instance(), seconds=1e-9)
    assert result["status"] == "time" and not result["proved"]
