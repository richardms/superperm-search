"""Issue 83: the block picture of a main path."""
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("ortools")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "lift_from_six"))

import blocks as bl  # noqa: E402

CORPUS = "66666[4321]66666[4321]66666[4321]66666"


def test_rows_of_a_main_path_hop_one_symbol():
    assert set(bl.rows_hop(CORPUS)) == {6} and set(bl.rows_hop("666466646646664666")) == {6}


def test_loops_of_another_symbol_take_two_of_one_block_and_one_of_four():
    assert bl.loop_shapes() == {"1 1 1 1 2": 720}
    b = bl.blocks()
    assert len(set(b.tolist())) == 120 and (b >= 0).all()


def test_counting_on_the_corpus():
    n = 0
    for line in open(ROOT / "data" / "corpus" / "first_corpus" / "corpus.jsonl"):
        r = json.loads(line)
        if r.get("length") == 5907 and r.get("kernel") == "66666-66666-66666-66666":
            c = bl.counts(CORPUS, r["two_cycles"])
            assert c["blocks_on_path"] == 20 and c["whole_block_loops"] % 4 == 1
            assert c["other_loops"] == 20 + c["blocks_without_one"]            # L = B/5 + (B - T)
            n += 1
            if n == 200:
                break
    assert n == 200


def test_stored_summary():
    s = json.load(open(ROOT / "data" / "lift_from_six" / "summary.json"))
    assert s["six_symbols"] == {"strings": 42288, "largest": 3, "by_largest": [[2, 33840], [3, 8448]]}
    assert s["corpus_5907_whole_block_loops"][0][0] == 17 and s["corpus_5907_whole_block_loops"][-1][0] == 49


def test_a_whole_3_cycle_can_be_walked_the_other_way():
    from superperm.evaluator import is_superpermutation
    from superperm.routes import build_string
    others = bl.rewalks(CORPUS)
    assert len(others) == 7 and "66666[4312]66666[4312]66666[4312]66666" in others
    assert set(bl.rows_hop("66666[4312]66666")) == {5, 6}
    for line in open(ROOT / "data" / "corpus" / "first_corpus" / "corpus.jsonl"):
        r = json.loads(line)
        if r.get("length") == 5907 and r.get("kernel") == "66666-66666-66666-66666":
            strings = {build_string(text, r["two_cycles"], 7, 0) for text in [CORPUS] + others}
            assert len(strings) == 8 and all(len(w) == 5907 and is_superpermutation(w, 7) for w in strings)
            break
    # a record main path has no whole 3-cycle after a four-letter join: no other spelling
    record = ("46663[213]65[213]46666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666"
              "[4321]66663[213]65[213]46664")
    assert bl.rewalks(record) == []
