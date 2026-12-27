"""Run run_plans.py on threads that nobody else asked for in pcshare, never more than MAX_THREADS.
usage: python fill_plans.py MAX_THREADS STOP_EPOCH OUTDIR

Every part is one pcshare job of one thread, so threads can be given back one at a time when the others ask for more.
It changes no limit and touches only the jobs it started. At STOP_EPOCH, or when a file named STOP appears in OUTDIR,
it ends its parts at once; a run in progress is lost. Summary: plan_summary.py "OUTDIR/part*"
"""
import os, re, subprocess, sys, time
PCSHARE = r"D:\Projects\pcshare\pcshare.py"
VENV = r"D:\Projects\superperm\.venv\Scripts\python.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
HIDE = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
most, stop, out = int(sys.argv[1]), float(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
say = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def look():
    """The limit and every job as (id, asked, pid), from pcshare's own status."""
    text = subprocess.run([sys.executable, PCSHARE, "status"], capture_output=True, text=True, check=True,
                          creationflags=HIDE).stdout
    jobs = [tuple(map(int, m)) for m in re.findall(r"^  (\d+): .*?, asked (\d+), .*?pid (\d+),", text, re.M)]
    return int(re.match(r"limit (\d+)", text)[1]), jobs


def end(m, jobs, why):
    """Ask pcshare to stop one own part and wait for it."""
    job = next((i for i, _, pid in jobs if pid == m[0].pid), None)
    if job is not None:
        say(f"{why}: stopping own job {job} ({os.path.basename(m[1])})")
        subprocess.run([sys.executable, PCSHARE, "stop", str(job)], stdout=subprocess.DEVNULL, creationflags=HIDE)
    try:
        m[0].wait(20)
    except subprocess.TimeoutExpired:
        say("ending its wrapper", m[0].pid)
        m[0].kill()                # pcshare's job object ends the workers with their wrapper


mine, part, steady = [], 0, 3      # mine: [process, outdir], oldest first
while os.path.exists(os.path.join(out, f"part{part}")):
    part += 1
say("fill_plans pid", os.getpid())
while time.time() < stop and not os.path.exists(os.path.join(out, "STOP")):
    for m in [m for m in mine if m[0].poll() is not None]:
        say("part ended by itself", m[1], "exit", m[0].returncode)
        mine.remove(m)
    try:
        limit, jobs = look()
    except Exception as e:
        say("status failed", e)
        time.sleep(10)
        continue
    pids = {m[0].pid for m in mine}
    others = sum(asked for _, asked, pid in jobs if pid not in pids)
    free = min(limit - others, most) - len(mine)
    if free < 0 and mine:
        end(mine.pop(), jobs, f"others ask {others} of {limit}")
        say(f"gave one thread back, now {len(mine)} threads")
        steady = 0
        continue
    # Threads must stay free for four looks (a minute) before they are used, except at the start.
    steady = steady + 1 if free > 0 else 0
    if free > 0 and steady >= 4 and stop - time.time() > 60:
        where = os.path.join(out, f"part{part}")
        os.makedirs(where)
        log = open(os.path.join(where, "log.txt"), "w")
        p = subprocess.Popen([sys.executable, PCSHARE, "run", "--owner", "claude", "--threads", "1",
                              "--name", f"n8-plans2-{part}", "--", VENV, "run_plans.py", "1", str(int(stop)), where],
                             cwd=HERE, stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=HIDE)
        mine.append([p, where])
        say(f"others ask {others} of {limit}: started part {part}, now {len(mine)} threads")
        part += 1
    time.sleep(max(0, min(15, stop - time.time())))
why = "time is up" if time.time() >= stop else "STOP file"
try:
    jobs = look()[1]
except Exception as e:
    say("status failed", e)
    jobs = []
for m in mine:
    end(m, jobs, why)
say("finished")
