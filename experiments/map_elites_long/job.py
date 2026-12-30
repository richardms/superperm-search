"""Run mapl over many seeds in parallel, one small part per seed; finished parts are skipped.

    python job.py EXE OUTDIR THREADS STOP_AT [FIRST_SEED [STARTS]]      STOP_AT is local time, e.g. 2026-12-30T08:00

With STARTS the job aims that many starts at 5,904 only, gives each the full number of edits, and then ends.
Without it, every fifth seed aims at 5,905 (TG=15, a running check that the search can succeed), the others at 5,904 (TG=20).
A part takes about 1 to 3 minutes. It starts no new part after STOP_AT or once the file named by PCSHARE_REQUEST
exists, waits for the running parts, writes summary.json and exits 0.  A finish of 5,904 (a W line with value 20)
is copied to FOUND.txt at once.
"""
import collections
import datetime
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETTING = dict(WM=".1", WO="0", DEC=".05", WN=".1", MINR="60", MAXR="110", K1="1", BUILD="3", CAP="20000",
               TOUR="32", QUIT="5000000")
EDITS, FIRST = "20000000", 200_000


def main(exe, out, threads, stop_at, first=FIRST, starts=None):
    out.mkdir(parents=True, exist_ok=True)
    end = datetime.datetime.fromisoformat(stop_at)
    lock, state = threading.Lock(), dict(next=first)
    errors = []
    setting = dict(SETTING, QUIT="-1") if starts else SETTING

    def stop():
        request = os.environ.get("PCSHARE_REQUEST")
        return bool(errors) or datetime.datetime.now() >= end or bool(request and Path(request).exists())

    def worker():
        while not stop():
            with lock:
                seed = state["next"]
                if starts and seed >= first + starts:
                    return
                state["next"] += 1
            target = "15" if seed % 5 == 0 and not starts else "20"
            done = out / f"T{target}_{seed}.txt"
            if done.exists():
                continue
            part = done.with_suffix(".part")
            with open(part, "w") as f:
                code = subprocess.run([str(exe), EDITS, str(seed)], cwd=HERE, stdout=f,
                                      env=dict(os.environ, TG=target, **setting)).returncode
            lines = part.read_text().splitlines()
            if code or not lines or not lines[-1].startswith("S "):
                errors.append((seed, code))
                return
            wins = [x for x in lines if x.startswith("W")]
            if wins and target == "20":
                with lock, open(out / "FOUND.txt", "a") as f:
                    f.write("\n".join(wins) + "\n")
            os.replace(part, done)
            print(done.name, "hits", len(lines) - 1, "finishes", len(wins), flush=True)

    pool = [threading.Thread(target=worker) for _ in range(threads)]
    for t in pool:
        t.start()
        time.sleep(0.2)
    for t in pool:
        t.join()
    total = {k: collections.Counter() for k in ("15", "20")}
    for f in out.glob("T*_*.txt"):
        c = total[f.name[1:3]]
        c["starts"] += 1
        for x in f.read_text().splitlines():
            v = x.split()
            if v[0] == "S":
                c["edits"] += int(v[2])
                c["seconds"] += round(float(v[-1]))
            else:
                c[{"0": "dead", "1": "finish", "-1": "open"}[v[4]]] += 1
    (out / "summary.json").write_text(json.dumps(total, indent=1))
    print(json.dumps(total), "errors", errors, flush=True)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), int(sys.argv[3]), sys.argv[4], *map(int, sys.argv[5:7])))
