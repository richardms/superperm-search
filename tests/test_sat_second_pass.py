"""Issues 48, 70, 75, 82: the clause-learning finisher with minutes of time.  Skipped when PySAT is not installed."""
import collections
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))

import satfin  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

DATA = ROOT / "data" / "sat_finish"
CHAIN_15 = "6666364666466646666[4321]6666364666466646666"
CHAIN_10 = "44466646664466646664446664666446664666"


def test_both_two_fold_chains_are_dead_for_two_solvers():
    rows = [json.loads(x) for x in open(DATA / "two_fold_chains.jsonl")]
    assert collections.Counter((r["route"], r["solver"]) for r in rows) == {
        (CHAIN_15, "cadical195"): 1, (CHAIN_15, "glucose4"): 1, (CHAIN_10, "cadical195"): 1, (CHAIN_10, "glucose4"): 1}
    assert all(r["result"] == "dead" and r["mode"] == "full" and r["cuts"] == 0 and r["solves"] == 1 for r in rows)
    for text, value in ((CHAIN_15, 15), (CHAIN_10, 10)):
        L = lay(text, 7, 0)
        assert len(L.rows) == 38 and L.score == value and mirror(text) != text
    # the chain written from its unit boundary and the chain cut at a four-letter join leave the same number
    # of 1-cycles off the path
    assert len(lay("364666466646666[4321]6666364666466646666[4321]6666", 7, 0).cycles) == len(lay(CHAIN_15, 7, 0).cycles) == 210


def test_a_quick_proof_again():
    # a mirror-symmetric main path of value 15 with 31 rows: no finish of any kind, proved in seconds
    text = "5666466646646664666466466646665"
    L = lay(text, 7, 0)
    assert L.score == 15 and len(L.rows) == 31 and mirror(text) == text
    r = satfin.finish(text, "full", 120)
    assert r["result"] == "dead" and r["cuts"] == 0
