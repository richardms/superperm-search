"""Offline paired cost of the native solver alone and with the Python two-exit test."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from replay import canonical, results, stopped
from split_check import diagnose
import verify as v


def child_cpu(proc, before):
    """CPU seconds of the single solver child after it has exited."""
    if os.name != "nt":
        end = os.times()
        return (
            end.children_user + end.children_system - before.children_user - before.children_system
        )
    # os.times() does not include child CPU time on Windows. Query only
    # the finished solver process through the handle returned by Popen.
    import ctypes as ct
    from ctypes import wintypes as wt

    times = (wt.FILETIME * 4)()
    get_times = ct.WinDLL("kernel32", use_last_error=True).GetProcessTimes
    get_times.argtypes = [wt.HANDLE] + [ct.POINTER(wt.FILETIME)] * 4
    get_times.restype = wt.BOOL
    if not get_times(int(proc._handle), *(ct.byref(t) for t in times)):
        raise ct.WinError(ct.get_last_error())
    return sum((t.dwHighDateTime << 32) + t.dwLowDateTime for t in times[2:]) / 10_000_000


def cases(records):
    # Use the first (written spelling, origin) in lexicographic order for
    # each mirror pair. Retain the exact label so we can check node counts.
    chosen = {}
    for record in records:
        for s, r in record["exact"].items():
            k = canonical(s)
            if k not in chosen or (s, r["origin"]) < chosen[k][:2]:
                chosen[k] = (s, r["origin"], r)
    out = []
    for _, (s, o, item) in sorted(chosen.items()):
        marked, ban, _ = v.check(0, 144, o, s, 20, 20, positive=False)
        args = [
            1_000_000,
            "-",
            len(marked),
            len(ban),
            len(v.donors[0]),
            *sorted(marked),
            *sorted(ban),
            *v.donors[0],
        ]
        out.append((marked, ban, " ".join(map(str, args)) + "\n", item))
    return out


def measure(samples, probe):
    before = os.times()
    cpu, wall = time.process_time(), time.monotonic()
    skipped = visits = capped = 0
    with subprocess.Popen(
        [ROOT / ("treefinish" + v.SUFFIX)],
        cwd=ROOT,
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as solver:
        for marked, banned, request, item in samples:
            if stopped():
                solver.stdin.close()
                solver.wait()
                raise SystemExit("Incomplete timing pass")
            if probe:
                status, _ = diagnose(marked, banned)
                assert status in {"both_exits", "combined", "later", "undecided", "connected"}
                if status in {"both_exits", "combined", "later"}:
                    assert item["status"] == "dead"
                    skipped += 1
                    continue
            solver.stdin.write(request)
            solver.stdin.flush()
            code, nodes, *_ = solver.stdout.readline().split()
            assert {"0": "dead", "1": "word", "-1": "capped"}[code] == item["status"]
            assert int(nodes) == item["nodes"]
            visits += int(nodes)
            capped += int(code == "-1")
        solver.stdin.close()
        assert solver.wait(timeout=10) == 0
        native_cpu = child_cpu(solver, before)
    python_cpu = time.process_time() - cpu
    return dict(
        spellings=len(samples),
        skipped=skipped,
        native_calls=len(samples) - skipped,
        nodes=visits,
        capped=capped,
        native_cpu=native_cpu,
        python_cpu=python_cpu,
        total_cpu=native_cpu + python_cpu,
        wall=time.monotonic() - wall,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert sys.argv[1:] in ([], ["--pilot"])
    data = (
        [json.loads((ROOT / "evidence" / "pilot.json").read_bytes())]
        if sys.argv[1:]
        else results(ROOT / "evidence" / "followup.jsonl.gz")
    )
    samples = cases(data)
    for probe in (False, True):
        print("probe" if probe else "baseline", json.dumps(measure(samples, probe)), flush=True)
