"""MAP-Elites for long main paths (issue 295): the program repeats a short run, reads back what it writes, the
runner makes and skips its parts, and the stored working paths are main paths of value 15."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "experiments" / "map_elites_long"
ROW = re.compile(r"([1-6])(?:\[([1-4]+)\])?")
SETTING = dict(WM=".1", WO="0", DEC=".05", WN=".1", MINR="60", K1="1", BUILD="3", CAP="20000", TOUR="32")


@pytest.fixture(scope="module")
def binary(tmp_path_factory):
    compiler = shutil.which("c++")
    if compiler is None:
        pytest.skip("no C++ compiler")
    exe = tmp_path_factory.mktemp("bin") / "mapl"
    subprocess.run([compiler, "-O2", "-std=c++17", str(HERE / "mapl.cpp"), "-o", str(exe)], check=True)
    return exe


def run(exe, edits, seed, **more):
    env = dict(os.environ, **SETTING, **more)
    return subprocess.run([str(exe), str(edits), str(seed)], cwd=HERE, env=env, check=True, text=True,
                          capture_output=True).stdout.splitlines()


def value(route):
    rows = ROW.findall(route)
    return sum(int(d) - 5 * max(1, len(j) - 2) for d, j in rows), len(rows)


def test_a_seed_repeats(binary):
    a, b = (run(binary, 200_000, 7, TG="15")[-1].rsplit(" ", 1)[0] for _ in range(2))
    assert a == b and a.startswith("S att 200000 seed 7")


def test_a_known_main_path_is_finished(binary, tmp_path):
    from superperm.routes import lay

    known = (HERE / "overnight_working.txt").read_text().split()
    pool = tmp_path / "pool.txt"
    pool.write_text("\n".join(known))
    lines = [x.split() for x in run(binary, 0, 1, TG="15", POOL=str(pool))]
    done = [v for v in lines if v[0] == "W"]
    assert done and all(v[3] in known and (int(v[1]), int(v[2])) == value(v[3]) for v in done)
    assert not [v for v in lines if v[0] == "H" and v[4] == "0"]  # none of them is called dead
    assert all(lay(route, 7, 0) is not None for route in known)


def test_stored_paths():
    known = (HERE / "overnight_working.txt").read_text().split()
    assert len(set(known)) == 59
    assert {value(r)[0] for r in known} == {15} and min(value(r)[1] for r in known) >= 60


def test_runner_skips_finished_parts(binary, tmp_path):
    sys.path.append(str(HERE))  # last: other folders have modules of the same names
    import job

    old = job.EDITS
    job.EDITS = "20000"
    try:
        assert job.main(binary, tmp_path, 2, "2999-01-01T00:00", 400_000, 3) == 0
        times = {p.name: p.stat().st_mtime_ns for p in tmp_path.glob("T20_*.txt")}
        assert sorted(times) == ["T20_400000.txt", "T20_400001.txt", "T20_400002.txt"]
        assert job.main(binary, tmp_path, 2, "2999-01-01T00:00", 400_000, 3) == 0
        assert times == {p.name: p.stat().st_mtime_ns for p in tmp_path.glob("T20_*.txt")}
    finally:
        job.EDITS = old
        sys.path.remove(str(HERE))
    total = json.loads((tmp_path / "summary.json").read_text())["20"]
    assert (total["starts"], total["edits"]) == (3, 60_000)
