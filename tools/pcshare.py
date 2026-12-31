"""Share one PC's processor between Claude, Codex and anything else that runs long jobs.

    python tools/pcshare.py status
    python tools/pcshare.py run --owner codex --threads 12 --name peaks -- peaks.exe 12
    python tools/pcshare.py claim --owner codex --threads 12 --name peaks --pid 1234
    python tools/pcshare.py pause ID         save and pause, or freeze an ordinary job
    python tools/pcshare.py resume ID        resume a paused job or release its hold
    python tools/pcshare.py stop ID          ask the job's own wrapper to end it
    python tools/pcshare.py restart prepare  block starts and drain managed jobs
    python tools/pcshare.py restart clear    release only the PC Share restart hold
    python tools/pcshare.py blocked --owner codex --name peaks    exit code 4 if it may not start now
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

Give `run --checkpoint` to a command that can save its work and continue later. To pause
it, stop it or prepare a restart, the wrapper creates the file named in the environment
variable PCSHARE_REQUEST. The command saves, ends with exit code 0, and goes on from there
when it is started again. A pause freezes any other job in memory, and a restart ends it.
A checkpoint job that was stopped, or ended without saving, leaves a hold. `run` refuses
to start it again until `resume ID`.

A process identity that cannot be queried is shown as unverified, not ended.
Its registration stays in the state and blocks a duplicate owner/name,
a new GPU turn (if applicable), and restart readiness. A protected, reused PID can therefore
keep an old entry until a reliable query confirms absence or a different
creation time. Do not remove it merely because access was denied. This is
not a substitute for checking from a host that can see the real processes.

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
import threading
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


class ProcessIdentityUnknown(Exception):
    """A process may exist, but we cannot establish its identity."""


def started(pid):
    """Creation identity, None for an absent/ended process, or raise if unverified."""
    if WINDOWS:
        handle = k32.OpenProcess(0x1000, False, pid)  # query limited information
        if not handle:
            error = ctypes.get_last_error()
            if error == 87:  # ERROR_INVALID_PARAMETER: no such PID
                return None
            raise ProcessIdentityUnknown(f"OpenProcess error {error}")
        try:
            code, times = wt.DWORD(), [wt.FILETIME() for _ in range(4)]
            if not k32.GetExitCodeProcess(handle, ctypes.byref(code)):
                raise ProcessIdentityUnknown(f"GetExitCodeProcess error {ctypes.get_last_error()}")
            if code.value != 259:
                return None
            if not k32.GetProcessTimes(handle, *map(ctypes.byref, times)):
                raise ProcessIdentityUnknown(f"GetProcessTimes error {ctypes.get_last_error()}")
            return times[0].dwHighDateTime << 32 | times[0].dwLowDateTime
        finally:
            k32.CloseHandle(handle)
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return None if fields[0] == "Z" else int(fields[19])
    except (FileNotFoundError, ProcessLookupError):
        return None
    except (OSError, IndexError, ValueError) as exc:
        raise ProcessIdentityUnknown(str(exc)) from exc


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
                               "restart": False, "holds": [], "seen": now.isoformat()}.items():
                data.setdefault(key, value)
            apply_schedule(data, now)
            live = []
            for job in data["jobs"]:
                try:
                    identity = started(job["pid"])
                except ProcessIdentityUnknown as exc:
                    # Access denied is not proof of death or of matching identity. Keep the
                    # old registration and reservations until a reliable query settles it.
                    job["identity_error"] = str(exc)
                    live.append(job)
                    continue
                if identity == job["started"]:
                    job.pop("identity_error", None)
                    live.append(job)
                elif job.get("checkpoint") and (job.get("running") or job.get("pause")):
                    remember(data, job, "Interrupted" if job.get("running") else "Paused")
            data["jobs"] = live
            yield data
            temporary = HOME / "state.tmp"
            with temporary.open("w") as stream:
                json.dump(data, stream, indent=1)
                stream.flush()
                os.fsync(stream.fileno())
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


def eligible(data, job):
    return not (data.get("restart") or job.get("pause") or job.get("paused")
                or job.get("stop") or job.get("drain") or job.get("identity_error"))


def remember(data, job, reason):
    """Only save identities and a log reference. Never persist an executable command."""
    holds = data.setdefault("holds", [])
    holds[:] = [h for h in holds if h["id"] != job["id"]]
    holds.append({**{k: job[k] for k in ("id", "owner", "name", "gpu", "since", "threads")},
                  "console": job.get("console"), "reason": reason})


def blocked(data, owner, name):
    """Why a job of this name may not start now, or an empty string."""
    if data.get("restart"):
        return "system restart hold"
    for h in data.get("holds", []):
        if (h["owner"], h["name"]) == (owner.lower(), name):
            return f"{h['reason']} (job {h['id']})"
    for j in data["jobs"]:  # a second copy could bypass a pause, stop or unverified job
        if (j["owner"], j["name"]) == (owner.lower(), name) and any(
                j.get(k) for k in ("pause", "paused", "stop", "drain", "identity_error")):
            return f"{job_label(j)} (job {j['id']})"
    return ""


def request(data, job_id, action):
    job = next((j for j in data["jobs"] if j["id"] == job_id), None)
    if job is None:
        for h in data.get("holds", []):
            if h["id"] == job_id and action == "resume" and not data.get("restart"):
                data["holds"].remove(h)
                return
        raise ValueError("Job has ended or is on restart hold. Refresh the list.")
    if job["claimed"]:
        raise ValueError("This job runs outside PC Share. Ask its owner to stop it.")
    if job.get("drain") or job.get("stop"):
        raise ValueError("Already stopping")
    if action == "stop":
        job["stop"] = True
    elif action == "pause":
        if not job.get("console"):
            raise ValueError("This older wrapper cannot pause. Use its own controls.")
        job["pause"] = True
    elif action == "resume":
        if data.get("restart") or not job.get("paused"):
            raise ValueError("Wait for the pause to finish and clear any restart hold.")
        job["pause"] = False
    else:
        raise ValueError("Unknown job action")
    job.pop("problem", None)


def restart(data, prepare, stop_ordinary=False):
    """A persistent gate, independent of the thread limits and the GPU switch."""
    if not prepare:
        if any(j.get("drain") or j.get("stop") for j in data["jobs"]):
            raise ValueError("Wait for the jobs to finish stopping.")
        data["restart"] = False
        return
    managed = [j for j in data["jobs"] if not j["claimed"]]
    if not stop_ordinary and any(j["running"] and not j.get("checkpoint") for j in managed):
        raise ValueError("Ordinary jobs may lose unsaved work. Stop them first or confirm --stop-ordinary.")
    data["restart"] = True
    for job in managed:
        if job.get("console"):
            job["drain"] = True
        else:  # old wrapper, no checkpoint protocol
            job["stop"] = True


def job_label(job):
    if job.get("reason"):
        return job["reason"]
    if job.get("identity_error"):
        return "Process identity unverified · " + job["identity_error"]
    if job["claimed"]:
        return "External · owner controls"
    if job.get("problem"):
        return job["problem"]
    if job.get("stop") or job.get("drain"):
        return "Saving and stopping" if job.get("checkpoint") and job["running"] else "Stopping"
    if job.get("paused"):
        return "Paused · GPU reserved" if job["gpu"] and job["running"] else "Paused"
    if job.get("pause"):
        return "Saving" if job.get("checkpoint") else "Pausing"
    return "Running" if job["running"] else "Waiting for GPU" if job["gpu"] else "Waiting for threads"


def restart_label(data):
    if not data.get("restart"):
        return "Normal scheduling"
    if data["jobs"]:
        external = sum(j["claimed"] for j in data["jobs"])
        unknown = sum(bool(j.get("identity_error")) for j in data["jobs"])
        note = f" · {external} external, stop separately" if external else ""
        if unknown:
            note += f" · {unknown} process {'identity' if unknown == 1 else 'identities'} unverified"
        return f"Preparing for restart · {len(data['jobs'])} remaining{note}"
    if any(h["reason"] in ("Save failed", "Interrupted") for h in data["holds"]):
        return "Jobs stopped · check interrupted jobs before restarting"
    return "Ready for restart · new jobs blocked"


def console_file(job):
    return HOME / "console" / (str(int(job["console"])) + ".log")


class Output:
    """Mirror output to the caller and a bounded log for the manager."""
    def __init__(self, job):
        self.lock = threading.Lock()
        self.path = console_file(job)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, chunk):
        with self.lock, contextlib.suppress(OSError):
            with self.path.open("ab") as f:
                if f.tell() >= 1024 * 1024:
                    f.truncate(0)
                f.write(chunk)

    def tell(self, text):
        self.append((text + "\n").encode())
        with contextlib.suppress(OSError):
            print(text, flush=True)

    def copy(self, pipe, dest):
        with pipe:
            while chunk := pipe.read1(8192):
                self.append(chunk)
                if dest is not None:
                    try:
                        dest.buffer.write(chunk)
                        dest.buffer.flush()
                    except (OSError, AttributeError):
                        dest = None


def next_on_gpu(data):
    """The id of the waiting GPU job that may start now, or None."""
    jobs = [j for j in data["jobs"] if j["gpu"]]
    if any(j["running"] or j.get("identity_error") for j in jobs) or not data["gpu_on"]:
        return None
    waiting = [j for j in jobs if eligible(data, j) and
               data["caps"].get(j["owner"], data["limit"]) >
               sum(c["threads"] for c in data["jobs"] if c["claimed"] and c["owner"] == j["owner"])]
    if not waiting:
        return None
    # The owner who had the last turn goes behind the others. Otherwise the oldest job is first.
    return min(waiting, key=lambda j: (j["owner"] == data["gpu_last"], j["id"]))["id"]


def allocate(data, processors):
    """Processors for each job id. Claimed jobs keep their threads, the rest share by owner."""
    turn = next_on_gpu(data)
    # Jobs that are paused or wait for the GPU take no threads from the others.
    jobs = [j for j in data["jobs"] if j["claimed"] or
            (j["running"] and (not j.get("paused") or not j.get("pause"))) or
            (not j["running"] and eligible(data, j) and (not j["gpu"] or j["id"] == turn))]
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
        eager = [i for i, want in enumerate(wants) if byowner[i] < want]
        if not eager:
            break
        i = min(eager, key=lambda i: outside[i] + byowner[i])
        byowner[i] += 1
    # One thread per physical core first (siblings are numbered in pairs), from the last core down.
    free = sorted(ids, key=lambda c: (c % 2, -c))
    result = {j["id"]: [] for j in data["jobs"] if not j["claimed"]}
    for owner, share in zip(owners, byowner):
        mine = [j for j in managed if j["owner"] == owner]
        for job, n in zip(mine, split(share, [j["threads"] for j in mine])):
            result[job["id"]], free = sorted(free[:n]), free[n:]
    # Only a pause freezes a running job. If its share shrinks to zero it shares an
    # assigned CPU, instead of staying on a CPU outside the new budget.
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
        # The pipe has one writer, held only by the wrapper. A byte pauses or resumes the
        # command. EOF ends it, also when the wrapper was killed without its finally block.
        while not os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT):
            if select.select([fd], [], [], 0.1)[0]:
                order = os.read(fd, 1)
                if not order:
                    break
                os.killpg(child.pid, signal.SIGSTOP if order == b"p" else signal.SIGCONT)
    finally:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(child.pid, signal.SIGKILL)
        child.wait()
        os.close(fd)
    return child.returncode


class Confined:
    """A child process tree that can be moved to other processors while it runs."""

    def __init__(self, command, cpus, gpu, output, control):
        env = dict(os.environ) if gpu else {**os.environ, "CUDA_VISIBLE_DEVICES": "-1"}
        env.pop("PCSHARE_REQUEST", None)
        if control:
            env["PCSHARE_REQUEST"] = str(control.resolve())
        capture = dict(stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        if WINDOWS:
            self.job = k32.CreateJobObjectW(None, None)
            if not self.job:
                raise ctypes.WinError(ctypes.get_last_error())
            self.place(cpus)
            # Join the job first. The child then inherits it from its first instruction.
            # A venv's python.exe starts a second process, so use the real interpreter.
            python = getattr(sys, "_base_executable", None) or sys.executable
            launcher = [python, os.path.abspath(__file__), "_enter", *command]
            self.process = subprocess.Popen(launcher, stdin=subprocess.PIPE, **capture)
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
                    pass_fds=(reader,), preexec_fn=prepare, **capture)
            except BaseException:
                os.close(self.writer)
                raise
            finally:
                os.close(reader)
        self.pumps = []
        for pipe, dest in ((self.process.stdout, sys.stdout), (self.process.stderr, sys.stderr)):
            thread = threading.Thread(target=output.copy, args=(pipe, dest), daemon=True)
            thread.start()
            self.pumps.append(thread)

    def freeze(self, pause):
        # Only the private job object created by this wrapper. Never target a PID by name.
        if WINDOWS:
            # JobObjectFreezeInformation, FreezeOperation flag and BOOLEAN Freeze.
            info = (wt.DWORD * 4)(1, int(pause), 0, 0)
            if not k32.SetInformationJobObject(self.job, 18, ctypes.byref(info), ctypes.sizeof(info)):
                raise ctypes.WinError(ctypes.get_last_error())
        else:
            os.write(self.writer, b"p" if pause else b"r")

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
        """End what is left of the tree and collect its last output."""
        if WINDOWS:
            k32.TerminateJobObject(self.job, 1)
            k32.CloseHandle(self.job)
        else:
            os.close(self.writer)
        self.process.wait()
        for thread in self.pumps:
            thread.join(timeout=2)


def add(data, owner, threads, name, pid, claimed, gpu):
    try:
        start = started(pid)
    except ProcessIdentityUnknown as exc:
        sys.exit(f"cannot verify process {pid}: {exc}")
    if start is None:
        sys.exit(f"process {pid} is not running")
    job = {"id": data["next"], "owner": owner.lower(), "threads": threads, "name": name, "pid": pid,
           "started": start, "claimed": claimed, "gpu": gpu, "running": claimed, "since": time.strftime("%Y-%m-%d %H:%M"), "stop": False}
    data["next"] += 1
    data["jobs"].append(job)
    return job["id"]


def own(data, job):
    """This wrapper's entry. Put it back if someone dropped it who cannot see our process,
    for example `status` from inside a sandbox. Without an entry the job would end."""
    found = next((j for j in data["jobs"] if j["id"] == job["id"]), None)
    if found is None:
        found = job
        data["jobs"].append(job)
        data["next"] = max(data["next"], job["id"] + 1)
        data["holds"] = [h for h in data["holds"] if h["id"] != job["id"]]
    return found


def run(args):
    if not args.command:
        sys.exit("no command")
    with state() as data:
        reason = blocked(data, args.owner, args.name)
        if reason:
            print(f"pcshare: launch held by {reason}", flush=True)
            return 4
        if args.checkpoint and any((j["owner"], j["name"]) == (args.owner.lower(), args.name)
                                   for j in data["jobs"]):
            sys.exit("this checkpoint job is already registered")
        me = add(data, args.owner, args.threads, args.name, os.getpid(), False, args.gpu)
        job = data["jobs"][-1]
        job.update(console=me, checkpoint=args.checkpoint, paused=False, pause=False)
    child, current, told = None, None, False
    control = HOME / f"request-{me}-{job['started']}" if args.checkpoint else None
    code = None
    try:
        out = Output(job)
        while True:
            with state() as data:
                job = own(data, job)
                stop = job["stop"] or job.get("drain")
                pause = job["pause"]
                if child is None:
                    job["paused"] = pause
                cpus = allocate(data, processors())[me]
                if child is None and cpus and not (stop or pause):
                    job["running"] = True
                    if args.gpu:
                        data["gpu_last"] = job["owner"]
            if stop and (not child or not control):
                out.tell(f"pcshare: job {me} " + ("stopping for restart" if job.get("drain")
                                                 else "was asked to stop"))
                code = 0 if control or not child else 1
                return code
            if child is None:
                if not cpus or pause:
                    if not told:
                        out.tell(f"pcshare: job {me} " + ("paused" if pause else
                                 "is waiting for " + ("the GPU or " if args.gpu else "") + "a free thread"))
                        told = True
                    time.sleep(POLL)
                    continue
                if control:
                    control.unlink(missing_ok=True)
                child = Confined(args.command, cpus, args.gpu, out, control)
                current = cpus
                out.tell(f"pcshare: job {me} started on {len(cpus)} of {args.threads} threads")
            if control and (stop or pause) and not control.exists():
                reason = "stop" if job["stop"] else "restart" if stop else "pause"
                out.tell(f"pcshare: job {me} requested {reason} · waiting for checkpoint")
                control.write_text(reason, encoding="ascii")
            if not control and pause != job["paused"] and (pause or cpus):
                try:
                    child.freeze(pause)
                except OSError as exc:
                    out.tell(f"pcshare: could not change pause state: {exc}")
                    with state() as data:
                        job = own(data, job)
                        job.update(problem="Pause failed" if pause else "Resume failed", pause=not pause)
                else:
                    with state() as data:
                        job = own(data, job)
                        job["paused"] = pause
                    out.tell(f"pcshare: job {me} " + ("paused" if pause else "resumed"))
            if not job["paused"] and cpus != current:
                child.place(cpus or current[:1])
                current = cpus or current[:1]
                out.tell(f"pcshare: job {me} now has {len(current)} threads")
            try:
                result = child.process.wait(POLL)
            except subprocess.TimeoutExpired:
                continue
            child.end()  # the command has ended, but not always all it started
            child = None
            if control and control.exists() and result == 0:
                with state() as data:
                    job = own(data, job)
                    if job["pause"] and not (job["stop"] or job.get("drain")):
                        job.update(running=False, paused=True)
                        if args.gpu:
                            # Return the GPU and join the back of the queue with a fresh job ID.
                            me = job["id"] = data["next"]
                            data["next"] += 1
                        out.tell(f"pcshare: checkpoint saved, job {me} paused")
                        told = True
                        continue
                out.tell(f"pcshare: job {me} finished saving")
            code = result
            return code
    finally:
        if child is not None:
            child.end()
        with state() as data:
            job = own(data, job)
            if job["checkpoint"]:
                if code != 0:
                    remember(data, job, "Save failed" if job.get("drain") or job["stop"] or job["pause"]
                             else "Interrupted")
                elif job["stop"] or job["pause"]:
                    remember(data, job, "Stopped" if job["stop"] else "Paused")
            data["jobs"].remove(job)
        if control:
            control.unlink(missing_ok=True)


def situation(job, shares):
    if job.get("identity_error"):
        return job_label(job)
    if job["claimed"]:
        return "outside the wrapper"
    if any(job.get(k) for k in ("pause", "paused", "drain", "problem")):
        return job_label(job)
    return f"has {len(shares[job['id']]) or 1}" if job["running"] else "waiting"


def status():
    with state() as data:
        shares = allocate(data, processors())
        caps = "".join(f", {o} at most {n}" for o, n in sorted(data["caps"].items()))
        print(f"limit {data['limit']} of {len(processors())} threads{caps}, {len(data['jobs'])} jobs, "
              f"GPU jobs {'on' if data['gpu_on'] else 'off'}")
        if data["restart"]:
            print("  " + restart_label(data))
        for h in data["holds"]:
            print(f"  hold {h['id']}: {h['owner']} {h['name']} ({h['reason']})")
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
        if sys.stdin.readline().strip() != "go":
            return 1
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
        else:
            p.add_argument("--checkpoint", action="store_true",
                           help="worker saves and exits on PCSHARE_REQUEST, and can restart from saved work")
    for name in ("stop", "pause", "resume"):
        actions.add_parser(name).add_argument("id", type=int)
    p = actions.add_parser("restart")
    p.add_argument("mode", choices=("prepare", "clear"))
    p.add_argument("--stop-ordinary", action="store_true")
    p = actions.add_parser("blocked")
    p.add_argument("--owner", required=True)
    p.add_argument("--name", required=True)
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
    elif args.action == "blocked":
        with state() as data:
            reason = blocked(data, args.owner, args.name)
        if reason:
            print(reason)
            return 4
        return 0
    elif args.action in ("pause", "resume", "stop", "restart"):
        try:
            with state() as data:
                if args.action == "restart":
                    restart(data, args.mode == "prepare", args.stop_ordinary)
                else:
                    request(data, args.id, args.action)
        except ValueError as error:
            parser.error(str(error))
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
