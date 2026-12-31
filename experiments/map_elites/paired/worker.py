"""Single host or parallel CPU trial batches from an existing, isolated directory."""

import argparse
import concurrent.futures
import gzip
import hashlib
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
PHASES = {
    "paired": [11, 9, 200000, 1, 4, 1],
    "deep": [13, 11, 200000, 1, 5, 1],
}
HASH = "2c92f90c91f66b041aaba1c45a5a7a7fd0cb9be3d94168c8eaa7f06e070de5fd"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def check(data, lo, hi, k):
    lines = iter(data.decode("ascii").splitlines())
    first = next(lines).split()
    assert first[0] == "B" and int(first[1]) > 0
    records = []
    for idx in range(lo, hi):
        t, num, *stats = next(lines).split()
        assert t == "P" and int(num) == idx and len(stats) == 6
        n, one, pairs, comp, locked, hot = map(int, stats)
        assert n >= one and pairs >= max(comp, locked, hot) >= 0
        arms = []
        for arm in range(4):
            hits = []
            while True:
                t, g, *p = next(lines).split()
                assert int(g) == arm
                if t == "S":
                    break
                assert t == "W" and len(p) == (4 if not arm else 7)
                hits.append(p)
            tried, heat, common, unique, covered, passed = map(int, p)
            target = (one, (pairs + 3) // 4, (pairs + 3) // 4, pairs)[arm]
            assert min(k, target) == tried >= unique >= covered >= passed == len(hits)
            assert tried >= max(heat, common)
            assert arm != 2 or heat == min(hot, tried)
            assert arm != 2 or common <= tried
            arms.append((list(map(int, p)), hits))
        records.append((list(map(int, stats)), arms))
    assert next(lines, None) is None
    return int(first[1]), records


TURNS = ("pivot", "reverse")


def turns(data, lo, hi):
    records = []
    lines = iter(data.decode("ascii").splitlines())
    for idx in range(lo, hi):
        assert next(lines) == f"P {idx}"
        hits = []
        while True:
            t, *p = next(lines).split()
            if t == "S":
                break
            assert t == "W" and len(p) == 5
            hits.append(p)
        counts = list(map(int, p))
        tried, legal, covered, passed, kept = counts
        assert (
            tried >= legal >= covered >= passed >= kept == len(hits) == len({h[-1] for h in hits})
        )
        records.append((counts, hits))
    assert next(lines, None) is None
    return records


def run(dest, phase, workers, preview, stop):
    assert 1 <= workers <= 30
    if os.name == "nt":
        assert workers == 1
    bend = phase in TURNS
    cfg = [phase] if bend else PHASES[phase]
    payload = (dest / "parents.txt").read_bytes()
    assert sha(payload) == HASH
    binary = ROOT / (("bends" if bend else "paired_search") + (".exe" if os.name == "nt" else ""))
    out = dest / phase
    out.mkdir(exist_ok=True)
    manifest = " ".join(map(str, cfg)) + " " + sha(binary.read_bytes()) + " " + sha(payload)
    pin = out / "manifest"
    if not pin.exists():
        with pin.open("x") as f:
            f.write(manifest)
    assert pin.read_text() == manifest
    ranges = [(0, 6)] + [(lo, min(lo + 20, 607)) for lo in range(6, 607, 20)]
    if preview:
        ranges = ranges[:1]
    begin = time.monotonic()

    def unit(pair):
        lo, hi = pair
        path = out / f"start-{lo:03d}.gz"
        if stop():
            return
        if path.exists():
            data = gzip.decompress(path.read_bytes())
        else:
            data = subprocess.check_output(
                [binary, *map(str, [lo, hi, *cfg])], cwd=ROOT, input=payload
            ).replace(b"\r\n", b"\n")
            if bend:
                turns(data, lo, hi)
            else:
                check(data, lo, hi, cfg[2])
            tmp = path.with_suffix(".part")
            tmp.write_bytes(gzip.compress(data, mtime=0))
            assert gzip.decompress(tmp.read_bytes()) == data
            tmp.replace(path)
        if bend:
            records = turns(data, lo, hi)
            print(
                lo,
                hi,
                "attempts",
                sum(r[0][0] for r in records),
                "hits",
                sum(len(h) for _, h in records),
                "seconds",
                round(time.monotonic() - begin, 2),
                flush=True,
            )
            return data
        size, records = check(data, lo, hi, cfg[2])
        print(
            lo,
            hi,
            "bank",
            size,
            "max edits",
            max(r[0][0] for r in records),
            "pairs",
            sum(r[0][2] for r in records),
            "hits",
            sum(len(h) for _, arms in records for _, h in arms),
            "seconds",
            round(time.monotonic() - begin, 2),
            flush=True,
        )
        return data

    if workers == 1:
        blocks = []
        for item in ranges:
            if stop():
                return
            blocks.append(unit(item))
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            blocks = list(ex.map(unit, ranges))
    if stop() or None in blocks:
        return
    archive = out / ("preview.gz" if preview else "trials.gz")
    data = b"".join(blocks)
    compressed = gzip.compress(data, mtime=0)
    if not archive.exists():
        with archive.open("xb") as f:
            f.write(compressed)
    assert gzip.decompress(archive.read_bytes()) == data
    print(
        "Finished",
        len(blocks),
        sha(data),
        sha(archive.read_bytes()),
        archive.stat().st_size,
        flush=True,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    p = argparse.ArgumentParser()
    p.add_argument("phase", choices=(*PHASES, *TURNS))
    p.add_argument("--preview", action="store_true")
    p.add_argument("--workers", type=int, default=1)
    args = p.parse_args()
    run(ROOT, args.phase, args.workers, args.preview, lambda: (ROOT / "PAUSE").exists())
