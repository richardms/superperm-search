"""Laying ends anew with a ceiling on M, and the best-first walk down the band (issue 308):
experiments/between_ends/lay_down.py and walk_down.py."""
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
import lay_down as LD  # noqa: E402
import lay_up as LU  # noqa: E402
from chains import join_codes  # noqa: E402
from superperm.routes import lay  # noqa: E402

# Put between_ends last again: it has a walk.py of its own, and tests/test_symbol_reinsert.py imports
# experiments/symbol_reinsert/walk.py by name.
BETWEEN = str(ROOT / "experiments" / "between_ends")
while BETWEEN in sys.path:
    sys.path.remove(BETWEEN)
sys.path.append(BETWEEN)

KNOWN = extend.known_routes(5905)


def test_the_ceiling_counts_and_decides():
    """Each main path laid once, those above the ceiling only counted; together with `lay_up.py`'s floor one above
    the ceiling every main path laid is decided once."""
    route = KNOWN[0]
    codes = join_codes("all3")
    count = {"extensions": 0}
    laid = list(LU.candidates([route], 3, -5, codes, 2, count))
    ms = sorted(len(lay(e, 7).cycles) for e in laid)
    ceiling = ms[len(ms) // 2]
    rows, summ = LD.lay_start(route, 3, -5, codes, 2, 10_000, 3.0, ceiling)
    assert summ["extensions"] == len(laid) and summ["above"] == sum(m > ceiling for m in ms)
    assert sum(summ["decided_by_M"].values()) == sum(summ["summary"].values()) == len(laid) - summ["above"]
    assert all(int(m) <= ceiling for m in summ["decided_by_M"]) and all(r["M"] <= ceiling for r in rows)
    for r in rows:
        assert lay(r["route"], 7).score == 10 and r["settle"] in ("works", "open")
    up_rows, up = LU.lay_start(route, 3, -5, codes, 2, 10_000, 3.0, ceiling + 1)
    assert up["below"] == sum(summ["summary"].values()) and summ["above"] == sum(up["summary"].values())
    assert {r["route"] for r in rows}.isdisjoint(r["route"] for r in up_rows)


def test_the_walk_down_tries_each_start_once_and_goes_on(tmp_path):
    src = tmp_path / "src.jsonl"
    src.write_text("".join(json.dumps(dict(route=r, settle="works", M=len(lay(r, 7).cycles))) + "\n"
                           for r in KNOWN[:2]))
    out = tmp_path / "walk.jsonl"
    cmd = [sys.executable, str(ROOT / "experiments" / "between_ends" / "walk_down.py"), "5906", "0", "2", "1", "5",
           str(out), f"{src}@5905"]
    subprocess.run(cmd, check=True, capture_output=True, timeout=600)
    summ = [json.loads(x) for x in open(out) if '"summary"' in x]
    bottom = min(len(lay(r, 7).cycles) for r in KNOWN[:2])
    # the first try lays a start of 5,905 one letter longer; main paths that work join the pool at 5,906
    assert summ and summ[0]["length"] == 5905 and summ[0]["hi"] == bottom - 5
    assert all(s["delta"] == -5 * (5906 - s["length"]) and s["hi"] <= bottom - 5 for s in summ)
    assert all(s["lo"] <= int(m) <= s["hi"] for s in summ for m in s["decided_by_M"])
    assert len({(extend.ident(s["route"]), s["length"]) for s in summ}) == len(summ)
    before = out.read_text()
    subprocess.run(cmd, check=True, capture_output=True, timeout=600)
    assert out.read_text() == before      # every try was made
