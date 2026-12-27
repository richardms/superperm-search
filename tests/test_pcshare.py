import datetime as dt
import os
import subprocess
import sys
import time

import pytest

from tools import pcshare


def job(i, owner, threads, claimed=False, gpu=False, running=True):
    return {"id": i, "owner": owner, "threads": threads, "claimed": claimed, "gpu": gpu, "running": running}


def sizes(limit, jobs, processors=24, caps={}, gpu_on=True, gpu_last=None):
    data = {"limit": limit, "jobs": jobs, "caps": caps, "gpu_on": gpu_on, "gpu_last": gpu_last}
    shares = pcshare.allocate(data, processors)
    used = [c for cpus in shares.values() for c in cpus]
    assert len(used) == len(set(used))  # no processor is given twice
    return {i: len(c) for i, c in shares.items()}


def test_shares():
    assert sizes(12, [job(1, "codex", 12)]) == {1: 12}
    assert sizes(12, [job(1, "codex", 12), job(2, "claude", 12)]) == {1: 6, 2: 6}
    assert sizes(12, [job(1, "codex", 12), job(2, "claude", 2)]) == {1: 10, 2: 2}
    # Two Claude jobs together get no more than Claude's half.
    assert sizes(12, [job(1, "codex", 12), job(2, "claude", 8), job(3, "claude", 8)]) == {1: 6, 2: 3, 3: 3}
    # A job outside the wrapper keeps its threads.
    assert sizes(12, [job(1, "codex", 12, True), job(2, "claude", 12)]) == {2: 0}
    assert sizes(0, [job(1, "codex", 4)]) == {1: 0}
    # A cap on one owner leaves the rest to the other.
    assert sizes(12, [job(1, "codex", 12), job(2, "claude", 12)], caps={"codex": 4}) == {1: 4, 2: 8}
    # Any further model is an owner like the first two.
    three = [job(1, "codex", 12), job(2, "claude", 12), job(3, "gemini", 12)]
    assert sizes(12, three) == {1: 4, 2: 4, 3: 4}
    assert sizes(12, three, caps={"gemini": 2}) == {1: 5, 2: 5, 3: 2}


def test_gpu_turns():
    waiting = [job(1, "codex", 2, gpu=True, running=False), job(2, "claude", 2, gpu=True, running=False)]
    assert sizes(12, waiting) == {1: 2, 2: 0}
    assert sizes(12, waiting, gpu_last="codex") == {1: 0, 2: 2}
    assert sizes(12, waiting, gpu_on=False) == {1: 0, 2: 0}
    third = job(3, "gemini", 2, gpu=True, running=False)
    assert sizes(12, [*waiting, third], gpu_last="codex") == {1: 0, 2: 2, 3: 0}
    assert sizes(12, [waiting[1], third], gpu_last="claude") == {2: 0, 3: 2}
    # A running or claimed GPU job keeps the GPU. CPU jobs are not held up.
    assert sizes(12, [job(3, "claude", 2, gpu=True), *waiting, job(4, "codex", 12)]) == {3: 2, 1: 0, 2: 0, 4: 10}
    assert sizes(12, [job(3, "claude", 1, claimed=True, gpu=True), *waiting]) == {1: 0, 2: 0}


def test_timed_changes():
    monday = dt.datetime(2026, 12, 21, 8, 0)
    data = {"limit": 12, "caps": {}, "schedule": [], "seen": monday.isoformat()}
    pcshare.add_rule(data, "8:30", "weekdays", 6)
    pcshare.add_rule(data, "22:00", "every day", 20)
    pcshare.add_rule(data, "07:00", "every day", 4, "Codex")
    pcshare.apply_schedule(data, monday.replace(minute=29))
    assert (data["limit"], data["caps"]) == (12, {})
    pcshare.apply_schedule(data, monday.replace(minute=30))
    assert data["limit"] == 6
    data["limit"] = 9  # a change by hand holds until the next timed one
    pcshare.apply_schedule(data, monday.replace(hour=21))
    assert data["limit"] == 9
    # Nobody looked for a night: the changes are made in order.
    pcshare.apply_schedule(data, dt.datetime(2026, 12, 22, 7, 30))
    assert (data["limit"], data["caps"]) == (20, {"codex": 4})
    # The weekday change does not come on Saturday.
    pcshare.apply_schedule(data, dt.datetime(2026, 12, 26, 12, 0))
    assert data["limit"] == 20
    assert pcshare.next_due(data["schedule"][0], dt.datetime(2026, 12, 26, 12, 0)) == dt.datetime(2026, 12, 28, 8, 30)
    with pytest.raises(ValueError):
        pcshare.add_rule(data, "25:00", "every day", 4)


@pytest.mark.skipif((os.cpu_count() or 1) < 2, reason="needs two processors")
def test_live_sharing(tmp_path):
    env = {**os.environ, "PCSHARE_DIR": str(tmp_path / "state"), "PCSHARE_POLL": "0.2"}
    tool = [sys.executable, pcshare.__file__]

    def call(*args):
        return subprocess.run([*tool, *args], env=env, text=True, capture_output=True, check=True).stdout

    call("limit", "2")
    script = "import time\nwhile True: time.sleep(1)"
    procs = []

    def start(owner, *more):
        procs.append(subprocess.Popen([*tool, "run", "--owner", owner, "--threads", "2", "--name", "t", *more, "--",
                                       sys.executable, "-c", script], env=env, stdout=subprocess.PIPE, text=True))
        return procs[-1]

    def expect(text):
        deadline = time.time() + 20
        while text not in (out := call("status")):
            assert time.time() < deadline, out
            time.sleep(0.2)

    try:
        first = start("codex")
        assert "started on 2 of 2" in first.stdout.readline()
        second = start("claude")
        assert "started on 1 of 2" in second.stdout.readline()
        assert "now has 1 threads" in first.stdout.readline()
        call("stop", "2")
        assert second.wait(20) == 1
        assert "now has 2 threads" in first.stdout.readline()
        call("limit", "1", "--owner", "codex")
        assert "now has 1 threads" in first.stdout.readline()
        call("limit", "2", "--owner", "codex")
        assert "now has 2 threads" in first.stdout.readline()
        third = start("codex", "--gpu")
        assert "started" in third.stdout.readline()
        fourth = start("claude", "--gpu")
        assert "waiting for the GPU" in fourth.stdout.readline()
        call("stop", "3")
        assert third.wait(20) == 1
        assert "started" in fourth.stdout.readline()
        call("stop", "4")
        assert fourth.wait(20) == 1
        first.kill()  # a killed wrapper must not block the others
        first.wait()
        expect("0 jobs")
    finally:
        for p in procs:
            p.kill()


def test_sparse_cpus_and_shared_fallback():
    jobs = [job(1, "claude", 1), job(2, "codex", 1)]
    data = dict(jobs=jobs, limit=1, caps={}, gpu_on=True, gpu_last=None)
    shares = pcshare.allocate(data, [3, 5, 12])
    assert shares[1] == shares[2] == [12]
    data["limit"] = 2
    shares = pcshare.allocate(data, [3, 5, 12])
    assert shares == {1: [12], 2: [5]}


def test_claims_count_towards_owner_share():
    jobs = [job(1, "codex", 6, claimed=True), job(2, "codex", 12, running=False),
            job(3, "claude", 12)]
    assert sizes(12, jobs) == {2: 0, 3: 6}


def test_paused_owner_does_not_block_gpu():
    jobs = [job(1, "codex", 1, gpu=True, running=False),
            job(2, "claude", 1, gpu=True, running=False)]
    assert sizes(2, jobs, caps={"codex": 0}) == {1: 0, 2: 1}


def test_paused_jobs_give_their_threads_away():
    frozen = {**job(1, "codex", 12), "pause": True, "paused": True}
    other = job(2, "claude", 12)
    assert sizes(12, [frozen, other]) == {1: 0, 2: 12}
    # Asked to pause or to go on, it still needs or again needs its share.
    assert sizes(12, [{**frozen, "paused": False}, other]) == {1: 6, 2: 6}
    assert sizes(12, [{**frozen, "pause": False}, other]) == {1: 6, 2: 6}
    # A frozen GPU job keeps the GPU. One that saved its work has given it back.
    waiting = job(3, "claude", 2, gpu=True, running=False)
    assert sizes(12, [{**frozen, "gpu": True}, waiting]) == {1: 0, 3: 0}
    assert sizes(12, [{**frozen, "gpu": True, "running": False}, waiting]) == {1: 0, 3: 2}
    # Before a restart nothing new begins.
    data = {"limit": 12, "jobs": [other, waiting], "caps": {}, "gpu_on": True, "gpu_last": None, "restart": True}
    assert {i: len(c) for i, c in pcshare.allocate(data, 24).items()} == {2: 12, 3: 0}


@pytest.mark.parametrize("kill_wrapper", [False, True])
def test_worker_cleanup(tmp_path, kill_wrapper):
    pidfile = tmp_path / "pid"
    script = """
import pathlib, subprocess, sys, time
p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(15)'])
pathlib.Path(sys.argv[1]).write_text(str(p.pid))
time.sleep(float(sys.argv[2]))
"""
    cmd = [sys.executable, pcshare.__file__, "run", "--owner", "test", "--threads", "1",
           "--name", "test", "--", sys.executable, "-c", script, str(pidfile),
           "15" if kill_wrapper else "0"]
    env = dict(os.environ, PCSHARE_DIR=str(tmp_path), PCSHARE_POLL="0.05")
    with subprocess.Popen(cmd, env=env) as wrapper:
        deadline = time.monotonic() + 8
        while not pidfile.exists() or not pidfile.read_text():
            assert time.monotonic() < deadline
            time.sleep(0.02)
        worker = int(pidfile.read_text())
        if kill_wrapper:
            wrapper.kill()
        wrapper.wait(timeout=5)
        while pcshare.started(worker) is not None:
            assert time.monotonic() < deadline
            time.sleep(0.05)
