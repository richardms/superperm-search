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


def test_gpu_turns():
    waiting = [job(1, "codex", 2, gpu=True, running=False), job(2, "claude", 2, gpu=True, running=False)]
    assert sizes(12, waiting) == {1: 2, 2: 0}
    assert sizes(12, waiting, gpu_last="codex") == {1: 0, 2: 2}
    assert sizes(12, waiting, gpu_on=False) == {1: 0, 2: 0}
    # A running or claimed GPU job keeps the GPU. CPU jobs are not held up.
    assert sizes(12, [job(3, "claude", 2, gpu=True), *waiting, job(4, "codex", 12)]) == {3: 2, 1: 0, 2: 0, 4: 10}
    assert sizes(12, [job(3, "claude", 1, claimed=True, gpu=True), *waiting]) == {1: 0, 2: 0}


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
