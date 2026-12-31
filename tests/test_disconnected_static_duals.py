"""Static proofs of #224; these tests do not require PySAT or Numba."""
import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/region_walk"))
import verify_disconnected_duals as proof  # noqa: E402


def test_all_stored_duals():
    w, rows, certs = proof.load()
    margins = [proof.verify(w, r, c)["margin"] for r, c in zip(rows, certs)]
    assert margins == [22395, 38300, 1116, 19902]


@pytest.mark.parametrize("fault", ["parent", "region", "dual", "cut", "status"])
def test_corruption_refused(fault):
    w, rows, certs = proof.load()
    r, c = copy.deepcopy(rows[0]), copy.deepcopy(certs[0])
    if fault == "parent":
        w = "7" + w[1:]
    elif fault == "region":
        c["region_sha"] = "0" * 64
    elif fault == "dual":
        c["row"][0] += 100 * proof.SCALE
        c["row"][1] -= 100 * proof.SCALE
    elif fault == "cut":
        c["cuts"][0]["multiplier"] = -1
    else:
        r["status"] = "time"
    with pytest.raises(ValueError):
        proof.verify(w, r, c)
