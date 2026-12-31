"""PC Share control and verification of the local and portable traversal."""

import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paired.plan import arguments, prepare
from paired.worker import sha, HASH
from paired.frontier import inputs, encode, put, run


def main():
    args, dest, stop = arguments()
    if stop():
        return
    if args.mode == "preview":
        run(dest, stop, True, 1, 300, 30000)
        return
    assert args.mode == "prepare"
    dest.mkdir(exist_ok=True, parents=True)
    source = dest / "parents.txt"
    if source.exists():
        assert sha(source.read_bytes()) == HASH
        parents = [s.split()[0] for s in source.read_text().splitlines()]
    else:
        base = prepare(stop)
        if not base:
            return
        parents, _ = base
    queue = inputs(parents)
    data = encode(dict(done=parents, queue=queue))
    put(dest / "frontier.gz", data)
    print("Planned", len(queue), "plus", len(parents), "done", sha(data), flush=True)
    if not stop():
        run(dest, stop, True, 1, 300, 30000)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
