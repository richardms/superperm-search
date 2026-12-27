"""Run run_plans.py on the threads that nobody else asked for in pcshare, more when some become free.
usage: python fill_free.py MAX_THREADS STOP_EPOCH OUTDIR

One 20-thread pcshare job would take half the limit from the other owner. This asks only for what is
left after everyone's requests: each time threads become free it starts one more pcshare job of that size, and
it stops its own newest job when the others ask for more. It changes no limit and touches no other job.
Each part writes to OUTDIR/partN. A file named STOP in OUTDIR ends everything.
Summary of all parts: plan_summary.py "OUTDIR/part*"
"""
import json, os, re, subprocess, sys, time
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


mine, part, steady = [], 0, 3      # mine: [process, threads, outdir], oldest first
while os.path.exists(os.path.join(out, f"part{part}")):
    part += 1
say("fill_free pid", os.getpid())
while time.time() < stop and not os.path.exists(os.path.join(out, "STOP")):
    for m in [m for m in mine if m[0].poll() is not None]:
        say("part ended", m[2], "exit", m[0].returncode)
        mine.remove(m)
    try:
        limit, jobs = look()
    except Exception as e:
        say("status failed", e)
        time.sleep(15)
        continue
    pids = {m[0].pid for m in mine}
    others = sum(asked for _, asked, pid in jobs if pid not in pids)
    have = sum(m[1] for m in mine)
    free = min(limit - others, most) - have
    if free < 0 and mine:
        m = mine[-1]
        job = next((i for i, _, pid in jobs if pid == m[0].pid), None)
        if job is not None:
            say(f"others ask {others} of {limit}: stopping own job {job} ({m[1]} threads)")
            subprocess.run([sys.executable, PCSHARE, "stop", str(job)], stdout=subprocess.DEVNULL, creationflags=HIDE)
            m[0].wait()
            mine.pop()
        steady = 0
        continue
    # Threads must stay free for four looks (a minute) before they are used, except at the start.
    steady = steady + 1 if free > 0 else 0
    if free > 0 and steady >= 4 and stop - time.time() > 60:
        size = max(1, free // 2)       # 6 free: parts of 3, 1, 1, 1, so one thread can be given back alone
        where = os.path.join(out, f"part{part}")
        os.makedirs(where)
        log = open(os.path.join(where, "log.txt"), "w")
        p = subprocess.Popen([sys.executable, PCSHARE, "run", "--owner", "claude", "--threads", str(size),
                              "--name", f"n8-plans-{part}", "--", VENV, "run_plans.py", str(size), str(int(stop)), where],
                             cwd=HERE, stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=HIDE)
        mine.append([p, size, where])
        say(f"others ask {others} of {limit}: started part {part} with {size} threads")
        part += 1
    time.sleep(15)
# The parts stop by themselves at STOP_EPOCH. A STOP file is passed on to them.
for m in mine:
    if time.time() < stop:
        open(os.path.join(m[2], "STOP"), "w").close()
for m in mine:
    say("part ended", m[2], "exit", m[0].wait())
say("finished")
