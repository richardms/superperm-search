"""One-thread, resumable matched trials on the frozen 40-input history."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from graphs import graph_key, history
from replay import canonical, order_key, stopped
from timing import child_cpu
from split_check import initial
import verify as v


def plan():
    return [
        [3 + (t + b + arm) % 2, b, 420000001 + t * 37 + b, 1000, 240000]
        for t in range(24)
        for b in range(2)
        for arm in range(2)
    ]


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, data):
    tmp = p.with_suffix(".writing")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, separators=(",", ":"))
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    assert json.loads(tmp.read_bytes()) == data and not p.exists()
    os.replace(tmp, p)


def check(row, job, past):
    assert row["job"] == job
    assert len(row["summary"]) == 9 and row["summary"][0] == job[-1]
    assert row["cpu"] > 0 and 0 <= row["changed"] <= job[-1]
    assert job[0] == 4 or row["changed"] == 0
    assert len(row["hits"]) == row["summary"][7]
    assert len({canonical(h[1]) for h in row["hits"]}) == len(row["hits"])
    _, orders, graphs = past
    for origin, s, o, g in row["hits"]:
        assert 0 <= origin < 5040
        k = canonical(s)
        assert (o, g) == (orders[order_key(k)], graphs[graph_key(k)])


def run_one(job, past):
    counts, _, _ = past
    payload = str(len(counts)) + "\n" + "".join(f"{n} {s}\n" for s, n in sorted(counts.items()))
    payload += " ".join(map(str, job)) + "\n"
    before = os.times()
    with subprocess.Popen(
        [ROOT / ("escape" + v.SUFFIX), "variety"],
        cwd=ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as proc:
        output, _ = proc.communicate(payload)
        assert proc.returncode == 0
        cpu = child_cpu(proc, before)
    hits, emitted = [], []
    changed, summary = None, None
    for line in output.splitlines():
        tag, *parts = line.split()
        if tag == "H":
            if int(parts[4]) == 0:
                emitted.append((int(parts[0]), parts[1]))
        elif tag == "D":
            hits.append([int(parts[0]), parts[1], int(parts[2]), int(parts[3])])
        elif tag == "P":
            assert changed is None
            changed = int(parts[0])
        else:
            assert tag == "S" and summary is None
            summary = list(map(int, parts[:-1]))
    assert emitted == [(o, s) for o, s, _, _ in hits]
    row = dict(job=job, hits=hits, summary=summary, changed=changed, cpu=cpu)
    check(row, job, past)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--preview", action="store_true")
    opt = parser.parse_args()
    dest = opt.directory.resolve()
    dest.mkdir(parents=True, exist_ok=True)

    def stop():
        return (
            stopped()
            or (dest / "PAUSE").exists()
            or (dest.parent / "PAUSE").exists()
            or (dest / "record.json").exists()
        )

    if stop():
        return
    schedule = plan()
    files = [
        "run_arms.py",
        "graphs.py",
        "replay.py",
        "timing.py",
        "verify.py",
        "split_check.py",
        "escape.cpp",
        "escape" + v.SUFFIX,
        "treefinish" + v.SUFFIX,
        "perm.dat",
        "graph.txt",
        "donor.in",
        "seeds.txt",
        "evidence/followup.jsonl.gz",
    ]
    manifest = dict(plan=schedule, files={s: digest(ROOT / s) for s in files})
    path = dest / "manifest.json"
    if path.exists():
        assert json.loads(path.read_bytes()) == manifest
    else:
        save(path, manifest)
    past = history()
    if opt.preview:
        schedule = schedule[:4]
        print("Preview of first four scheduled trials", flush=True)
    for i, job in enumerate(schedule):
        if stop():
            return
        p = dest / f"trial-{i:03d}.json"
        if p.exists():
            rec = json.loads(p.read_bytes())
            check(rec, job, past)
        else:
            rec = run_one(job, past)
            save(p, rec)
            print(
                "Trial",
                i + 1,
                "of",
                len(schedule),
                "policy",
                job[0],
                "source",
                job[1],
                "hits",
                len(rec["hits"]),
                "changed",
                rec["changed"],
                "CPU seconds",
                round(rec["cpu"], 3),
                flush=True,
            )
        for o, s, _, _ in rec["hits"]:
            if stop():
                return
            key = hashlib.sha256(f"{o} {s}".encode()).hexdigest()
            target = dest / ("check-" + key + ".json")
            if target.exists():
                receipt = json.loads(target.read_bytes())
                assert receipt["route"] == s and receipt["origin"] == o
            else:
                marked, banned, _ = v.check(0, 144, o, s, 20, 20, positive=False)
                assert initial(marked, banned) is not None
                receipt = dict(origin=o, route=s, **v.finish(0, 144, o, s, 20, cap=1_000_000))
                save(target, receipt)
            if receipt["status"] == "word":
                save(dest / "record.json", receipt)
                print("Word requires independent verification", len(receipt["word"]), flush=True)
                return
            assert receipt["status"] in {"dead", "capped"}
    print("Finished and checked", len(schedule), "trials", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
