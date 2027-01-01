"""The suite's runner, tools/run_tests.py."""
import importlib.util
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("run_tests", ROOT / "tools" / "run_tests.py")
RT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RT)


def test_names_and_worker_counts():
    assert RT.name_of("test_stage1.py") == RT.name_of(str(ROOT / "tests" / "test_stage1.py")) == "tests/test_stage1.py"
    assert RT.name_of("experiments/stage8_cuda/test_compare.py") == "experiments/stage8_cuda/test_compare.py"
    with pytest.raises(SystemExit):
        RT.name_of("test_of_nothing.py")
    for j in ("0", "-2"):
        with pytest.raises(SystemExit):
            RT.main(["-j", j])
    assert all((ROOT / "tests" / f).is_file() for f in RT.SLOWEST)


def test_the_memory_limit_of_a_container(tmp_path):
    assert RT.cgroup_gb(tmp_path) == float("inf")
    (tmp_path / "memory.current").write_text("5000000000\n")
    (tmp_path / "memory.stat").write_text("anon 1\ninactive_file 2000000000\n")
    (tmp_path / "memory.max").write_text("max\n")
    assert RT.cgroup_gb(tmp_path) == float("inf")
    (tmp_path / "memory.max").write_text("8000000000\n")
    assert RT.cgroup_gb(tmp_path) == 5
    assert RT.free_gb() > 0


def test_stopping_ends_the_test_processes_and_what_they_started(tmp_path):
    out = tmp_path / "log.txt"
    log = open(out, "w")
    child = "import time; time.sleep(3); print('still here', flush=True)"
    p = RT.launch([sys.executable, "-c", f"import subprocess, sys; print('up', flush=True); "
                   f"subprocess.run([sys.executable, '-c', {child!r}])"], log)
    while "up" not in out.read_text():
        time.sleep(.05)
    time.sleep(.5)
    RT.stop({"x": (p, log, 0)})
    assert p.returncode not in (None, 0) and log.closed
    time.sleep(4)
    assert "still here" not in out.read_text()


def test_results_inside_the_repository_do_not_change_its_name(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@example.com", "commit", "-q", "--allow-empty", "-m",
                    "x"], cwd=tmp_path, check=True)
    monkeypatch.setattr(RT, "ROOT", tmp_path)
    out = tmp_path / "res"
    out.mkdir()
    before = RT.state(out)
    (out / "results.jsonl").write_text("{}")
    assert RT.state(out) == before
    (tmp_path / "new.py").write_text("x = 1")
    assert RT.state(out) != before


def test_slow_tests_of_finished_work_run_when_what_they_check_changes(tmp_path, monkeypatch):
    for f, watched in RT.WHEN_CHANGED.items():
        assert (ROOT / f).is_file() and all((ROOT / w).is_dir() if w.endswith("/") else (ROOT / w).is_file()
                                            for w in watched)
    files = ["tests/test_stage1.py", *RT.WHEN_CHANGED]
    assert RT.left_out(files, set()) == RT.left_out(files, {"README.md"}) == list(RT.WHEN_CHANGED)
    assert RT.left_out(files, None) == []                   # git cannot tell: run them
    assert "tests/test_map_elites.py" not in RT.left_out(files, {"experiments/map_elites/replay.py"})
    assert "tests/test_map_elites.py" not in RT.left_out(files, {"tests/test_map_elites.py"})
    assert "tests/test_map_elites.py" in RT.left_out(files, {"experiments/map_elites_long/x.py"})

    def git(*a):
        subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@example.com", *a], cwd=tmp_path, check=True)
    git("init", "-q")
    monkeypatch.setattr(RT, "ROOT", tmp_path)
    (tmp_path / "a").write_text("1")
    git("add", "a")
    git("commit", "-q", "-m", "x")
    assert RT.changed() is None                             # no origin/main
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    assert RT.changed() == set()
    (tmp_path / "b").write_text("1")
    git("add", "b")
    git("commit", "-q", "-m", "y")
    (tmp_path / "a").write_text("2")
    (tmp_path / "c").write_text("1")
    assert RT.changed() == {"a", "b", "c"}
