"""Share one PC's processor between Claude, Codex and anything else that runs long jobs.

    python tools/pcshare.py status
    python tools/pcshare.py run --owner codex --threads 12 --name peaks -- peaks.exe 12
    python tools/pcshare.py claim --owner codex --threads 12 --name peaks --pid 1234
    python tools/pcshare.py stop ID          ask the job's own wrapper to end it
    python tools/pcshare.py limit 8          threads for all jobs together
    python tools/pcshare.py limit 4 --owner codex    threads for one owner's jobs together
    python tools/pcshare.py gpu off          start no more GPU jobs until `gpu on`
    python tools/pcshare.py at 08:30 6 --days weekdays     change a limit at that time (--owner too)
    python tools/pcshare.py forget 2         remove timed change 2

All jobs together stay inside one limit (12 threads unless changed). `run` confines
the command and its children to a set of processors, so a program cannot exceed its
share by starting more threads. When one owner is alone it can use the whole limit.
When several have jobs they get equal shares, and running jobs are squeezed or widened
within a few seconds. Nothing is killed to make room. An owner is any name: each model
uses its own. `claim` only records a job that was started without the wrapper, and its
threads are taken off the limit.

Limits can be changed at any time and reach running jobs within a few seconds. At a
limit of 0 no new job starts, and running jobs drop to one processor each. A limit set by
hand holds until the next timed change. pcshare_window.py shows and changes all of this.

The GPU is not divided. Give a job that uses it `--gpu` (for `run` or `claim`). One such
job runs at a time, the others wait without using threads, and owners take turns. Jobs
without `--gpu` do not see the GPU through CUDA.

State is one JSON file in PCSHARE_DIR (default: D:/Projects/.pcshare on Windows,
~/.pcshare elsewhere). Python 3.10+, standard library only.
"""
import argparse
import contextlib
import datetime as dt
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

WINDOWS = os.name == "nt"
HOME = Path(os.environ.get("PCSHARE_DIR") or ("D:/Projects/.pcshare" if WINDOWS else Path.home() / ".pcshare"))
DEFAULT_LIMIT = 12
DAYS = {"every day": range(7), "weekdays": range(5), "weekends": range(5, 7),
        **{name: [i] for i, name in enumerate(("mon", "tue", "wed", "thu", "fri", "sat", "sun"))}}
POLL = float(os.environ.get("PCSHARE_POLL", 3))

if WINDOWS:
    import ctypes
    import msvcrt
    from ctypes import wintypes as wt

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = k32.CreateJobObjectW.restype = wt.HANDLE
    k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wt.LPCWSTR]
    k32.CloseHandle.argtypes = [wt.HANDLE]
    k32.GetProcessTimes.argtypes = [wt.HANDLE] + [ctypes.POINTER(wt.FILETIME)] * 4
    k32.GetExitCodeProcess.argtypes = [wt.HANDLE, ctypes.POINTER(wt.DWORD)]
    k32.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
    k32.SetInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD]
    k32.TerminateJobObject.argtypes = [wt.HANDLE, wt.UINT]

    class BasicLimits(ctypes.Structure):
        _fields_ = [("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64), ("flags", wt.DWORD),
                    ("min_set", ctypes.c_size_t), ("max_set", ctypes.c_size_t), ("processes", wt.DWORD),
                    ("affinity", ctypes.c_size_t), ("priority", wt.DWORD), ("scheduling", wt.DWORD)]

    class Limits(ctypes.Structure):
        _fields_ = [("basic", BasicLimits), ("io", ctypes.c_uint64 * 6), ("memory", ctypes.c_size_t * 4)]


def started(pid):
    """A value that changes if the process id is reused. None if it is not running."""
    if WINDOWS:
        handle = k32.OpenProcess(0x1000, False, pid)  # query limited information
        if not handle:
            return None
        try:
            code, times = wt.DWORD(), [wt.FILETIME() for _ in range(4)]
            if not k32.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != 259:
                return None
            k32.GetProcessTimes(handle, *map(ctypes.byref, times))
            return times[0].dwHighDateTime << 32 | times[0].dwLowDateTime
        finally:
            k32.CloseHandle(handle)
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    except (OSError, IndexError):
        return None
    return None if fields[0] == "Z" else int(fields[19])


def last_due(rule, now):
    """The latest moment up to now when this timed change was due."""
    hour, minute = map(int, rule["time"].split(":"))
    for back in range(8):
        due = (now - dt.timedelta(days=back)).replace(hour=hour, minute=minute, second=0, microsecond=0)
        if due <= now and due.weekday() in DAYS[rule["days"]]:
            return due


def next_due(rule, now):
    hour, minute = map(int, rule["time"].split(":"))
    for ahead in range(8):
        due = (now + dt.timedelta(days=ahead)).replace(hour=hour, minute=minute, second=0, microsecond=0)
        if due > now and due.weekday() in DAYS[rule["days"]]:
            return due


def set_limit(data, threads, owner=None):
    if owner:
        data["caps"][owner] = threads
    else:
        data["limit"] = threads


def apply_schedule(data, now):
    """Make the timed changes that fell due since the last look, in order. Nothing needs to run in between."""
    seen = dt.datetime.fromisoformat(data["seen"])
    due = sorted((last_due(rule, now), rule["id"]) for rule in data["schedule"])
    for moment, i in due:
        if moment > seen:
            rule = next(x for x in data["schedule"] if x["id"] == i)
            set_limit(data, rule["threads"], rule["owner"])
    data["seen"] = now.isoformat()


def add_rule(data, time_text, days, threads, owner=None):
    moment = dt.datetime.strptime(time_text.strip(), "%H:%M")  # ValueError if it is not a time
    i = max((x["id"] for x in data["schedule"]), default=0) + 1
    data["schedule"].append({"id": i, "time": f"{moment:%H:%M}", "days": days, "threads": threads,
                             "owner": owner.lower() if owner else None})


@contextlib.contextmanager
def state():
    """The shared state, read and written under an exclusive lock."""
    HOME.mkdir(parents=True, exist_ok=True)
    with open(HOME / "lock", "a+b") as lock:
        while True:
            try:
                if WINDOWS:
                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                time.sleep(0.05)
        try:
            path = HOME / "state.json"
            data = json.loads(path.read_text()) if path.exists() else {"limit": DEFAULT_LIMIT, "next": 1, "jobs": []}
            now = dt.datetime.now()
            for key, value in {"caps": {}, "gpu_on": True, "gpu_last": None, "schedule": [],
                               "seen": now.isoformat()}.items():
                data.setdefault(key, value)
            apply_schedule(data, now)
            data["jobs"] = [j for j in data["jobs"] if started(j["pid"]) == j["started"]]  # drop ended jobs
            yield data
            temporary = HOME / "state.tmp"
            temporary.write_text(json.dumps(data, indent=1))
            for attempt in range(20):
                try:
                    os.replace(temporary, path)
                    break
                except PermissionError:  # Windows: a virus scanner may hold the file for a moment
                    if attempt == 19:
                        raise
                    time.sleep(0.05)
        finally:
            if WINDOWS:
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def split(total, wants):
    """Share total among the wants one at a time, so no one gets more than it wants."""
    shares = [0] * len(wants)
    while total > 0 and any(s < w for s, w in zip(shares, wants)):
        for i, want in enumerate(wants):
            if total > 0 and shares[i] < want:
                shares[i] += 1
                total -= 1
    return shares


def processors():
    """CPU IDs available to this wrapper, including non-contiguous Linux sets."""
    return sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else list(range(os.cpu_count() or 1))


def next_on_gpu(data):
    """The id of the waiting GPU job that may start now, or None."""
    jobs = [j for j in data["jobs"] if j["gpu"]]
    if any(j["running"] for j in jobs) or not data["gpu_on"]:
        return None
    waiting = [j for j in jobs if not j.get("stop") and
               data["caps"].get(j["owner"], data["limit"]) >
               sum(c["threads"] for c in data["jobs"] if c["claimed"] and c["owner"] == j["owner"])]
    if not waiting:
        return None
    # The owner who had the last turn goes behind the others. Otherwise the oldest job is first.
    return min(waiting, key=lambda j: (j["owner"] == data["gpu_last"], j["id"]))["id"]


def allocate(data, processors):
    """Processors for each job id. Claimed jobs keep their threads, the rest share by owner."""
    turn = next_on_gpu(data)
    # Jobs that wait for the GPU take no threads from the others.
    jobs = [j for j in data["jobs"] if not j["gpu"] or j["running"] or j["id"] == turn]
    limit, caps = data["limit"], data["caps"]
    ids = list(range(processors)) if isinstance(processors, int) else list(processors)
    fixed = sum(j["threads"] for j in jobs if j["claimed"])
    managed = [j for j in jobs if not j["claimed"]]
    owners = sorted({j["owner"] for j in managed})
    left = max(0, min(limit, len(ids)) - fixed)
    outside = [sum(j["threads"] for j in jobs if j["claimed"] and j["owner"] == o) for o in owners]
    wants = [min(sum(j["threads"] for j in managed if j["owner"] == o),
                 max(0, caps.get(o, limit) - outside[i])) for i, o in enumerate(owners)]
    byowner = [0] * len(owners)
    for _ in range(left):
        eligible = [i for i, want in enumerate(wants) if byowner[i] < want]
        if not eligible:
            break
        i = min(eligible, key=lambda i: outside[i] + byowner[i])
        byowner[i] += 1
    free = sorted(ids, key=lambda c: (c % 2, -c))
    result = {j["id"]: [] for j in data["jobs"] if not j["claimed"]}
    for owner, share in zip(owners, byowner):
        mine = [j for j in managed if j["owner"] == owner]
        for job, n in zip(mine, split(share, [j["threads"] for j in mine])):
            result[job["id"]], free = sorted(free[:n]), free[n:]
    # A running job cannot be frozen. Share an assigned CPU if its share
    # shrinks to zero, instead of leaving it on a CPU outside the new budget.
    shared = next((mask[0] for mask in result.values() if mask), None)
    if shared is not None:
        for job in managed:
            if job["running"] and not result[job["id"]]:
                result[job["id"]] = [shared]
    return result


def supervise(command, fd):
    """Linux session leader. Keep the command's group ID reserved until cleanup."""
    import select
    child = subprocess.Popen(command, preexec_fn=os.setpgrp)
    try:
        # The pipe has one writer, held only by the wrapper. EOF also covers
        # a wrapper killed without running its finally block.
        while not os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT):
            if select.select([fd], [], [], 0.1)[0]:
                break
    finally:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(child.pid, signal.SIGKILL)
        child.wait()
        os.close(fd)
    return child.returncode


class Confined:
    """A child process tree that can be moved to other processors while it runs."""

    def __init__(self, command, cpus, gpu=False):
        env = dict(os.environ) if gpu else {**os.environ, "CUDA_VISIBLE_DEVICES": "-1"}
        if WINDOWS:
            self.job = k32.CreateJobObjectW(None, None)
            if not self.job:
                raise ctypes.WinError(ctypes.get_last_error())
            self.place(cpus)
            # Join the job first. The child then inherits it from its first instruction.
            # A venv's python.exe starts a second process, so use the real interpreter.
            python = getattr(sys, "_base_executable", None) or sys.executable
            launcher = [python, os.path.abspath(__file__), "_enter", *command]
            self.process = subprocess.Popen(launcher, stdin=subprocess.PIPE, env=env)
            if not k32.AssignProcessToJobObject(self.job, int(self.process._handle)):
                error = ctypes.WinError(ctypes.get_last_error())
                self.process.kill()
                raise error
            self.process.stdin.write(b"go\n")
            self.process.stdin.close()
        else:
            def prepare():
                os.setsid()
                os.nice(10)
                os.sched_setaffinity(0, cpus)
            reader, self.writer = os.pipe()
            try:
                self.process = subprocess.Popen(
                    [sys.executable, os.path.abspath(__file__), "_supervise", str(reader), *command],
                    pass_fds=(reader,), preexec_fn=prepare, env=env)
            except BaseException:
                os.close(self.writer)
                raise
            finally:
                os.close(reader)

    def place(self, cpus):
        if WINDOWS:
            limits = Limits()
            # Affinity, priority class, and end the job if the wrapper disappears.
            limits.basic.flags = 0x10 | 0x20 | 0x2000
            limits.basic.affinity = sum(1 << c for c in cpus)
            limits.basic.priority = 0x4000  # below normal
            if not k32.SetInformationJobObject(self.job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
                raise ctypes.WinError(ctypes.get_last_error())
            return
        for entry in Path("/proc").iterdir():  # every thread of the session
            if entry.name.isdigit():
                with contextlib.suppress(OSError, IndexError):
                    if int((entry / "stat").read_text().rsplit(")", 1)[1].split()[3]) == self.process.pid:
                        for task in (entry / "task").iterdir():
                            os.sched_setaffinity(int(task.name), cpus)

    def end(self):
        if WINDOWS:
            k32.TerminateJobObject(self.job, 1)
        else:
            os.close(self.writer)
        self.process.wait()


def add(data, owner, threads, name, pid, claimed, gpu):
    start = started(pid)
    if start is None:
        sys.exit(f"process {pid} is not running")
    job = {"id": data["next"], "owner": owner.lower(), "threads": threads, "name": name, "pid": pid,
           "started": start, "claimed": claimed, "gpu": gpu, "running": claimed, "since": time.strftime("%Y-%m-%d %H:%M"), "stop": False}
    data["next"] += 1
    data["jobs"].append(job)
    return job["id"]


def run(args):
    if not args.command:
        sys.exit("no command")
    with state() as data:
        me = add(data, args.owner, args.threads, args.name, os.getpid(), False, args.gpu)
    child, current, told = None, None, False
    try:
        while True:
            with state() as data:
                job = next(j for j in data["jobs"] if j["id"] == me)
                cpus, stop = allocate(data, processors())[me], job["stop"]
                if cpus and not stop and not job["running"]:
                    job["running"] = True
                    if args.gpu:
                        data["gpu_last"] = job["owner"]
            if stop:
                print(f"pcshare: job {me} was asked to stop", flush=True)
                return 1
            if child is None:
                if cpus:
                    child = Confined(args.command, cpus, args.gpu)
                    print(f"pcshare: job {me} started on {len(cpus)} of {args.threads} threads", flush=True)
                elif not told:
                    print(f"pcshare: job {me} is waiting for {'the GPU or ' if args.gpu else ''}a free thread", flush=True)
                    told = True
            elif cpus != current:
                # A running job is never frozen: at a limit of zero it keeps one processor until stopped.
                child.place(cpus or current[:1])
                print(f"pcshare: job {me} now has {len(cpus) or 1} threads", flush=True)
            current = cpus or (current or [])[:1]
            if child is None:
                time.sleep(POLL)
                continue
            with contextlib.suppress(subprocess.TimeoutExpired):
                return child.process.wait(POLL)
    finally:
        if child is not None:
            child.end()
        with state() as data:
            data["jobs"] = [j for j in data["jobs"] if j["id"] != me]


def situation(job, shares):
    if job["claimed"]:
        return "outside the wrapper"
    return f"has {len(shares[job['id']]) or 1}" if job["running"] else "waiting"


def status():
    with state() as data:
        shares = allocate(data, processors())
        caps = "".join(f", {o} at most {n}" for o, n in sorted(data["caps"].items()))
        print(f"limit {data['limit']} of {len(processors())} threads{caps}, {len(data['jobs'])} jobs, "
              f"GPU jobs {'on' if data['gpu_on'] else 'off'}")
        for j in data["jobs"]:
            got = situation(j, shares) + (", GPU" if j["gpu"] else "")
            print(f"  {j['id']}: {j['owner']} {j['name']}, asked {j['threads']}, {got}, pid {j['pid']}, since {j['since']}"
                  + (", stopping" if j["stop"] else ""))
        for x in data["schedule"]:
            print(f"  timed change {x['id']}: {x['time']} {x['days']}, {x['owner'] or 'all jobs'} to {x['threads']}")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not WINDOWS and argv[:1] == ["_supervise"]:
        return supervise(argv[2:], int(argv[1]))
    if argv[:1] == ["_enter"]:       # internal: wait until the parent has put us in the job
        sys.stdin.readline()
        return subprocess.call(argv[1:], stdin=subprocess.DEVNULL)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("status")
    for name in ("run", "claim"):
        p = actions.add_parser(name)
        p.add_argument("--owner", required=True)
        p.add_argument("--threads", required=True, type=int)
        p.add_argument("--name", required=True)
        p.add_argument("--gpu", action="store_true")
        if name == "claim":
            p.add_argument("--pid", required=True, type=int)
    actions.add_parser("stop").add_argument("id", type=int)
    p = actions.add_parser("limit")
    p.add_argument("threads", type=int)
    p.add_argument("--owner")
    p = actions.add_parser("at")
    p.add_argument("time")
    p.add_argument("threads", type=int)
    p.add_argument("--days", choices=DAYS, default="every day")
    p.add_argument("--owner")
    actions.add_parser("forget").add_argument("id", type=int)
    actions.add_parser("gpu").add_argument("switch", choices=("on", "off"))
    command = []
    if argv[:1] == ["run"] and "--" in argv:
        cut = argv.index("--")
        argv, command = argv[:cut], argv[cut+1:]
    args = parser.parse_args(argv)
    if args.action in ("run", "claim") and args.threads < 1 or args.action in ("limit", "at") and args.threads < 0:
        parser.error("not a valid number of threads")
    if args.action == "run":
        args.command = command
        return run(args)
    if args.action == "claim":
        with state() as data:
            print("job", add(data, args.owner, args.threads, args.name, args.pid, True, args.gpu))
    elif args.action == "stop":
        with state() as data:
            job = next((j for j in data["jobs"] if j["id"] == args.id), None)
            if job is None:
                sys.exit("no such job")
            if job["claimed"]:
                sys.exit("this job runs outside the wrapper. Ask its owner to stop it")
            job["stop"] = True
    elif args.action == "limit":
        with state() as data:
            set_limit(data, args.threads, args.owner and args.owner.lower())
    elif args.action == "at":
        try:
            with state() as data:
                add_rule(data, args.time, args.days, args.threads, args.owner)
        except ValueError:
            parser.error("give the time as HH:MM")
    elif args.action == "forget":
        with state() as data:
            data["schedule"] = [x for x in data["schedule"] if x["id"] != args.id]
    elif args.action == "gpu":
        with state() as data:
            data["gpu_on"] = args.switch == "on"
    if args.action != "claim":
        status()
    return 0


if __name__ == "__main__":
    sys.exit(main())
