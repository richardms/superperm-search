"""Replay every labelled hit, without relying on the mask grouping for rejection."""

import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from resistant.run_arms import arguments, pin
from resistant.recount import ARCHIVE
from replay import check_exact
from run_arms import digest, save
from split_check import initial
import verify as v


def main():
    args, dest, stop = arguments()
    assert not (args.prepare or args.preview) and args.workers == 1
    if stop():
        return
    name = "mixed_first" if args.first_round else "mixed"
    archive = ARCHIVE.with_name(name + ".jsonl.gz") if args.mixed else ARCHIVE
    cache = dest / (name + "-labels" if args.mixed else "labels")
    with gzip.open(archive, "rt") as f:
        labels = sorted({(s, o) for row in f for o, s, *_ in json.loads(row)["hits"]})
    replay_labels(archive, labels, dest, cache, stop)


def replay_labels(archive, labels, dest, cache, stop):
    solver = ROOT / ("treefinish" + v.SUFFIX)
    cache.mkdir(exist_ok=True)
    pin(
        cache / "manifest.json",
        {
            "archive": digest(archive),
            "solver": digest(solver),
            "inputs": {
                f: digest(ROOT / f)
                for f in ("graph.txt", "perm.dat", "donor.in", "verify.py", "resistant/labels.py")
            },
        },
    )
    nodes = []
    with subprocess.Popen(
        [solver], cwd=ROOT, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as proc:
        try:
            for i in range(0, len(labels), 32):
                if stop():
                    return
                path = cache / f"{i:04d}.json"
                batch = labels[i : i + 32]
                if path.exists():
                    rows = json.loads(path.read_bytes())
                else:
                    rows = []
                    for s, o in batch:
                        if stop():
                            return
                        marked, ban, _ = v.check(0, 144, o, s, 20, 20, positive=False)
                        assert initial(marked, ban) is not None
                        request = [
                            1000000,
                            "-",
                            len(marked),
                            len(ban),
                            len(v.donors[0]),
                            *sorted(marked),
                            *sorted(ban),
                            *v.donors[0],
                        ]
                        proc.stdin.write(" ".join(map(str, request)) + "\n")
                        proc.stdin.flush()
                        status, n, *tail = proc.stdout.readline().split()
                        if status != "0":
                            rec = v.finish(0, 144, o, s, 20, cap=1_000_000)
                            assert rec["status"] == {"1": "word", "-1": "capped"}[status]
                            assert rec["nodes"] == int(n)
                            check_exact(s, dict(origin=o, **rec), False)
                            save(
                                dest / ("record.json" if status == "1" else "unresolved.json"),
                                dict(route=s, origin=o, **rec),
                            )
                            print("Check required", rec["status"], flush=True)
                            return
                        assert not tail
                        rows.append([s, o, int(n)])
                    pin(path, rows)
                assert [(s, o) for s, o, n in rows] == batch and all(
                    0 <= n <= 1000000 for _, _, n in rows
                )
                nodes.extend(n for _, _, n in rows)
        finally:
            proc.stdin.close()
            assert proc.wait(timeout=10) == 0
    assert len(nodes) == len(labels)
    print(
        "Verified dead",
        len(labels),
        "labelled cases, total nodes",
        sum(nodes),
        "maximum",
        max(nodes),
        flush=True,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
