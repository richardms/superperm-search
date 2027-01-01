"""The whole test suite, each test file in a process of its own, several at a time.

    python tools/run_tests.py [-j 4] [--out DIR] [--again] [--free GB] [FILE ...]

One process a file keeps the memory of a big data test from adding up, and a new file waits while less than GB (4) of
memory is free.  The files that take longest start first, so that none of them is left to run alone at the end: their
times come from the last run in DIR, or from SLOWEST below.  DIR (default: test_results, which git ignores) gets the
output of each file and `results.jsonl`, a line a file: file, exit code, passed, skipped, failed, seconds, cpu, gb.
A file that passed in DIR is not run again while the repository's files are the same (`--again` runs all of them), so a
run that was stopped goes on.  The exit code is 0 when every file passed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLOWEST = """
test_record_range_data.py test_price_walk.py test_price_walk_harvest.py test_short_companions.py
test_ridge_data.py test_menu_data.py test_gap_up_data.py test_gap_walk_data.py test_family_relink.py
test_lagrange.py test_map_elites.py test_segments_data.py test_pantone_menu_data.py test_plateau_walk_data.py
test_price_walk_loops.py test_band_pieces_data.py test_record_glue_part2_data.py test_nine_symbols.py
test_sideways_5905_data.py test_long_paths_data.py test_other_spelling_data.py test_pantone_glue_data.py
test_every_hop_data.py test_band_data.py test_region_relink.py test_glue_5905_data.py test_harvest.py
test_empty_middle_data.py test_region_walk_data.py test_glue_data.py test_right_of_gap_data.py
test_third_hop_data.py test_record_glue_data.py test_sideways_data.py test_set_walk.py test_loop_first.py
test_band_walk_data.py test_price_walk_sideways.py test_gathered_corpus.py test_open_pairs.py
""".split()


def state() -> str:
    """A name for the files as they are now: the commit, what differs from it, and the files git does not know."""
    def git(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, check=True).stdout
    h = hashlib.sha256(git("rev-parse", "HEAD") + git("diff", "HEAD", "--binary"))
    for name in sorted(x for x in git("ls-files", "-o", "--exclude-standard", "-z").split(b"\0") if x):
        h.update(name + b"\0" + (ROOT / os.fsdecode(name)).read_bytes())
    return h.hexdigest()[:16]


def free_gb() -> float:
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemAvailable"):
                return int(line.split()[1]) / 1e6
    except OSError:  # not on Linux
        pass
    return float("inf")


def counts(text: str) -> dict:
    last = next((x for x in reversed(text.splitlines()) if re.search(r" in [\d.]+s", x)), "")
    return {k: int(m.group(1)) if (m := re.search(rf"(\d+) {k}", last)) else 0
            for k in ("passed", "skipped", "failed", "error")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("-j", type=int, default=min(4, os.cpu_count() or 1), help="files at a time")
    ap.add_argument("--out", type=Path, default=ROOT / "test_results")
    ap.add_argument("--again", action="store_true")
    ap.add_argument("--free", type=float, default=4.0, help="GB of memory to keep free before a file starts")
    ap.add_argument("files", nargs="*", help="test files (default: all of tests/)")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    now, table = state(), a.out / "results.jsonl"
    last = {}
    if table.exists():
        for line in table.read_text().splitlines():
            r = json.loads(line)
            last[r["file"]] = r
    files = sorted({Path(f).name for f in a.files} or {p.name for p in (ROOT / "tests").glob("test_*.py")})
    done = [] if a.again else [f for f in files if f in last and last[f]["state"] == now and last[f]["ok"]]
    order = {f: -last[f]["cpu"] if f in last else SLOWEST.index(f) - 1e6 if f in SLOWEST else 0 for f in files}
    todo = sorted((f for f in files if f not in done), key=lambda f: (order[f], f))
    if done:
        print(f"{len(done)} files passed before and nothing changed since", flush=True)
    start, running, rows = time.time(), {}, [last[f] for f in done]
    while todo or running:
        while todo and len(running) < a.j and (not running or free_gb() > a.free):
            f = todo.pop(0)
            log = open(a.out / f"{f[:-3]}.txt", "w")
            p = subprocess.Popen([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--durations=10",
                                  f"tests/{f}"], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            running[f] = (p, log, time.time())
        time.sleep(.2)
        for f, (p, log, t0) in list(running.items()):
            if hasattr(os, "wait4"):
                pid, status, used = os.wait4(p.pid, os.WNOHANG)
                if not pid:
                    continue
                p.returncode = os.waitstatus_to_exitcode(status)
                cpu, gb = used.ru_utime + used.ru_stime, used.ru_maxrss / (1e6 if sys.platform == "linux" else 1e9)
            elif p.poll() is None:
                continue
            else:
                cpu, gb = time.time() - t0, 0.0
            log.close()
            del running[f]
            text = (a.out / f"{f[:-3]}.txt").read_text(errors="replace")
            n = counts(text)
            # exit code 5: no test ran, which is fine when the whole file was skipped for a missing package
            ok = p.returncode == 0 or (p.returncode == 5 and n["skipped"] > 0)
            r = dict(file=f, state=now, ok=ok, code=p.returncode, **n, seconds=round(time.time() - t0, 1),
                     cpu=round(cpu, 1), gb=round(gb, 2))
            rows.append(r)
            with open(table, "a") as fh:
                fh.write(json.dumps(r) + "\n")
            print(f"{'ok ' if ok else 'BAD'} {f} {n['passed']} passed, {n['skipped']} skipped, {r['seconds']} s, "
                  f"{r['gb']} GB [{len(rows)}/{len(files)}]", flush=True)
            if not ok:
                print(text[-5000:], flush=True)
    bad = [r["file"] for r in rows if not r["ok"]]
    print(f"{sum(r['passed'] for r in rows)} passed, {sum(r['skipped'] for r in rows)} skipped in "
          f"{time.time() - start:.0f} s ({len(files)} files, {sum(r['cpu'] for r in rows):.0f} s of processor time)")
    print("failed: " + " ".join(bad) if bad else "every file passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
