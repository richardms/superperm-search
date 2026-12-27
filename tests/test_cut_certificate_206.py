import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "verify_cut_certificate", ROOT / "experiments/region_control/verify_cut_certificate.py"
)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
CERT = json.loads((ROOT / "data/region_bounds/egan_33_78_dual.json").read_text())
FAMILY = (ROOT / "data/known/egan_7_5906_all83.txt").read_text().split()


def test_all_weights():
    assert checker.verify(CERT, FAMILY) == (417, 836, 2, 123552)


@pytest.mark.parametrize("fault", ["inequality", "negative", "empty", "budget", "cap"])
def test_bad_certificate(fault):
    bad = copy.deepcopy(CERT)
    if fault == "inequality":
        bad["row"][0] += 1000
        bad["numerator"] += 1000
    elif fault == "negative":
        bad["cuts"][0]["multiplier"] = -1
    elif fault == "empty":
        bad["cuts"][0]["nodes"] = []
    elif fault == "budget":
        bad["budget"] += 1
    else:
        bad["cap"] = 4
    with pytest.raises(ValueError):
        checker.verify(bad, FAMILY)
