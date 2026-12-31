import copy
import gzip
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


def test_new_timeout_all_weights():
    cert = json.loads((ROOT / "data/region_bounds/egan_4_78_dual.json").read_text())
    assert checker.verify(cert, FAMILY) == (595, 596, 1, 237656)
    # Match the exact directed region from the already published #202 pair data.
    # The #215 ledger is still in review, so the test must not require it.
    with gzip.open(ROOT / "data/region_walk/egan_pairs.jsonl.gz", "rt") as fh:
        rows = {r["a"]: r for r in map(json.loads, fh)}
    src = rows[4]
    pair = next(p for p in src["family"] if p["b"] == 78)
    assert (cert["a"], cert["b"], cert["a_sha"], cert["b_sha"]) == (
        4, 78, src["a_sha"], rows[78]["a_sha"])
    assert cert["region"] == sorted(pair["cover"]) and len(cert["region"]) == 64
    assert cert["target"] == 5905 and cert["m"] == 487


def test_new_timeout_rejects_corruption():
    cert = json.loads((ROOT / "data/region_bounds/egan_4_78_dual.json").read_text())
    cert["col"][0] += 100
    cert["numerator"] += 100
    with pytest.raises(ValueError, match="dual inequality"):
        checker.verify(cert, FAMILY)
