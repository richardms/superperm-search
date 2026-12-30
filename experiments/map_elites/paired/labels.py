"""Exact replay of each distinct observed spelling at its recorded origin."""

import gzip
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paired.plan import arguments
from paired.recount import ARCHIVE, FINGERPRINTS
from resistant.labels import replay_labels
from run_arms import digest
from resistant.run_arms import pin


def main():
    _, dest, stop = arguments()
    if stop():
        return
    dest.mkdir(parents=True, exist_ok=True)
    summaries = {}
    labels = set()
    for name, expected in FINGERPRINTS.items():
        path = ARCHIVE / (name + "_pairs.gz")
        assert digest(path) == expected
        summaries[name] = expected
        with gzip.open(path, "rt") as f:
            labels.update((s.split()[-1], 0) for s in f if s.startswith("W "))
    manifest = dest / "pair-archives.json"
    pin(manifest, summaries)
    replay_labels(manifest, sorted(labels), dest, dest / "pair-labels", stop)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
