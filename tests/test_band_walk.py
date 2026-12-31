"""Laying ends anew with a floor on M, and the best-first walk up the band (issue 303):
experiments/between_ends/lay_up.py and band_walk.py."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for d in ("sym_chains", "between_ends"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import extend  # noqa: E402
import lay_up as LU  # noqa: E402
from chains import join_codes  # noqa: E402
from superperm.routes import lay, mirror, parse  # noqa: E402

# Put between_ends last again: it has a walk.py of its own, and tests/test_symbol_reinsert.py imports
# experiments/symbol_reinsert/walk.py by name.
BETWEEN = str(ROOT / "experiments" / "between_ends")
while BETWEEN in sys.path:
    sys.path.remove(BETWEEN)
sys.path.append(BETWEEN)

# a stored main path of 5,907 (census M 410) with a join of six letters
SIX = ("666646646666[4321]6666366646666[4321]66664[132]56[132]36664[645321]46664[132]56[132]36666[4321]"
       "6666466636666[4321]666646646666")
KNOWN = extend.known_routes(5905)


def frozen_want(text, strip, delta):
    """The value `extend.candidates` lays back: only joins of four letters charged."""
    rows = parse(text)
    return delta + sum(d - 5 for d, j in rows[-strip:]) - sum(5 for d, j in rows[-strip - 1:-1] if len(j) == 4)


def test_the_cut_budget_charges_every_join():
    assert lay(SIX, 7).score == 5 and len(lay(SIX, 7).cycles) == 410
    differs = 0
    for text in (SIX, mirror(SIX)) + tuple(KNOWN[:5]):
        for strip in range(1, len(parse(text)) - 1):
            cut, want = LU.cut_end(text, strip, -5)       # asserts lay(cut).score + want + 5 == lay(text).score
            assert lay(cut, 7).score + want + 5 == lay(text, 7).score
            if want != frozen_want(text, strip, -5):
                differs += 1
                assert want == frozen_want(text, strip, -5) - 15 and text in (SIX, mirror(SIX))
    assert differs     # the cuts that hold the join of six letters


def test_the_floor_counts_and_decides():
    """Each main path laid once, those below the floor only counted; with no join of five or six letters near the
    ends the main paths laid are those of `extend.candidates`."""
    route = KNOWN[0]
    codes = join_codes("all3")
    count = {"extensions": 0}
    laid = list(LU.candidates([route], 3, -5, codes, 2, count))
    old = set(extend.candidates([route], 3, -5, codes, 2, {"extensions": 0}))
    assert set(laid) == old and len(laid) == count["extensions"] == len(set(laid))
    ms = sorted(len(lay(e, 7).cycles) for e in laid)
    floor = ms[len(ms) // 2]
    rows, summ = LU.lay_start(route, 3, -5, codes, 2, 10_000, 3.0, floor)
    assert summ["extensions"] == len(laid) and summ["below"] == sum(m < floor for m in ms)
    assert sum(summ["decided_by_M"].values()) == sum(summ["summary"].values()) == len(laid) - summ["below"]
    assert all(int(m) >= floor for m in summ["decided_by_M"]) and all(r["M"] >= floor for r in rows)
    for r in rows:
        assert lay(r["route"], 7).score == 10 and r["settle"] in ("works", "open")


def test_the_walk_tries_each_start_once_and_goes_on(tmp_path):
    src = tmp_path / "src.jsonl"
    src.write_text("".join(json.dumps(dict(route=r, settle="works", M=len(lay(r, 7).cycles))) + "\n"
                           for r in KNOWN[:2]))
    out = tmp_path / "walk.jsonl"
    cmd = [sys.executable, str(ROOT / "experiments" / "between_ends" / "band_walk.py"), "5906", "0", "2", "1", "5",
           str(out), f"{src}@5905"]
    subprocess.run(cmd, check=True, capture_output=True, timeout=600)
    summ = [json.loads(x) for x in open(out) if '"summary"' in x]
    top = max(len(lay(r, 7).cycles) for r in KNOWN[:2])
    assert summ and all(s["delta"] == -5 and s["length"] == 5905 and s["lo"] >= top + 5 for s in summ)
    assert len({extend.ident(s["route"]) for s in summ}) == len(summ)
    before = out.read_text()
    subprocess.run(cmd, check=True, capture_output=True, timeout=600)
    assert out.read_text() == before      # every try was made
