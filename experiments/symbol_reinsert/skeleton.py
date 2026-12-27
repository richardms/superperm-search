"""What is left of a superpermutation when one symbol is taken out (issue 182).

For each symbol z: W is the string without z.  Every arrangement A of the other n-1 symbols must occur in W at
least n-1 times: each of the n-2 permutations with z inside A needs its own occurrence of A (z in a different inner
gap), and the two with z in front of or behind A need at least one more (one occurrence can give both).  `skeleton`
counts how often the arrangements occur (`fewest`, `most`), the windows of W that are arrangements and those that
are not (`waste`), and the runs of consecutive arrangement windows.  Then len(s) = (n-2) + windows + waste + copies
of z, and windows >= (n-1)! (n-1).

    python experiments/symbol_reinsert/skeleton.py STRING_FILE...
"""
from __future__ import annotations

import collections
import json
import sys


def skeleton(s: str, z: str) -> dict:
    W = s.replace(z, "")
    m = len(set(s)) - 1
    is_arrangement = [len(set(W[i:i + m])) == m for i in range(len(W) - m + 1)]
    occ = collections.Counter(W[i:i + m] for i, ok in enumerate(is_arrangement) if ok)
    runs, length = [], 0
    for ok in is_arrangement + [False]:
        if ok:
            length += 1
        elif length:
            runs.append(length)
            length = 0
    return dict(z=z, copies=s.count(z), W=len(W), arrangements=len(occ), fewest=min(occ.values()),
                most=max(occ.values()), windows=sum(is_arrangement), waste=len(is_arrangement) - sum(is_arrangement),
                runs=len(runs), run_lengths=dict(sorted(collections.Counter(runs).items())))


if __name__ == "__main__":
    for path in sys.argv[1:]:
        s = "".join(open(path).read().split())
        for z in sorted(set(s)):
            print(json.dumps(dict(file=path, length=len(s)) | skeleton(s, z)), flush=True)
