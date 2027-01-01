"""Runs the parts of one list that are not finished yet (as run_parts.sh, for any system).

    python run_parts.py LONGPATHS TABLE MMAX VMIN NPARTS SPLIT OUTDIR PROCS

LONGPATHS is the compiled longpaths.cpp, TABLE comes from tables.py.  A part is finished when OUTDIR/pN.txt.json
exists and OUTDIR/pN.txt has the number of lines it gives, so the run can be stopped and started again with the same command.  The reach table is built once
(OUTDIR/reach.bin); the parts share the bounds of the window test through OUTDIR/reach.bin.window.

At most PROCS parts run at a time, and no more than the processors this process is allowed to use (looked at
before every start, when psutil is there).  When the file named by the environment variable PCSHARE_REQUEST
appears, no new part is started, the running parts are finished, and the script ends with 0: unfinished parts
leave nothing behind but a .tmp file that the next run overwrites.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

try:
    import psutil
except ImportError:                      # pragma: no cover
    psutil = None


def allowed(procs):
    if psutil is not None:
        try:
            return max(1, min(procs, len(psutil.Process().cpu_affinity())))
        except Exception:
            pass
    return procs


def asked_to_stop():
    name = os.environ.get("PCSHARE_REQUEST")
    return bool(name) and os.path.exists(name)


TRIAL = ("PRE", "PRICE", "PLIM", "DUMP", "DUMPD", "DUMPMOD", "DUMPONLY")     # options of longpaths that leave things out


def finished(out, n):
    """A part is finished when its receipt is there and its file has the number of lines the receipt gives."""
    try:
        want = json.loads((out / f"p{n}.txt.json").read_text())["passed"]
        return (out / f"p{n}.txt").read_bytes().count(b"\n") == want
    except (OSError, ValueError, KeyError):
        return False


def main(exe, table, mmax, vmin, nparts, split, outdir, procs):
    trial = [k for k in TRIAL if k in os.environ]
    if trial:
        sys.exit(f"{', '.join(trial)} set: these are for trials of one branch, not for a full list")
    nparts, procs = int(nparts), int(procs)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    reach = out / "reach.bin"
    env = dict(os.environ, REACH=str(reach))
    if not reach.exists():
        none = out / "none.window"
        with open(out / "reach.log", "w") as log:
            subprocess.run([exe, table, table + ".inv", mmax, vmin, "-", "0", "1000000000", split],
                           env=dict(env, WINDOW=str(none)), stdout=log, stderr=subprocess.STDOUT, check=True)
        if none.exists():
            none.unlink()
    todo = [n for n in range(nparts) if not finished(out, n)]
    print(f"{nparts - len(todo)} of {nparts} parts finished before", flush=True)
    running, failed, done, t0 = {}, [], 0, time.time()
    while todo or running:
        stop = asked_to_stop()
        while todo and not stop and len(running) < allowed(procs):
            n = todo.pop(0)
            log = open(out / f"p{n}.log", "w")
            cmd = [exe, table, table + ".inv", mmax, vmin, str(out / f"p{n}.tmp"), str(n), str(nparts), split]
            running[n] = (subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT), log)
        for n, (proc, log) in list(running.items()):
            if proc.poll() is None:
                continue
            log.close()
            del running[n]
            if proc.returncode == 0:
                os.replace(out / f"p{n}.tmp", out / f"p{n}.txt")
                os.replace(out / f"p{n}.tmp.json", out / f"p{n}.txt.json")
                done += 1
                if done % 50 == 0:
                    print(f"{done} parts in {time.time() - t0:.0f} s, {len(todo)} to start", flush=True)
            else:
                failed.append(n)
                print(f"part {n} failed with {proc.returncode}", flush=True)
        if stop and not running:
            print(f"asked to stop: {len(todo)} parts left", flush=True)
            return 0
        time.sleep(0.2)
    print(f"finished: {done} parts now, {len(failed)} failed", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:9]))
