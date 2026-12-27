"""Run run_tours.py (n=7) on the threads that nobody else asked for in pcshare, more when some become free.
usage: python fill_tours.py MAX_THREADS STOP_EPOCH OUTDIR

Adapted from ../n8_plans/fill_free.py. Asks only for what is left after everyone's requests, starts one more pcshare
job when threads stay free for a minute, and stops its own newest job when the others ask for more.
It changes no limit. The only other job it touches is this thread's n=8 search (KEEP): that one keeps its threads, is
stopped only when the others ask for more and no n=7 part is left, and is ended at STOP_EPOCH.
Each part writes to OUTDIR/partN. A file named STOP in OUTDIR ends the n=7 parts within half a minute.
Summary: tour_summary.py "OUTDIR/part*/t*.jsonl"
"""
import os, re, subprocess, sys, time
PCSHARE = r"D:\Projects\pcshare\pcshare.py"
VENV = r"D:\Projects\superperm\.venv\Scripts\python.exe"
KEEP = "claude n8-plans-1"
os.environ["SUPERPERM_REPO"] = r"D:\Projects\superperm"
HERE = os.path.dirname(os.path.abspath(__file__))
HIDE = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
most, stop, out = int(sys.argv[1]), float(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
say = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def look():
    """The limit and every job as (id, owner and name, asked, pid), from pcshare's own status."""
    text = subprocess.run([sys.executable, PCSHARE, "status"], capture_output=True, text=True, check=True,
                          creationflags=HIDE).stdout
    jobs = [(int(i), name, int(asked), int(pid)) for i, name, asked, pid in
            re.findall(r"^  (\d+): (.*?), asked (\d+), .*?pid (\d+),", text, re.M)]
    return int(re.match(r"limit (\d+)", text)[1]), jobs


def end(job, why):
    say(f"{why}: stopping own job {job[0]} ({job[1]}, {job[2]} threads)")
    subprocess.run([sys.executable, PCSHARE, "stop", str(job[0])], stdout=subprocess.DEVNULL, creationflags=HIDE)


mine, part, steady = [], 0, 3      # mine: [process, threads, outdir], oldest first
while os.path.exists(os.path.join(out, f"part{part}")):
    part += 1
say("fill_tours pid", os.getpid())
while time.time() < stop:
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
    own = {j[3]: j for j in jobs if j[3] in pids}
    n8 = next((j for j in jobs if j[1] == KEEP), None)
    if os.path.exists(os.path.join(out, "STOP")):
        for j in own.values():
            end(j, "STOP file")
        for m in mine:
            m[0].wait()
        mine = []
        if n8 is None:
            break
        most = 0                   # no more n=7 parts; stay only to look after the n=8 search
    others = sum(j[2] for j in jobs if j[3] not in pids)
    have = sum(m[1] for m in mine)
    over = others + have - limit
    free = min(limit - others, most) - have
    if over > 0 and (mine or n8):
        job = own.get(mine[-1][0].pid) if mine else n8
        if job:
            end(job, f"others ask {others} of {limit}")
            if mine:
                mine.pop()[0].wait()
            else:
                time.sleep(8)
        steady = 0
        continue
    # Threads must stay free for four looks (a minute) before they are used, except at the start.
    steady = steady + 1 if free > 0 else 0
    if free > 0 and steady >= 4 and stop - time.time() > 60:
        size = max(1, free // 2)       # small parts, so one thread can be given back alone
        where = os.path.join(out, f"part{part}")
        os.makedirs(where)
        log = open(os.path.join(where, "log.txt"), "w")
        p = subprocess.Popen([sys.executable, PCSHARE, "run", "--owner", "claude", "--threads", str(size),
                              "--name", f"n7-tours-{part}", "--", VENV, "run_tours.py", str(size), str(int(stop)), where],
                             cwd=HERE, stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=HIDE)
        mine.append([p, size, where])
        say(f"others ask {others} of {limit}: started part {part} with {size} threads")
        part += 1
    time.sleep(max(0, min(15, stop - time.time())))
# At STOP_EPOCH nothing of this thread may go on, not even a run in progress.
if time.time() >= stop:
    try:
        pids = {m[0].pid for m in mine}
        for j in look()[1]:
            if j[1] == KEEP or j[3] in pids:
                end(j, "time is up")
    except Exception as e:
        say("could not end the last parts", e)
for m in mine:
    say("part ended", m[2], "exit", m[0].wait())
say("finished")
