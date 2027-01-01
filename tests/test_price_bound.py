"""The price bound of the long main paths (experiments/long_paths/weights.py, docs/price_bound.md)."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "long_paths"))

pytest.importorskip("numba")
pytest.importorskip("highspy")
pytest.importorskip("scipy")
if shutil.which("g++") is None:
    pytest.skip("needs g++", allow_module_level=True)

import tables  # noqa: E402
import weights  # noqa: E402

# the main path of the known string of 5,905 letters on rows 6, 4, 3: cost 141
KNOWN = "4666446666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]6666446664"


def first(text, k):
    return weights.re.match(r"(?:(?:\[\d+\])?\d){%d}" % k, text).group(0)


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    from powers import join_codes
    d = tmp_path_factory.mktemp("price")
    exe, table = d / "longpaths", d / "t"
    subprocess.run(["g++", "-O2", "-std=c++17", "-o", str(exe), str(ROOT / "experiments/long_paths/longpaths.cpp")], check=True)
    tables.write(join_codes("321,4321"), [6, 4, 3], 70, str(table))

    def run(mmax, vmin, out="-", **env):
        r = subprocess.run([str(exe), str(table), str(table) + ".inv", str(mmax), str(vmin), str(out)], check=True,
                           capture_output=True, text=True, env={**os.environ, "TESTS": "0", **{k: str(v) for k, v in env.items()}})
        return r.stdout
    return d, weights.load(str(table)), run


@pytest.mark.parametrize("k", [20, 40])
def test_known_path_is_never_cut_at_its_own_cost(made, k):
    d, T, run = made
    texts = [first(KNOWN, i) for i in range(k, 71, 2)]
    w, zs = weights.make(T, first(KNOWN, k), texts, d / "w", mmax=70, cap=150.0)
    assert weights.State(T, KNOWN).rows == 70
    assert max(zs) == pytest.approx(141, abs=1e-6)         # as strong as it can be, and not stronger
    # the lister carries the same number from row to row: kept at 141, cut just below the largest bound on the way
    env = dict(PRE=KNOWN, PRICE=d / "w")
    run(70, 15, d / "kept", PLIM=141.00001, **env)
    assert KNOWN + " " in (d / "kept").read_text()
    assert "cut by the price bound 0" in run(70, 15, d / "kept", PLIM=141.00001, **env)
    run(70, 15, d / "gone", PLIM=max(zs) - 0.001, **env)
    assert KNOWN + " " not in (d / "gone").read_text()    # only shorter main paths, met before the cut


def test_lister_agrees_with_python_row_by_row(made):
    d, T, run = made
    pre = first(KNOWN, 20)
    w, _ = weights.make(T, pre, [first(KNOWN, i) for i in (30, 40)], d / "w2", mmax=70)
    for k in range(21, 71, 7):
        most = max(weights.bound(w, weights.State(T, first(KNOWN, i)), 70) for i in range(21, k + 1))
        for limit, cut in ((most + 1e-6, False), (most - 1e-6, True)):
            run(70, 15, PRE=KNOWN, PRICE=d / "w2", PLIM=limit, DUMP=d / "seen", DUMPD=k)
            assert ((d / "seen").read_text() == "") == cut


def test_bad_weights_are_noticed(made):
    d, T, _ = made
    top = weights.State(T, first(KNOWN, 20))
    w = weights.solve(T, top, [weights.State(T, first(KNOWN, 30))], 70, 140.6)
    assert weights.check(T, top, w) < weights.TOL
    w["lam"][top.free] += 0.01
    assert weights.check(T, top, w) > 0.005
