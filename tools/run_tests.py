"""The whole test suite, each test file in a process of its own, several at a time.

    python tools/run_tests.py [-j 4] [--out DIR] [--again] [--free GB] [--all] [FILE ...]

One process a file keeps the memory of a big data test from adding up, and a new file waits while less than GB (4) of
memory is free.  The files that take longest start first, so that none of them is left to run alone at the end: their
times come from the last run in DIR, or from SLOWEST below.  DIR (default: test_results, which git ignores) gets the
output of each file and `results.jsonl`, a line a file: file, exit code, passed, skipped, failed, seconds, cpu, gb.
A file that passed in DIR is not run again while the repository's files, the Python and its packages are the same
(`--again` runs all of them), so a run that was stopped goes on.

The slow tests of finished work (WHEN_CHANGED below) are left out unless the files they check differ from origin/main,
in commits or in the working files.  `--all` runs them too, and so does naming one.

The exit code is 0 when every file passed.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLOWEST = """
test_record_range_data.py test_price_walk.py test_price_walk_harvest.py test_short_companions.py
test_ridge_data.py test_menu_data.py test_gap_up_data.py test_gap_walk_data.py test_family_relink.py
test_lagrange.py test_map_elites.py test_segments_data.py test_pantone_menu_data.py test_plateau_walk_data.py
test_price_walk_shed.py test_band_pieces_data.py test_record_glue_part2_data.py test_nine_symbols.py
test_sideways_5905_data.py test_long_paths_data.py test_other_spelling_data.py test_pantone_glue_data.py
test_every_hop_data.py test_band_data.py test_region_relink.py test_glue_5905_data.py test_harvest.py
test_empty_middle_data.py test_region_walk_data.py test_glue_data.py test_right_of_gap_data.py
test_third_hop_data.py test_record_glue_data.py test_sideways_data.py test_set_walk.py test_loop_first.py
test_band_walk_data.py test_price_walk_sideways.py test_gathered_corpus.py test_open_pairs.py
""".split()

# Slow tests of finished work or of techniques no longer used (Richard's choice, issue 373): about a quarter of the
# whole run.  Each runs only when something it checks has changed; a name that ends in / is a folder.
WHEN_CHANGED = {
    "tests/test_stage3.py": ["superperm/"],
    "tests/test_map_elites.py": ["experiments/map_elites/", "data/every_path/", "data/long_paths/"],
    "tests/test_short_companions.py": ["docs/n7_restrictions/"],
    "tests/test_long_companions.py": ["docs/n7_restrictions/"],
    "tests/test_open_pairs.py": ["experiments/open_pairs/", "data/open_pairs/", "docs/n7_restrictions/"],
    "tests/test_loop_first.py": ["experiments/loop_first/", "experiments/every_path/", "experiments/powers/",
                                 "data/loop_first/", "data/cross_finish/", "superperm/"],
    "tests/test_price_walk_shed.py": ["experiments/price_walk/", "experiments/region_control/",
                                      "experiments/region_walk/", "tests/test_price_walk_loops.py"],
}


def changed() -> set | None:
    """The files that differ from where this branch left origin/main, or None when git cannot tell."""
    def git(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, check=True, text=True).stdout
    try:
        base = git("merge-base", "HEAD", "origin/main").strip()
        names = git("diff", "--name-only", "--no-renames", "-z", base)
        names += git("ls-files", "-o", "--exclude-standard", "-z")
    except (OSError, subprocess.CalledProcessError):
        return None
    return {x for x in names.split("\0") if x}


def left_out(files: list, names: set | None) -> list:
    """The files of WHEN_CHANGED that need no run when `names` have changed."""
    if names is None:
        return []
    return [f for f in files if f in WHEN_CHANGED and not any(
        x == w or w.endswith("/") and x.startswith(w) for x in names for w in [f, *WHEN_CHANGED[f]])]


def state(out: Path) -> str:
    """A name for what a result depends on: the commit, what differs from it, the files git does not know (but not the
    results in `out`), and the Python with its packages (a missing one makes tests skip)."""
    def git(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, check=True).stdout
    h = hashlib.sha256(git("rev-parse", "HEAD") + git("diff", "HEAD", "--binary"))
    packages = {f"{d.metadata['Name']} {d.version}" for d in importlib.metadata.distributions()}
    h.update("\n".join([sys.version, *sorted(packages)]).encode())
    for name in sorted(x for x in git("ls-files", "-o", "--exclude-standard", "-z").split(b"\0") if x):
        path = ROOT / os.fsdecode(name)
        if out.resolve() not in path.resolve().parents:
            h.update(name + b"\0" + path.read_bytes())
    return h.hexdigest()[:16]


def cgroup_gb(top: Path = Path("/sys/fs/cgroup")) -> float:
    """What a container's own memory limit leaves, not counting files that are only cached."""
    for folder, limit, used, cached in ((top, "memory.max", "memory.current", "inactive_file"),
                                        (top / "memory", "memory.limit_in_bytes", "memory.usage_in_bytes",
                                         "total_inactive_file")):
        try:
            most, now = (folder / limit).read_text().strip(), int((folder / used).read_text())
            stat = dict(x.split() for x in (folder / "memory.stat").read_text().splitlines())
            if most != "max":
                return (int(most) - now + int(stat.get(cached, 0))) / 1e9
        except (OSError, ValueError):
            continue
    return float("inf")


def free_gb() -> float:
    """Memory that can still be used, or infinity on a system this does not know."""
    if sys.platform == "win32":
        import ctypes

        class Status(ctypes.Structure):  # MEMORYSTATUSEX
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (k, ctypes.c_ulonglong) for k in ("total", "free", "total_page", "free_page", "total_virtual",
                                                  "free_virtual", "free_extended")]
        s = Status(length=ctypes.sizeof(Status))
        return s.free / 1e9 if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)) else float("inf")
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemAvailable"):
                return min(int(line.split()[1]) / 1e6, cgroup_gb())
    except OSError:
        pass
    return float("inf")


def name_of(f: str) -> str:
    """A test file as it is listed: its path from the top of the repository.  A bare name is a file of tests/."""
    p = Path(f)
    p = p.resolve() if p.exists() else ROOT / (p if len(p.parts) > 1 else Path("tests") / p)
    if not p.is_file():
        raise SystemExit(f"no such test file: {f}")
    return p.relative_to(ROOT).as_posix()


def workers(text: str) -> int:
    if int(text) < 1:
        raise argparse.ArgumentTypeError("at least 1")
    return int(text)


def log_of(out: Path, f: str) -> Path:
    return out / (f.removeprefix("tests/").removesuffix(".py").replace("/", "_") + ".txt")


def launch(cmd: list, log) -> subprocess.Popen:
    """A group of its own on Linux and macOS, so that `stop` also reaches what a test has started."""
    return subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, start_new_session=os.name == "posix")


def signal_all(p: subprocess.Popen, sig: str) -> None:
    if os.name == "posix":
        try:
            os.killpg(p.pid, getattr(signal, sig))
        except ProcessLookupError:
            pass
    else:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)


def stop(running: dict) -> None:
    for p, _, _ in running.values():
        if p.returncode is None:
            signal_all(p, "SIGTERM")
    for p, log, _ in running.values():
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            signal_all(p, "SIGKILL")
            p.wait()
        log.close()


def counts(text: str) -> dict:
    last = next((x for x in reversed(text.splitlines()) if re.search(r" in [\d.]+s", x)), "")
    return {k: int(m.group(1)) if (m := re.search(rf"(\d+) {k}", last)) else 0
            for k in ("passed", "skipped", "failed", "error")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("-j", type=workers, default=min(4, os.cpu_count() or 1), help="files at a time")
    ap.add_argument("--out", type=Path, default=ROOT / "test_results")
    ap.add_argument("--again", action="store_true")
    ap.add_argument("--all", action="store_true", help="also the slow tests of finished work (WHEN_CHANGED)")
    ap.add_argument("--free", type=float, default=4.0, help="GB of memory to keep free before a file starts")
    ap.add_argument("files", nargs="*", help="test files (default: all)")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    now, table = state(a.out), a.out / "results.jsonl"
    last = {}
    if table.exists():
        for line in table.read_text().splitlines():
            r = json.loads(line)
            last[r["file"]] = r
    files = sorted({name_of(f) for f in a.files} or {p.relative_to(ROOT).as_posix() for p in
                    [*(ROOT / "tests").glob("test_*.py"), *(ROOT / "experiments").rglob("test_*.py")]})
    slowest = {f"tests/{f}": i for i, f in enumerate(SLOWEST)}
    skip = [] if a.all or a.files else left_out(files, changed())
    files = [f for f in files if f not in skip]
    if skip:
        print(f"left out, nothing they check has changed (--all runs them): {' '.join(skip)}", flush=True)
    done = [] if a.again else [f for f in files if f in last and last[f]["state"] == now and last[f]["ok"]]
    order = {f: -last[f]["cpu"] if f in last else slowest[f] - 1e6 if f in slowest else 0 for f in files}
    todo = sorted((f for f in files if f not in done), key=lambda f: (order[f], f))
    if done:
        print(f"{len(done)} files passed before and nothing changed since", flush=True)
    start, running, rows = time.time(), {}, [last[f] for f in done]
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        while todo or running:
            while todo and len(running) < a.j and (not running or free_gb() > a.free):
                f = todo.pop(0)
                log = open(log_of(a.out, f), "w")
                p = launch([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--durations=10", f], log)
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
                text = log_of(a.out, f).read_text(errors="replace")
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
    finally:
        stop(running)  # some are left only when this was stopped
    bad = [r["file"] for r in rows if not r["ok"]]
    print(f"{sum(r['passed'] for r in rows)} passed, {sum(r['skipped'] for r in rows)} skipped in "
          f"{time.time() - start:.0f} s ({len(files)} files, {sum(r['cpu'] for r in rows):.0f} s of processor time)")
    print("failed: " + " ".join(bad) if bad else "every file passed" + (f"; {len(skip)} left out" if skip else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
