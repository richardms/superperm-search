"""Breadth-first application of the deep pair, pivot and reversal moves."""

import argparse
import concurrent.futures
import functools
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paired.worker import PHASES, check, sha, turns

ROW = re.compile(r"([1-6])(?:\[([1-4]+)\])?")


@functools.lru_cache(maxsize=50000)
def flip(s):
    rows = ROW.findall(s)

    def inv(o):
        n = len(o)
        return "[" + "".join(str(n - o.index(str(i))) for i in range(n, 0, -1)) + "]" if n else ""

    return "".join(
        rows[i][0] + (inv(rows[i - 1][1]) if i else "") for i in reversed(range(len(rows)))
    )


def encode(data):
    return (json.dumps(data, separators=(",", ":"), sort_keys=True) + "\n").encode("ascii")


def put(path, raw):
    if not path.exists():
        tmp = path.with_suffix(".writing")
        tmp.write_bytes(gzip.compress(raw, mtime=0))
        assert gzip.decompress(tmp.read_bytes()) == raw
        tmp.replace(path)
    assert gzip.decompress(path.read_bytes()) == raw


def inputs(parents):
    # All 607 parents already have a complete one-step expansion. Only the
    # single and full arms contribute discoveries. Insert both readings.
    assert len(parents) == len(set(parents)) == 607
    spells = set(parents)
    for phase in ("deep_pairs", "pivot_turns", "reverse_turns"):
        with gzip.open(ROOT / "evidence" / (phase + ".gz"), "rt") as f:
            for line in f:
                if not line.startswith("W "):
                    continue
                p = line.split()
                if phase != "deep_pairs" or p[1] in ("0", "3"):
                    spells.add(p[-1])
    return sorted((spells | set(map(flip, spells))) - set(parents))


def expand(texts, cuts_only=False):
    payload = "".join(s + " 0 0" * len(ROW.findall(s)) + "\n" for s in texts).encode("ascii")
    n = len(texts)

    def native(name, args):
        binary = ROOT / (name + (".exe" if os.name == "nt" else ""))
        return subprocess.check_output(
            [binary, "0", str(n), *map(str, args)], cwd=ROOT, input=payload
        ).replace(b"\r\n", b"\n")

    pivot = turns(native("bends", ["pivot"]), 0, n)
    rev = turns(native("bends", ["reverse"]), 0, n)
    if cuts_only:
        # The separate interval trial already covered all these starting routes.
        return [
            ([0, 0, a[0], b[0]], [[], [], h, j]) for (a, h), (b, j) in zip(pivot, rev, strict=True)
        ]
    cfg = PHASES["deep"]
    bank, pairs = check(native("paired_search", cfg), 0, n, cfg[2])
    assert bank == 18207637
    rows = []
    for (meta, arms), (a, h), (b, j) in zip(pairs, pivot, rev, strict=True):
        # Every legal single and pair must have been considered.
        assert max(meta[1:3]) <= cfg[2]
        rows.append(([meta[1], meta[2], a[0], b[0]], [arms[0][1], arms[3][1], h, j]))
    return rows


def batch(texts, first, seen, cuts_only=False):
    # Keep one trace per new spelling and a digest of each complete
    # neighbourhood in order, including all rediscoveries.
    rows = expand(texts, cuts_only)
    hashes = hashlib.sha256()
    hits = {}
    counts = []
    for k, (nums, arms) in enumerate(rows):
        observed = set()
        for arm, items in enumerate(arms):
            for hit in items:
                s = hit[-1]
                observed.add(s)
                if s in seen or s in hits or flip(s) in hits:
                    continue
                hits[s] = [first + k, arm, hit]
        hashes.update(encode(sorted(observed)))
        counts.append(nums + [len(observed)])
    return dict(
        start=first, counts=counts, witnesses=list(hits.values()), digest=hashes.hexdigest()
    )


def consume(data, queue, seen, first):
    assert data["start"] == first and first + len(data["counts"]) <= len(queue)
    for idx, arm, hit in data["witnesses"]:
        assert first <= idx < first + len(data["counts"]) and 0 <= arm < 4
        s = hit[-1]
        if s in seen:
            continue
        for t in (s, flip(s)):
            if t not in seen:
                queue.append(t)
                seen.add(t)


def run(dest, stop, preview, workers, seconds, cap):
    if os.name == "nt":
        assert workers == 1
    assert 1 <= workers <= 20 and 1 <= seconds <= 1800 and cap > 0
    plan = json.loads(gzip.decompress((dest / "frontier.gz").read_bytes()))
    queue = plan["queue"]
    seen = set(queue) | set(plan["done"])
    assert len(seen) == len(queue) + len(plan["done"])
    # An initially isolated route is an input only. Every admitted survivor
    # is expanded in both orientations, as in the original queue.
    cuts_only = plan.get("cuts_only", False)
    assert all(flip(t) in seen for t in (plan["done"] if cuts_only else list(seen)))
    work = dest / "walk"
    work.mkdir(exist_ok=True)
    binaries = [
        ROOT / (s + (".exe" if os.name == "nt" else "")) for s in ("paired_search", "bends")
    ]
    pin = encode(
        [
            sha((dest / "frontier.gz").read_bytes()),
            sha(Path(__file__).read_bytes()),
            sha((ROOT / "paired" / "worker.py").read_bytes()),
            *[sha(f.read_bytes()) for f in binaries],
        ]
    )
    if not (work / "manifest.json").exists():
        (work / "manifest.json").write_bytes(pin)
    assert (work / "manifest.json").read_bytes() == pin
    first = 0
    layer = 0
    parts = []
    start = time.monotonic()
    while first < len(queue) and first < cap:
        end = len(queue)
        print("Layer", layer, "from", first, "to", end, flush=True)
        while first < end and first < cap:
            if stop():
                return
            if time.monotonic() - start >= seconds:
                break
            # Read a common snapshot until the batch is complete. Merge in
            # index order, so thread scheduling cannot affect the queue.
            jobs = []
            lo = first
            while len(jobs) < workers and lo < min(end, cap):
                hi = min(end, cap, lo + (6 if lo == 0 else 48))
                jobs.append((lo, hi))
                lo = hi

            def unit(bounds):
                a, b = bounds
                path = work / f"{a:07d}.gz"
                if path.exists():
                    rec = json.loads(gzip.decompress(path.read_bytes()))
                    assert rec["start"] == a and len(rec["counts"]) == b - a
                    return rec
                rec = batch(queue[a:b], a, seen, cuts_only and layer == 0)
                put(path, encode(rec))
                return rec

            if workers == 1:
                results = [unit(jobs[0])]
            else:
                with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
                    results = list(ex.map(unit, jobs))
            for rec in results:
                rec["witnesses"] = [w for w in rec["witnesses"] if w[2][-1] not in seen]
                consume(rec, queue, seen, first)
                first += len(rec["counts"])
                parts.append(rec)
            print(
                "Saved",
                first,
                "known",
                len(queue),
                "seconds",
                round(time.monotonic() - start, 2),
                flush=True,
            )
            if preview:
                break
        if preview or first < end:
            break
        layer += 1
    result = dict(parts=parts, tested=first, known=len(queue), complete=first == len(queue))
    raw = encode(result)
    # Only complete runs can claim trials.gz. After a timeout reuse the
    # verified parts, even if the next run gets a larger time allowance.
    target = "trials.gz" if result["complete"] else f"partial-{first:07d}.gz"
    file = dest / ("preview.gz" if preview else target)
    put(file, raw)
    print("Finished", len(parts), sha(raw), sha(file.read_bytes()), file.stat().st_size, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--preview", action="store_true")
    p.add_argument("--seconds", type=int, default=780)
    p.add_argument("--max-routes", type=int, default=30000)
    a = p.parse_args()
    run(ROOT, lambda: (ROOT / "PAUSE").exists(), a.preview, a.workers, a.seconds, a.max_routes)
