"""Check both directions of every retained spelling, including rediscoveries."""

import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from resistant.labels import replay_labels
from resistant.run_arms import arguments
from replay import mirror
from splices.run_arms import EVIDENCE


def main():
    args, dest, stop = arguments()
    assert not (args.prepare or args.preview or args.mixed) and args.workers == 1
    if stop():
        return
    archive = json.loads(gzip.decompress(EVIDENCE.read_bytes()))
    assert len(archive["parts"]) == 38
    words = {hit[-1] for part in archive["parts"] for hit in part["hits"]}
    labels = sorted((s, 0) for s in words | set(map(mirror, words)))
    replay_labels(EVIDENCE, labels, dest, dest / "splice-labels", stop)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
