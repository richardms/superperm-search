"""Group seven-symbol paths for unrestricted whole-loop finishing (#135).

    python experiments/every_path/loop_groups.py kept.jsonl > groups.jsonl

Use canon.py output. Each output line lists one group, with routes written in
the direction used for the comparison. Take the first route for a trial run.
Reversal may rename symbols. Do not transfer a fixed barred symbol, a timeout
or a partial search. Check any witness with build_string on each aligned route.
This grouping makes no claim about mixed parts or the number of distinct strings.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.kernel import tables  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402


def signature(text):
    """Same score, same roots and same available loops give identical options.

    Each loop can hang at one of its six 1-cycles and brings the other five.
    The occupied set determines the permitted attachments and remaining cover.
    Connectivity to that set also depends only on these options.
    """
    t = tables(7)
    path = lay(text)
    if path is None or not path.cycles or text.endswith("]"):
        raise ValueError(f"invalid main path: {text}")
    on = np.zeros(t.n_cycles, bool)
    on[path.cycles] = True
    usable = on[t.tc_cycles].sum(axis=1) <= 1
    usable[list(path.forbidden)] = False
    return path.score, np.packbits(on).tobytes(), np.packbits(usable).tobytes()


def groups(routes):
    by = {}
    for text in routes:
        # Compare exact masks in both directions, starting at 1234567.
        key, aligned = min((signature(t), t) for t in (text, mirror(text)))
        by.setdefault(key, []).append(aligned)
    return by.values()


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        for group in groups(json.loads(line)["route"] for line in f):
            print(json.dumps(group))
