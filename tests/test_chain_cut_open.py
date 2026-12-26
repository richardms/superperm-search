"""Chains cut open as main paths, and the scale model at n = 6 (issue 112, sections 3.13 and 3.14 of the note)."""
import collections
import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
for sub in ("experiments/chain_parts", "experiments/sat_finish", "experiments/crossed_loops"):
    if str(ROOT / sub) not in sys.path:
        sys.path.insert(0, str(ROOT / sub))

import cut_open  # noqa: E402
import small_chains  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

DATA = ROOT / "data" / "chain_parts"
COUNTS = json.loads((DATA / "counts.json").read_text())
SMALL = json.loads((DATA / "small_n.json").read_text())


def test_the_catalogue_and_its_cuts():
    chains = cut_open.catalogue()
    assert len(chains) == 290 and all(d["chain_value"] % 5 == 0 for d in chains)
    paths = list(cut_open.main_paths(chains))
    by_value = collections.Counter(d["value"] for d in paths)
    assert by_value == {10: 2009, 15: 460, 20: 267, 25: 2}
    assert len({min(d["route"], mirror(d["route"])) for d in paths}) == len(paths) == 2738
    # a cut is a main path of the stated value with the rows of the chain
    for d in paths[::97]:
        kM = lay(d["route"], 7, 0)
        assert kM is not None and int(kM.score) == d["value"] and len(kM.rows) == d["rows"]
    # the 38-row main path of value 15 that needed the long SAT run comes from a chain cut at a four-letter join
    special = [d for d in paths if d["route"] == "6666466646664636666[4321]6666466646664636666"]
    assert len(special) == 1 and special[0]["value"] == 15 and special[0]["chain_value"] == 10


def test_the_stored_verdicts_of_the_cuts():
    want = {run: COUNTS[run] for run in ("cut_open_value20_25", "cut_open_value15", "cut_open_value10")}
    assert [(c["cases"], c["fail_the_first_test"]) for c in want.values()] == [(28, 241), (69, 391), (940, 1069)]
    assert all("works" not in k and "open" not in k for c in want.values() for k in c["results"])
    stored = collections.defaultdict(dict)
    with gzip.open(DATA / "verdicts.jsonl.gz", "rt") as fh:
        for x in fh:
            d = json.loads(x)
            if d["run"] in want:
                stored[d["run"]][d["route"]] = d
    paths = {d["route"]: d for d in cut_open.main_paths(cut_open.catalogue())}
    for run, c in want.items():
        assert len(stored[run]) == c["cases"] and set(stored[run]) <= set(paths)
    # every main path of the lists has a line or fails the first test
    assert sum(c["cases"] + c["fail_the_first_test"] for c in want.values()) == len(paths)
    # two verdicts again: one that fails the first test, one that the search refutes
    first = next(d for d in paths.values() if d["value"] == 20 and d["route"] not in stored["cut_open_value20_25"])
    assert cut_open.one(first, 2e5, 0)["result"] == "first test"
    dead = next(d for d in stored["cut_open_value20_25"].values() if d["tool"] == "search")
    again = cut_open.one(paths[dead["route"]], 2e5, 0)
    assert (again["result"], again["steps"]) == ("dead", dead["steps"])


def test_a_3cycle_in_place_of_a_loop_at_n6():
    res = small_chains.run(6, 1, 4, 1)
    assert res["main_paths"] == 24 and res["counts"] == {"dead": 4, "first test": 20, "works": 1912}
    assert res["main_paths_with_a_string"] == 24
    for w in res["works"][:3]:
        assert w["length"] == 873 and is_superpermutation(w["string"], 6)
    # the level of the shortest strings: one 3-cycle on a main path of value 5 (here to 12 rows)
    res = small_chains.run(6, 5, 12, 1)
    assert res["main_paths"] == 21 and res["counts"] == {"dead": 30, "first test": 212} and not res["works"]
    # the stored counts of the full runs
    assert SMALL["n6_value1_one_3cycle"]["main_paths_with_a_string"] == 257
    assert SMALL["n6_value1_one_3cycle"]["lengths"] == SMALL["n6_value2_two_3cycles"]["lengths"] == [873]
    assert SMALL["n6_value5_one_3cycle"]["results"] == {"dead": 30, "first test": 1468}
    assert SMALL["n6_value6_two_3cycles"]["results"] == {"first test": 72}
    assert SMALL["n6_value5_one_3cycle"]["main_paths"] == 1441 and SMALL["n6_value6_two_3cycles"]["main_paths"] == 206
