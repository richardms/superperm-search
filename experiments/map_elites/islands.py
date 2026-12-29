"""Worker shared by the local preview and Linux. No scheduler or network calls."""

import sys, subprocess as sp, time, os, json, itertools, threading, concurrent.futures as cf
from pathlib import Path

R = Path(__file__).resolve().parent
sys.path.insert(0, str(R))
import verify as v


def run(config, stop=lambda: False):
    start = time.monotonic()
    exe = R / ("escape" + v.SUFFIX)
    # The control route is outside the standard 6/4/3, 321/4321 family.
    control = "666646646666[4312]6666466466646664[312]636664[312]63666466646646666"
    replay = v.finish(0, 144, 4382, control, 20, cap=1000000)
    assert replay == dict(status="dead", nodes=32), replay
    known = v.finish(0, 0, 0, "56664666466466646665", 10)
    assert known["status"] == "word" and len(known["word"]) == 5906
    checks = sp.check_output(
        [exe, "check"],
        input="4382 " + control + "\n" + (R / "seeds.txt").read_text(),
        text=True,
        cwd=R,
    )
    lines = checks.splitlines()
    assert len(lines) == 283 and int(lines[0].split()[7]) == 0
    assert all(int(t.split()[6]) and int(t.split()[7]) for t in lines[1:10])
    clock = time.monotonic()
    end = clock + config["seconds"]
    winners = threading.Event()
    tested = {}
    lock = threading.Lock()

    def exact(h):
        o, s = h[:2]
        with lock:
            if s in tested:
                return
            tested[s] = None
        result = v.finish(0, 144, int(o), s, 20, cap=1000000)
        if result["status"] == "word":
            w = result["word"]
            assert len(w) <= 5904 and set(w) == set("1234567")
            have = {w[j : j + 7] for j in range(len(w) - 6)}
            assert all("".join(p) in have for p in itertools.permutations("1234567"))
            winners.set()
        with lock:
            tested[s] = dict(origin=int(o), **result)

    def worker(i):
        index = config["index"]
        out = []
        examples = []
        with sp.Popen([exe], cwd=R, stdin=sp.PIPE, stdout=sp.PIPE, text=True) as p:
            while time.monotonic() < end and not (winners.is_set() or stop()):
                t = len(out)
                if "plan" in config:
                    if t == len(config["plan"]):
                        break
                    job = config["plan"][t]
                else:
                    # Four groups of four workers. Rotate methods within each group.
                    # Run blocks of four to match the four policies on identical starts.
                    lane = i // 4
                    seed = int(config["base"]) + index * 1000000 + lane * 100000 + t
                    source = 0 if (t + lane + index) % 5 == 0 else 1
                    arm = (i + t + index) % 4
                    job = [arm, source, seed, config["ms"], 0]
                a, b, seed, ms, fixed = job
                p.stdin.write(" ".join(map(str, job)) + "\n")
                p.stdin.flush()
                survivors = []
                ex = []
                while True:
                    parts = p.stdout.readline().split()
                    if not parts:
                        raise RuntimeError("worker stopped without result")
                    if parts[0] == "S":
                        break
                    assert parts[0] == "H" and len(parts) == 9
                    h = parts[1:]
                    if int(h[4]) == 0:
                        exact(h)
                        survivors.append(h[1])
                    if len(ex) < 2 and not int(h[3]):
                        ex.append(h)
                assert len(parts) == 11
                n, valid, visited, cells, twenty, zero, changed, passed, best = map(
                    int, parts[1:-1]
                )
                assert len(survivors) == passed <= changed <= zero <= twenty <= valid <= n + 12
                assert fixed == 0 or n == fixed or passed >= 4
                # Only the original family shares an anchor for the old certificates.
                if b == 0 and ex and len(examples) < 12:
                    examples.extend(ex)
                out.append(
                    [
                        job,
                        [
                            n,
                            valid,
                            visited,
                            cells,
                            twenty,
                            zero,
                            changed if not b else None,
                            passed,
                            best,
                            float(parts[-1]),
                        ],
                        survivors,
                    ]
                )
            p.stdin.close()
            assert p.wait(timeout=10) == 0
        return dict(cases=out, examples=examples)

    with cf.ThreadPoolExecutor(max_workers=config["lanes"]) as pool:
        runs = list(pool.map(worker, range(config["lanes"])))
    assert all(tested.values())
    return dict(
        config=config,
        wall=time.monotonic() - start,
        search=time.monotonic() - clock,
        control=lines[0],
        lanes=runs,
        exact=tested,
    )


if __name__ == "__main__":
    if os.name != "posix":
        raise RuntimeError(
            "Use the single-thread replay on Windows. This entry point is for Linux."
        )
    if not __debug__:
        raise RuntimeError("Enable assertions")
    config = json.loads(sys.argv[1])
    print(json.dumps(run(config), separators=(",", ":")))
