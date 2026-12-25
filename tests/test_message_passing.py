import pytest

pytest.importorskip("numba")

import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "experiments" / "message_passing"
DATA = ROOT / "data" / "message_passing"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from mp_problem import write_beam, write_many  # noqa: E402
from mp_string import string_of  # noqa: E402

from superperm.forest import settle  # noqa: E402

COMPILER = shutil.which("g++") or shutil.which("c++")


def build(name, tmp_path):
    if COMPILER is None:
        pytest.skip("no C++ compiler")
    exe = tmp_path / name
    subprocess.run([COMPILER, "-O2", "-std=c++17", "-o", str(exe), str(HERE / f"{name}.cpp")], check=True)
    return exe


def checked():
    """main paths of six symbols from the check of issue 130 whose finishes were counted to the end, small first"""
    rows = [json.loads(x) for x in open(DATA / "n6_check.jsonl")]
    return sorted((r for r in rows if r["counted_to_end"]), key=lambda r: r["count_nodes"])


def test_stored_string_is_rebuilt():
    d = json.loads(open(DATA / "strings_n7.jsonl").readline())
    from superperm.routes import build_string
    s = build_string(d["route"], d["loops"], 7, 0)
    assert s == d["string"] and len(s) == d["length"] == 5907


def test_count_agrees_with_the_stored_counts_and_with_settle(tmp_path):
    exe = build("count", tmp_path)
    rows = checked()[:6]
    with_f = [r for r in checked() if r["finishes"] > 0][:2]
    rows = rows + [r for r in with_f if r not in rows]
    prob = tmp_path / "p.txt"
    assert write_many([r["route"] for r in rows], str(prob), n=6) == len(rows)
    out = subprocess.run([str(exe), "30000"], stdin=open(prob), capture_output=True, text=True, check=True).stdout
    got = {w[0]: (int(float(w[2])), w[4]) for w in (x.split() for x in out.splitlines() if x)}
    for r in rows:
        assert got[r["route"]] == (r["finishes"], "0")
        verdict = settle(r["route"], 6, 0, cap=1_000_000)[0]
        assert verdict == ("works" if r["finishes"] else "dead")


def test_estimate_reproduces_the_stored_scan(tmp_path):
    exe = build("estimate", tmp_path)
    rows = checked()[:8]
    prob = tmp_path / "p.txt"
    write_many([r["route"] for r in rows], str(prob), n=6)
    out = subprocess.run([str(exe), "3000", "0.6", "0.5", "9"], stdin=open(prob), capture_output=True, text=True,
                         check=True).stdout
    got = {w[0]: w for w in (x.split() for x in out.splitlines() if x)}
    for r in rows:
        w = got[r["route"]]
        assert int(w[1]) == r["loops"]
        assert float(w[5]) == pytest.approx(r["cross"], abs=0.02)
        assert float(w[10]) == pytest.approx(r["u_last"], abs=0.01)
        assert (w[16] == "0") == r["settled_to_end"]


def test_beam_runs_and_its_rows_map_back(tmp_path):
    exe = build("beam", tmp_path)
    prob = tmp_path / "t5.txt"
    assert write_beam("66666", str(prob)) == 138
    best = tmp_path / "best.txt"
    r = subprocess.run([str(exe), str(prob), "1", "20", "5", "10", "1", "5"], capture_output=True, text=True,
                       timeout=120, env={"BEST": str(best)}, check=True)
    assert r.stdout.startswith("start: 138 loops to place")
    assert "end: best left" in r.stdout or "FOUND" in r.stdout
    used = [int(x) for x in open(best).read().split()]
    loops, s = string_of("66666", used)
    assert len(set(loops)) == len(used)
    assert (s is not None) == ("FOUND" in r.stdout)           # a partial finish gives no string
