import os
import subprocess
import sys
import time

import pytest

from tools import pcshare


def job(i, owner, threads, claimed=False):
    return {"id": i, "owner": owner, "threads": threads, "claimed": claimed}


def sizes(limit, jobs, processors=24):
    shares = pcshare.allocate(limit, jobs, processors)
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


@pytest.mark.skipif((os.cpu_count() or 1) < 2, reason="needs two processors")
def test_live_sharing(tmp_path):
    env = {**os.environ, "PCSHARE_DIR": str(tmp_path / "state"), "PCSHARE_POLL": "0.2"}
    tool = [sys.executable, pcshare.__file__]

    def call(*args):
        return subprocess.run([*tool, *args], env=env, text=True, capture_output=True, check=True).stdout

    call("limit", "2")
    script = "import time\nwhile True: time.sleep(1)"
    procs = []

    def start(owner):
        procs.append(subprocess.Popen([*tool, "run", "--owner", owner, "--threads", "2", "--name", "t", "--",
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
        first.kill()  # a killed wrapper must not block the others
        first.wait()
        expect("0 jobs")
    finally:
        for p in procs:
            p.kill()
