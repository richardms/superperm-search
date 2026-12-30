"""Score all the distinct pair candidates before sampling. No provisioning."""

import argparse
import concurrent.futures
import gzip
from pathlib import Path
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paired.worker import PHASES, HASH, sha, check

FIELDS = "6598c28b82e159d60a5ac9348b71bf65607af3b3e1ee382e7f5f2e450fc92051"
EXPECTED = [
    "be7878bb4b38d6fc38e4dce5600a46b581b4f3e5de3ed48fd45bf3ae6fd4fdd9",
    "490093f44966fdf89f2840645a19b1683120135558c681e6c0e6671df925a6f7",
]


RESERVE = "095b447cf6317c5e5e2996bc483aa989879da8d487d45957133554b9b5e0d756"
EARLY = "2cecf828417e0329014a3a8d568e018b6d2b07ff3b72b4b3db8398cacefb65f9"


def run(dest, preview, workers, stop, reserve=False):
    assert 1 <= workers <= 18
    if os.name == "nt":
        assert workers == 1
    cfg = PHASES["deep"]
    binary = ROOT / ("paired_rank.exe" if os.name == "nt" else "paired_rank")
    payload = (dest / "parents.txt").read_bytes()
    plan, targets, n = (RESERVE, EARLY, 554) if reserve else (HASH, FIELDS, 607)
    assert sha(payload) == plan and sha((dest / "trace.txt").read_bytes()) == targets
    for f in ("perm.dat", "graph.txt"):
        path = dest / f
        if not path.exists():
            with path.open("xb") as t:
                t.write((ROOT / f).read_bytes())
        assert path.read_bytes() == (ROOT / f).read_bytes()
    out = dest / "rank"
    out.mkdir(exist_ok=True)
    manifest = sha(binary.read_bytes()) + targets + plan
    pin = out / "manifest"
    if not pin.exists():
        with pin.open("x") as f:
            f.write(manifest)
    assert pin.read_text() == manifest
    ranges = [(0, 6)] + [(lo, min(lo + 20, n)) for lo in range(6, n, 20)]
    if preview:
        ranges = ranges[:1]
    begin = time.monotonic()

    def unit(pair):
        lo, hi = pair
        path = out / f"part-{lo:03d}.gz"
        if path.exists():
            data = gzip.decompress(path.read_bytes())
        else:
            data = subprocess.check_output(
                [binary, *map(str, [lo, hi, *cfg])], cwd=dest, input=payload
            ).replace(b"\r\n", b"\n")
        # Removing the annotations must produce precisely the original trial bytes.
        old = bytearray()
        weights = bytearray()
        seen = hits = 0
        for line in data.splitlines(keepends=True):
            if line.startswith(b"T "):
                seen += 1
                hits += int(line.split()[-1])
                weights.extend(line[2:])
            else:
                old.extend(line)
        bank, records = check(bytes(old), lo, hi, cfg[2])
        assert bank == 18207637 and all(max(m[1:3]) <= cfg[2] for m, _ in records)
        assert seen == sum(arms[3][0][3] for _, arms in records)
        assert hits == sum(len(arms[3][1]) for _, arms in records)
        if not path.exists():
            temp = path.with_suffix(".part")
            temp.write_bytes(gzip.compress(data, mtime=0))
            assert gzip.decompress(temp.read_bytes()) == data
            temp.replace(path)
        print(lo, hi, seen, hits, round(time.monotonic() - begin, 1), flush=True)
        return old, weights, data if reserve else None

    if workers == 1:
        results = []
        for pair in ranges:
            if stop():
                return
            results.append(unit(pair))
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(unit, ranges))
    if reserve:
        raw = b"".join(r[2] for r in results)
    else:
        assert sha(b"".join(r[0] for r in results)) == EXPECTED[0 if preview else 1]
        raw = b"".join(r[1] for r in results)
    archive = out / ("preview.gz" if preview else "trials.gz")
    if not archive.exists():
        with archive.open("xb") as f:
            f.write(gzip.compress(raw, mtime=0))
    assert gzip.decompress(archive.read_bytes()) == raw
    print(
        "Finished",
        len(results),
        sha(raw),
        sha(archive.read_bytes()),
        archive.stat().st_size,
        flush=True,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    p = argparse.ArgumentParser()
    p.add_argument("directory", nargs="?", type=Path, default=ROOT)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--preview", action="store_true")
    p.add_argument("--reserve", action="store_true")
    p.add_argument("--pause-file", action="append", type=Path, default=[])
    a = p.parse_args()

    def stop():
        req = os.environ.get("PCSHARE_REQUEST")
        return (req and Path(req).exists()) or any(
            path.exists()
            for path in (
                *a.pause_file,
                ROOT / "PAUSE",
                a.directory / "PAUSE",
                a.directory.parent / "PAUSE",
                a.directory / "unresolved.json",
                a.directory / "record.json",
            )
        )

    if not stop():
        run(a.directory, a.preview, a.workers, stop, a.reserve)
