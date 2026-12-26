"""Closed chains of value 4 to 9 (issue 112, section 3.17 of docs/chain_parts.md)."""
import collections
import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
for sub in ("experiments/chain_parts", "experiments/every_path"):
    if str(ROOT / sub) not in sys.path:
        sys.path.insert(0, str(ROOT / sub))

import chain_beside  # noqa: E402
import closed_chains  # noqa: E402
import parts  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

DATA = ROOT / "data" / "chain_parts"
COUNTS = json.loads((DATA / "low_value_counts.json").read_text())


def lines(name):
    with gzip.open(DATA / name, "rt") as fh:
        return [json.loads(x) for x in fh]


def test_the_stored_chains():
    chains = lines("low_value_chains.jsonl.gz")
    assert len({d["chain"] for d in chains}) == len(chains) == COUNTS["stored"]["chains"] == 1048
    for d in chains[::5]:
        k = lay(d["chain"], 7, 0)
        assert k.closes and k.score == d["chain_value"] and len(k.rows) == d["rows"]
    by = collections.Counter((d["chain_value"], d["rows"]) for d in chains)
    told = {(r["chain_value"], r["rows"]): r["chains"] for r in COUNTS["stored"]["by_value_and_rows"]}
    assert by == told
    assert min(m for v, m in by if v == 4) == 10 and min(m for v, m in by if v == 5) == 5


def test_the_list_again_to_22_rows():
    """Every closed chain of value 4 or more with up to 22 rows, listed again and compared with the stored ones."""
    paths, nodes = closed_chains.closing_paths(22, 4)
    assert (len(paths), nodes) == (856, 9412053)
    found = {closed_chains.canonical(text, closing) for text, _, _, closing, _ in paths}
    kept = {d["chain"] for d in lines("low_value_chains.jsonl.gz") if d["rows"] <= 22}
    assert len(found) == 29 and found == kept


def test_the_counts_add_up():
    verdicts = collections.Counter((d["run"], d["result"]) for d in lines("low_value_verdicts.jsonl.gz"))
    for name, whole in (("level15_wide", 1792353), ("level20_wide", 23083)):
        c = COUNTS[name]
        assert c["chains"] == 467 and c["main_paths"] == whole and c["open"] == c["works"] == 0
        assert c["fail_the_first_test"] + c["dead"] == whole and verdicts[name, "dead"] == c["dead"]
        assert sum(r["main_paths"] for r in c["by_value"]) == whole
    p = COUNTS["pairs_values_add_up_to_21"]
    assert (p["pairs_that_fit"], p["structures"], p["dead"], p["open"]) == (917, 2219, 5, 0)
    assert verdicts["pairs_values_add_up_to_21", "dead"] == 5
    assert set(v for _, v in verdicts) == {"dead"}


def test_the_one_case_that_only_the_corrected_test_passes():
    """Main path and chain share a 1-cycle; the old compiled test failed it (Codex, pull request 123)."""
    case, = [d for d in lines("low_value_verdicts.jsonl.gz") if d.get("replay")]
    k = lay(case["chain"], 7, 0)
    path = lay(case["route"], 7, case["start"])
    assert len(set(k.cycles) & set(path.cycles)) == 1 and path.score + k.score == 15 + 6
    item = parts.Chains(case["chain"]).items[0]
    hm, use, on = parts.tree_problem(path, touch=[item])
    assert parts.decide(hm, on, 1000)[0] == "dead"


def test_a_small_chain_again():
    """The 16-row chain with every main path of value 18 beside it, as `chain_beside.py beside` runs it."""
    row, = [r for r in COUNTS["level20_wide"]["by_value"] if r["chain_value"] == 8]
    totals, found = chain_beside.beside_one("4666466646664666", 18, 30, "wide")
    assert row["main_path_value"] == 18 and totals["main paths"] == totals.get("fails the first test", 0) + len(found)
    assert all(d["result"] == "dead" for d in found)


def test_canonical_text_of_a_mirror_image():
    for text in ("346664666466646636666", "3666636666"):
        assert closed_chains.canonical(mirror(text), "321") == closed_chains.canonical(text, "321")
