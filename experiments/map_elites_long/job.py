"""Run mapl over many seeds in parallel, one small part per seed; finished parts are skipped.

    python job.py EXE OUTDIR THREADS STOP_AT [FIRST_SEED [STARTS]]      STOP_AT is local time, e.g. 2026-12-30T08:00

With STARTS the job aims that many starts at 5,904 only, gives each the full number of edits, and then ends.
Use a separate OUTDIR for this mode: completed parts must match the requested seed range and full edit budget.
Without it, every fifth seed aims at 5,905 (TG=15, a running check that the search can succeed), the others at 5,904 (TG=20).
A part takes about 1 to 3 minutes. It starts no new part after STOP_AT or once the file named by PCSHARE_REQUEST
exists, waits for the running parts, writes summary.json and exits 0.  A finish of 5,904 (a W line with value 20)
is copied to FOUND.txt when the part completes, even in a 5,905 calibration part.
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


def full_budget_receipt(lines, seed):
    """Check the final seed and edit count in the executable's summary line."""
    try:
        v = lines[-1].split()
        return (v[:2] == ["S", "att"] and int(v[2]) == int(EDITS)
                and v[3] == "seed" and int(v[4]) == seed)
    except (ValueError, IndexError):
        return False


def main(exe, out, threads, stop_at, first=FIRST, starts=None):
    full = starts is not None
    if full and starts <= 0:
        raise ValueError("STARTS must be positive")
    out.mkdir(parents=True, exist_ok=True)
    end = datetime.datetime.fromisoformat(stop_at)
    lock, state = threading.Lock(), dict(next=first)
    errors = []
    setting = dict(SETTING, QUIT="-1") if full else SETTING
    if full:
        # Older early-stop logs must not silently stand in for full-budget starts.
        expected = {f"T20_{seed}.txt": seed for seed in range(first, first + starts)}
        for path in out.glob("T*_*.txt"):
            if path.name not in expected or not full_budget_receipt(
                    path.read_text().splitlines(), expected[path.name]):
                raise ValueError(f"{path}: incompatible full-budget receipt; use a separate OUTDIR")

    def stop():
        request = os.environ.get("PCSHARE_REQUEST")
        return bool(errors) or datetime.datetime.now() >= end or bool(request and Path(request).exists())

    def worker():
        while not stop():
            with lock:
                seed = state["next"]
                if full and seed >= first + starts:
                    return
                state["next"] += 1
            target = "15" if seed % 5 == 0 and not full else "20"
            done = out / f"T{target}_{seed}.txt"
            if done.exists():
                continue
            part = done.with_suffix(".part")
            with open(part, "w") as f:
                code = subprocess.run([str(exe), EDITS, str(seed)], cwd=HERE, stdout=f,
                                      env=dict(os.environ, TG=target, **setting)).returncode
            lines = part.read_text().splitlines()
            if (code or not lines or not lines[-1].startswith("S ")
                    or (full and not full_budget_receipt(lines, seed))):
                errors.append((seed, code))
                return
            wins = [x for x in lines if x.startswith("W")]
            wins5904 = [x for x in wins if x.split()[1] == "20"]
            if wins5904:
                with lock, open(out / "FOUND.txt", "a") as f:
                    f.write("\n".join(wins5904) + "\n")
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
                if v[0] == "W":
                    c["finish_value_" + v[1]] += 1
    (out / "summary.json").write_text(json.dumps(total, indent=1))
    print(json.dumps(total), "errors", errors, flush=True)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), int(sys.argv[3]), sys.argv[4], *map(int, sys.argv[5:7])))
