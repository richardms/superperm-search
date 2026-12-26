"""Closed chains with their mirror image, other chains in the pairs tool, and the strings of the one-change run
(issue 112, docs/chain_parts.md 3.11 and 3.12)."""
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("ortools")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "chain_parts"))

import chain_verdicts as cv  # noqa: E402
import parts  # noqa: E402
from superperm.corpus import canonical  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402

DATA = ROOT / "data" / "chain_parts"
FREE_22, FREE_24, COST2_10 = "6646644664666466446646", "664666346646664666346646", "6663666636"


def test_mirrored_adds_placements_only_when_the_mirror_image_is_another_chain():
    for text, plain, both, value in ((FREE_22, 2520, 2520, 6), (FREE_24, 2520, 5040, 6), ("66666", 1008, 1008, 5),
                                     ("4666466646664666", 1260, 1260, 8), (COST2_10, 2520, 2520, 4)):
        a, b = parts.Chains(text), parts.Chains(text, mirrored=True)
        assert (len(a.items), len(b.items), a.value, b.value) == (plain, both, value, value)
        assert all(int(x[2].start) == int(y[2].start) for x, y in zip(a.items, b.items))   # the same ones first


def test_pairs_with_other_chains(tmp_path):
    """a free chain that is not its own mirror image, and the 10-row chain that costs 2, on one palindrome each"""
    cases = (("666646664466646666", 18, 10, FREE_24, {"palindromes": 1, "T 10 fit": 1, "T 10 fail the first test": 1}),
             ("66664664666466466646646666", 26, 14, COST2_10,
              {"palindromes": 1, "T 10 fit": 34, "T 10 dead": 20, "T 10 fail the first test": 14}))
    for i, (route, rows, value, chain, want) in enumerate(cases):
        src = tmp_path / f"p{i}.jsonl"
        src.write_text(json.dumps(dict(route=route, rows=rows, value=value)) + "\n")
        out = tmp_path / f"o{i}.jsonl"
        assert cv.pairs(str(out), 2e5, 1, [10, 15, 20], 1, 0, [str(src)], chain_texts=(chain,)) == want
        lines = [json.loads(x) for x in open(out)] if out.exists() else []
        assert len(lines) == want.get("T 10 dead", 0)
        assert all(r["chains"][0][0] == chain and r["result"] == "dead" for r in lines)


def test_strings_of_the_one_change_run():
    rows = [json.loads(x) for x in open(DATA / "strings_one_change_5906.jsonl")]
    assert len(rows) == 14 and len({canonical(r["string"]) for r in rows}) == 14
    for r in rows:
        assert len(r["string"]) == r["length"] == 5906 and is_superpermutation(r["string"], 7)
        assert r["value"] == 10 and r["T"] == 10 and r["change"] == "join"


def test_mirrored_pair_replay():
    ch = parts.Chains(FREE_24, mirrored=True)
    for i in range(len(ch.items)):
        assert ch.resolve(json.loads(json.dumps(ch.reference(i)))) == i

    route = "666646664466646666"
    data, _ = cv.setup(route)
    ((_, chosen, _),) = cv.pair_cases(data, 10, [10], 1, (ch,))
    ((_, a, b, _),) = chosen
    ((_, left, right, _),) = json.loads(json.dumps(cv.describe(chosen)))
    assert left == [896, 0]
    assert (ch.resolve(left), ch.resolve(right)) == (a, b)
    assert ch.resolve([896, 1]) != a
    try:
        ch.resolve(896)
    except ValueError as exc:
        assert "ambiguous" in str(exc)
    else:
        raise AssertionError("legacy start silently picked one of two walks")
