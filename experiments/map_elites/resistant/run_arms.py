"""Prepare, sample or resume the matched trials. No cloud API or credentials."""

import argparse
import collections
import concurrent.futures
import gzip
import io
import json
import multiprocessing
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from resistant import plan as original
from run_arms import digest, save
from starts.run_arms import check, run_one
from graphs import graph_key
from replay import stopped, order_key
import verify as v

FILES = """escape.cpp perm.dat seeds.txt graph.txt donor.in verify.py graphs.py replay.py
check.py proofs.py timing.py component_check.py split_check.py run_arms.py start_sets.py
starts/run_arms.py resistant/plan.py resistant/run_arms.py""".split()


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--pause-file", type=Path, action="append", default=[])
    p.add_argument("--mixed", action="store_true", help="Use broad, mixed and recent starters")
    p.add_argument("--first-round", action="store_true", help="Only the first 19 mixed triples")
    p.add_argument(
        "--prepare", action="store_true", help="Build a portable input from prior evidence"
    )
    p.add_argument("--preview", action="store_true", help="Only the first two matched triples")
    p.add_argument("--workers", type=int, default=1, help="Multi-process sampling on Linux only")
    args = p.parse_args()
    if args.first_round and (not args.mixed or args.preview):
        p.error("--first-round requires --mixed and excludes --preview")
    dest = args.directory.resolve()
    dest.mkdir(parents=True, exist_ok=True)

    def stop():
        return stopped() or any(
            p.exists()
            for p in (
                dest / "record.json",
                dest / "unresolved.json",
                dest / "PAUSE",
                dest.parent / "PAUSE",
                *args.pause_file,
            )
        )

    return args, dest, stop


def pin(path, obj):
    if path.exists():
        assert json.loads(path.read_bytes()) == obj, path
    else:
        save(path, obj)


def prepare(dest, stop, design, files):
    inputs = design.make_inputs(stop)
    if not inputs:
        return
    past, pool, _ = inputs
    plan = list(design.schedule(pool))
    payload = dict(
        files={p: digest(ROOT / p) for p in files}, counts=dict(past[0]), pool=pool, plan=plan
    )
    meta = dest / "input.json"
    pin(meta, payload)
    # Only these source files, tables and public counts go into the bundle.
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for name, path in [(s, ROOT / s) for s in files] + [("input.json", meta)]:
            body = path.read_bytes()
            info = tarfile.TarInfo(name)
            info.size = len(body)
            archive.addfile(info, io.BytesIO(body))
    bundle = dest / "input.tar.gz"
    encoded = gzip.compress(buffer.getvalue(), compresslevel=6, mtime=0)
    if not bundle.exists():
        tmp = bundle.with_suffix(".part")
        tmp.write_bytes(encoded)
        tmp.replace(bundle)
    assert gzip.decompress(bundle.read_bytes()) == buffer.getvalue()
    print(
        "Prepared",
        len(pool),
        "starters",
        len(plan),
        "trials",
        len(encoded),
        "bytes",
        digest(bundle),
        flush=True,
    )


def restore(dest, design, files):
    data = json.loads((dest / "input.json").read_bytes())
    assert data["files"] == {p: digest(ROOT / p) for p in files}
    counts = collections.Counter(data["counts"])
    orders, graphs = collections.Counter(), collections.Counter()
    for s, n in counts.items():
        orders[order_key(s)] += n
        graphs[graph_key(s)] += n
    assert (len(counts), sum(counts.values()), len(orders), len(graphs)) == (613, 241632, 393, 372)
    assert data["plan"] == list(design.schedule(data["pool"]))
    key = data["plan"][0]["pool"]
    return (counts, orders, graphs), {key: data["pool"]}, data["plan"]


def sample(i):
    path = DEST / f"trial-{i:04d}.json"
    if path.exists():
        row = json.loads(path.read_bytes())
        check(row, PLAN[i], PAST, SETS)
    else:
        row = run_one(PLAN[i], PAST, SETS)
        save(path, row)
    return len(row["hits"]), row["cpu"]


def main():
    global DEST, PLAN, PAST, SETS
    args, DEST, stop = arguments()
    if stop():
        return
    design, files = original, FILES
    if args.mixed:
        from resistant import mixed

        design, files = mixed, FILES + ["resistant/mixed.py"]
    if args.prepare:
        prepare(DEST, stop, design, files)
        if stop():
            return
    PAST, SETS, PLAN = restore(DEST, design, files)
    assert 1 <= args.workers <= 32
    pin(
        DEST / "generator.json",
        dict(input=digest(DEST / "input.json"), binary=digest(ROOT / ("escape" + v.SUFFIX))),
    )
    count = 6 if args.preview else 57 if args.first_round else len(PLAN)
    hits = 0
    cpu = 0
    with (
        concurrent.futures.ProcessPoolExecutor(
            max_workers=args.workers, mp_context=multiprocessing.get_context("fork")
        )
        if args.workers > 1
        else NoPool()
    ) as pool:
        for start in range(0, count, args.workers):
            if stop():
                print("Stopped between saved trials", flush=True)
                return
            finish = min(count, start + args.workers)
            for n, t in pool.map(sample, range(start, finish)):
                hits += n
                cpu += t
            if finish <= 6 or finish % 10 == 0 or finish == count:
                print("Saved", finish, "hits", hits, "cpu", round(cpu, 3), flush=True)
    # Use a single compressed stream so common spelling fragments compress across trials.
    target = DEST / (
        "preview.gz" if args.preview else "local-57.gz" if args.first_round else "trials.gz"
    )
    tmp = target.with_suffix(".part")
    with tmp.open("wb") as handle, gzip.GzipFile(
        filename="", fileobj=handle, mode="wb", compresslevel=6, mtime=0
    ) as out:
        for i in range(count):
            if stop():
                return
            out.write((DEST / f"trial-{i:04d}.json").read_bytes())
    with gzip.open(tmp, "rb") as f:
        for i in range(count):
            assert f.readline() == (DEST / f"trial-{i:04d}.json").read_bytes()
        assert not f.read(1)
    if target.exists():
        assert digest(target) == digest(tmp)
    else:
        tmp.replace(target)
    print("Finished", count, digest(target), target.stat().st_size, flush=True)


class NoPool:
    """Keep the local process single-threaded."""

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    map = staticmethod(map)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
