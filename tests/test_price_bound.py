"""The price bound of the long main paths (experiments/long_paths/weights.py, docs/price_bound.md)."""
from __future__ import annotations

import os
import shutil
import struct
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

import numpy as np  # noqa: E402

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
    assert 141 - 1e-5 < max(zs) <= 141                      # as strong as it can be, and not stronger
    env = dict(PRE=KNOWN, PRICE=d / "w")
    assert "cut by the price bound 0" in run(70, 15, d / "kept", PLIM=141, **env)
    assert (d / "kept").read_text() == KNOWN + " 70 15\n"
    run(70, 15, d / "gone", PLIM=f"{max(zs) - 1e-6:.9f}", **env)
    assert (d / "gone").read_text() == ""


def by_hand(T, rows=68):
    """Weights that reach the cost of the known path exactly (found by Codex: in floating point they cut it)."""
    top = weights.State(T, first(KNOWN, rows))
    lam = np.where(top.free, weights.D // 5, 0).astype(np.int64)
    zero = np.zeros(T["NP"], np.int64)
    return top, dict(lam=lam, pi=zero, end=zero, mu=np.zeros(T["NQ"], np.int64), kap=weights.D - 6 * weights.D // 5)


def test_exactly_at_the_limit(made):
    d, T, run = made
    top, w = by_hand(T)
    assert weights.check(T, top, w) == 0
    assert weights.bound(w, weights.State(T, KNOWN), 70) == 141 * weights.D
    weights.write(T, w, top, 70, d / "h")
    run(70, 15, d / "kept", PRE=KNOWN, PRICE=d / "h", PLIM=141)
    assert (d / "kept").read_text() == KNOWN + " 70 15\n"
    w["lam"][top.free] += 1
    with pytest.raises(ValueError):
        weights.write(T, w, top, 70, d / "h2")


def test_lister_agrees_with_python_row_by_row(made):
    d, T, run = made
    pre = first(KNOWN, 20)
    w, _ = weights.make(T, pre, [first(KNOWN, i) for i in range(20, 71, 5)], d / "w2", mmax=70)
    for k in range(21, 71, 7):
        most = max(weights.bound(w, weights.State(T, first(KNOWN, i)), 70) for i in range(21, k + 1))
        for limit, cut in ((most, False), (most - 1, True)):    # one unit of 1e-9 decides
            run(70, 15, PRE=KNOWN, PRICE=d / "w2", PLIM=f"{limit // weights.D}.{limit % weights.D:09d}", DUMP=d / "seen", DUMPD=k)
            assert ((d / "seen").read_text() == "") == cut


def test_rounding_is_repaired_and_bad_weights_are_noticed(made):
    d, T, _ = made
    top = weights.State(T, first(KNOWN, 20))
    y = weights.solve(T, top, [weights.State(T, first(KNOWN, 30))], 70, 140.6)
    y[:T["NC"]] += 1e-4                                     # far worse than any solver
    w = weights.exact(T, top, y)
    assert weights.check(T, top, w) == 0
    w["lam"][top.free] += weights.D // 100
    assert weights.check(T, top, w) > weights.D // 200
    assert weights.make(T, first(KNOWN, 20), [], d / "none") is None


def refused(run, *a, **env):
    with pytest.raises(subprocess.CalledProcessError) as e:
        run(*a, **env)
    assert e.value.returncode == 2
    return e.value.stderr


def test_weights_are_refused_outside_their_scope(made):
    d, T, run = made
    top, w = by_hand(T)
    weights.write(T, w, top, 69, d / "s")
    assert "MMAX" in refused(run, 70, 15, PRE=KNOWN, PRICE=d / "s")
    weights.write(T, w, top, 70, d / "s")
    assert "other rows" in refused(run, 70, 15, PRE="66" + KNOWN[2:], PRICE=d / "s")
    assert "other rows" in refused(run, 70, 15, PRE=first(KNOWN, 60), PRICE=d / "s")
    assert "other rows" in refused(run, 70, 15, PRICE=d / "s")
    good = (d / "s").read_bytes()
    for at, value, word in ((16, 1, "table"), (40, 0, "other rows"), (40, -5, "other rows"), (40, 10 ** 15, "other rows"),
                            (56, 10 ** 18, "range")):
        body = good[:at] + struct.pack("<q", value) + good[at + 8:-8]
        (d / "bad").write_bytes(body + struct.pack("<Q", weights.fnv(body)))
        assert word in refused(run, 70, 15, PRE=KNOWN, PRICE=d / "bad")
    for at in (1, 9, 48, 64 + 16 * 68 + 8 * 719, len(good) - 1):    # head, seed, a weight, the checksum itself
        b = bytearray(good)
        b[at] ^= 1
        (d / "bad").write_bytes(b)
        refused(run, 70, 15, PRE=KNOWN, PRICE=d / "bad", PLIM=141)
    for part in (b"", good[:20], good[:-8]):
        (d / "bad").write_bytes(part)
        refused(run, 70, 15, PRE=KNOWN, PRICE=d / "bad")


@pytest.mark.parametrize("env", [dict(PRE="66[4321"), dict(PRE="66[999]6"), dict(PRE="65"), dict(PRE="6x6"), dict(PRE=""),
                                 dict(PRE="[4321]66"), dict(PRE="6" * 31), dict(DUMP="x"), dict(DUMPONLY=1),
                                 dict(DUMP="/nowhere/x", DUMPD=5), dict(DUMP="x", DUMPD=5, DUMPMOD=0), dict(PLIM="nan", PRE="6")])
def test_bad_options_are_refused(made, env):
    refused(made[2], 30, 15, **env)


def test_a_trial_leaves_no_ordinary_receipt(made, monkeypatch):
    d, T, run = made
    import run_parts
    o = d / "p0.txt"
    run(70, 15, o, PRE=KNOWN, DUMP=d / "x", DUMPD=20, DUMPONLY=1)
    assert (d / "p0.txt.trial.json").exists() and not run_parts.finished(d, 0)
    monkeypatch.setenv("PRE", KNOWN)
    with pytest.raises(SystemExit):
        run_parts.main("x", "y", "70", "15", "1", "1", str(d / "out"), "1")
    assert not (d / "out").exists()


def test_a_refused_or_trial_run_leaves_ordinary_output_alone(made):
    d, T, run = made
    top, w = by_hand(T)
    weights.write(T, w, top, 70, d / "r")
    o, j = d / "p7.txt", d / "p7.txt.json"
    o.write_text(KNOWN + " 70 15\n")
    for receipt in (False, True):
        if receipt:
            j.write_text('{"passed": 1}')
        for env in (dict(PRE=first(KNOWN, 60), PRICE=d / "r"), dict(PRE=KNOWN, PRICE=d / "r"), dict(PRE=KNOWN)):
            refused(run, 70, 15, o, DUMP=d / "never", DUMPD=5, **env)
            assert o.read_text() == KNOWN + " 70 15\n" and j.exists() == receipt
    assert j.read_text() == '{"passed": 1}'
    assert not (d / "p7.txt.trial.json").exists() and not (d / "never").exists()


def test_fractions_are_not_written(made):
    d, T, _ = made
    top, w = by_hand(T)
    w["lam"] = w["lam"] + np.where(top.free, 0.5, 0)
    w["kap"] -= 3
    with pytest.raises(ValueError, match="whole numbers"):
        weights.write(T, w, top, 70, d / "f")
    assert not (d / "f").exists()
