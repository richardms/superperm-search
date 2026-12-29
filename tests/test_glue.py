"""The glue of main paths as words of rows (issue 273): experiments/glue/glue.py and judge.py."""
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for d in ("glue", "between_ends", "sym_chains"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import extend  # noqa: E402
import glue as G  # noqa: E402
import judge as J  # noqa: E402
from superperm.routes import lay, parse  # noqa: E402

RECORD = extend.known_routes(5905)[0]


def test_every_glued_main_path_lays_with_its_value():
    rows = list(G.glue([RECORD], [RECORD], "all3", 5, 8))
    assert rows
    for r in rows[::max(1, len(rows) // 200)]:
        laid = lay(r["route"], 7)
        assert laid is not None and laid.score == r["value"] and r["value"] % 5 == 0 and r["value"] >= 5
        assert r["i"] >= 8 and len(parse(RECORD)) - r["j"] >= 8   # a word and its mirror image: same rows


def test_a_word_glued_with_itself_gives_itself_back():
    want = extend.ident(RECORD)
    rows = list(G.glue([RECORD], [RECORD], "all3", 15))
    assert any(extend.ident(r["route"]) == want for r in rows)
    capped = list(G.glue([RECORD], [RECORD], "all3", 15, 0, 15))
    assert capped and all(r["value"] == 15 for r in capped)
    assert {r["route"] for r in capped} <= {r["route"] for r in rows}


def test_the_judge_takes_each_main_path_once_and_knows_the_record(tmp_path):
    rows = [r for r in G.glue([RECORD], [RECORD], "all3", 15) if r["value"] == 15]
    n, distinct, res = J.judge(rows, 100_000, 1, tmp_path / "out.jsonl")
    assert n == len(rows) and distinct == len({extend.ident(r["route"]) for r in rows})
    assert res.get(("works", 15, True), 0) >= 1
    assert sum(res.values()) == distinct
