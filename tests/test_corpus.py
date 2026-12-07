from pathlib import Path

import pytest

pytest.importorskip("ortools")

from superperm.corpus import canonical, decode, more_trees, rebuild, relabel_from_start, small_kernels, variants
from superperm.evaluator import evaluate
from superperm.kernel import make_kernel

DATA = Path(__file__).resolve().parent.parent / "data"


def test_canonical_ignores_renaming_and_direction():
    s = "123121321"
    renamed = s.translate(str.maketrans("123", "312"))
    assert canonical(s) == canonical(renamed) == canonical(s[::-1])


def test_decode_and_rebuild_round_trip_on_egans_string():
    s = (DATA / "egan_7_5906.txt").read_text().split()[0]
    text, tree = decode(s)
    assert text == "666646664466646666" and len(tree) == 124
    assert rebuild(text, tree) == relabel_from_start(s)


def test_variants_and_small_kernels_have_wanted_scores():
    for k in variants("666646664466646666") + small_kernels(7, 2):
        assert make_kernel(k).score in (15, 10, 5, 0, -5, -10)


def test_more_trees_gives_new_valid_strings():
    s = (DATA / "known" / "5908-egan.txt").read_text().split()[0]
    text, tree = decode(s)
    records, status, _, _ = more_trees(text, [tree], count=2, seconds=60)
    assert len(records) == 2
    for r in records:
        assert evaluate(r["string"]).valid and r["length"] == 5908 and r["two_cycles"] != tree
    assert canonical(records[0]["string"]) != canonical(records[1]["string"])
