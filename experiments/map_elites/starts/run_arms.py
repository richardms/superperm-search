"""Checkpointed local comparison of starting routes under ordinary crossover."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from run_arms import digest, save
from graphs import history, graph_key
from replay import canonical, stopped, order_key
from start_sets import pools, schedule, selected
from timing import child_cpu
from split_check import initial
import verify as v


def check(rec, job, past, sets):
    assert rec["job"] == job and rec["cpu"] > 0 and 1 <= rec["cells"] <= 12
    hits = rec["hits"]
    summary = rec["summary"]
    assert len(summary) == 9 and summary[0] == 240000 and summary[7] == len(hits)
    assert len({canonical(s) for _, s, *_ in hits}) == len(hits)
    parents = set(map(canonical, selected(job, sets)))
    last = 0
    for o, s, t, a, b in hits:
        k = canonical(s)
        assert 0 <= o < 5040 and k not in parents and last < t <= 240000
        assert (a, b) == (past[1][order_key(k)], past[2][graph_key(k)])
        last = t


def run_one(job, past, sets):
    starts = selected(job, sets)
    payload = str(len(past[0])) + "\n" + "".join(f"{n} {s}\n" for s, n in sorted(past[0].items()))
    payload += f"3 1 {job['seed']} 1000 240000\n" + "\n".join(starts) + "\n"
    before = os.times()
    with subprocess.Popen(
        [ROOT / ("escape" + v.SUFFIX), "starts"],
        cwd=ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as proc:
        output, _ = proc.communicate(payload)
        assert proc.returncode == 0
        cpu = child_cpu(proc, before)
    hits, emitted = [], []
    attempt = cells = summary = None
    for line in output.splitlines():
        tag, *p = line.split()
        if tag == "I":
            cells = int(p[0])
        elif tag == "H":
            if int(p[4]) == 0:
                emitted.append((int(p[0]), p[1]))
        elif tag == "F":
            assert attempt is None
            attempt = int(p[0])
        elif tag == "D":
            hits.append([int(p[0]), p[1], attempt, int(p[2]), int(p[3])])
            attempt = None
        elif tag == "P":
            assert p == ["0"]
        else:
            assert tag == "S" and summary is None
            summary = list(map(int, p[:-1]))
    assert emitted == [(o, s) for o, s, *_ in hits] and attempt is None
    rec = dict(job=job, cells=cells, hits=hits, summary=summary, cpu=cpu)
    check(rec, job, past, sets)
    return rec


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--pause-file", action="append", type=Path, default=[])
    args = parser.parse_args()
    dest = args.directory.resolve()
    dest.mkdir(parents=True, exist_ok=True)

    def stop():
        return stopped() or any(
            p.exists()
            for p in (dest / "PAUSE", dest.parent / "PAUSE", dest / "record.json", *args.pause_file)
        )

    if stop():
        return
    past = history()
    m = dest / "manifest.json"
    prior = json.loads(m.read_bytes()) if m.exists() else None
    sets = pools(past, prior["long"] if prior else None)
    plan = list(schedule(sets))
    files = [
        "escape.cpp",
        "escape" + v.SUFFIX,
        "treefinish" + v.SUFFIX,
        "verify.py",
        "split_check.py",
        "timing.py",
        "start_sets.py",
        "starts/run_arms.py",
        "run_arms.py",
        "graphs.py",
        "replay.py",
        "seeds.txt",
        "graph.txt",
        "perm.dat",
        "donor.in",
        "evidence/followup.jsonl.gz",
    ]
    manifest = dict(long=sets["long"], plan=plan, files={s: digest(ROOT / s) for s in files})
    if prior:
        assert manifest == prior
    else:
        save(m, manifest)
    print("Pool sizes", {k: len(v) for k, v in sets.items()}, flush=True)
    for i, job in enumerate(plan[:6] if args.preview else plan):
        if stop():
            return
        target = dest / f"trial-{i:03d}.json"
        if target.exists():
            row = json.loads(target.read_bytes())
            check(row, job, past, sets)
        else:
            row = run_one(job, past, sets)
            save(target, row)
            print(
                "Trial",
                i + 1,
                job["pool"],
                job["method"],
                "cells",
                row["cells"],
                "hits",
                len(row["hits"]),
                "absent from history",
                sum(h[-1] == 0 for h in row["hits"]),
                flush=True,
            )
        for o, s, *_ in row["hits"]:
            if stop():
                return
            name = hashlib.sha256(f"{o} {s}".encode()).hexdigest()
            path = dest / f"check-{name}.json"
            if path.exists():
                receipt = json.loads(path.read_bytes())
                assert (receipt["route"], receipt["origin"]) == (s, o)
            else:
                marked, banned, _ = v.check(0, 144, o, s, 20, 20, positive=False)
                assert initial(marked, banned) is not None
                receipt = dict(origin=o, route=s, **v.finish(0, 144, o, s, 20, cap=1_000_000))
                save(path, receipt)
            if receipt["status"] == "word":
                save(dest / "record.json", receipt)
                print("Word requires independent verification", len(receipt["word"]), flush=True)
                return
            assert receipt["status"] in {"dead", "capped"}
    print("Completed", 6 if args.preview else len(plan), "trials", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
