"""One main path from each pair (main path, its mirror image).

    python experiments/every_path/canon.py OUT.jsonl PART.jsonl [PART.jsonl ...]

The lister writes every main path in both reading directions.  Here the main paths that pass the first test are
read, each is paired with the mirror image of its text, and the smaller text of the two is kept (a main path that
is its own mirror image is kept once, with "palindrome": true).  A main path whose mirror image is missing from
the parts stops the run: the list would not be complete.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from superperm.routes import mirror  # noqa: E402


def canon(rows):
    """rows: dicts with route, rows, value.  Returns the kept ones, sorted by rows, value, text."""
    by = {r["route"]: r for r in rows}
    kept = []
    for text, r in by.items():
        other = mirror(text)
        assert other in by, f"the mirror image of {text} is not in the list"
        if text <= other:
            kept.append(dict(route=text, rows=r["rows"], value=r["value"], palindrome=(text == other)))
    kept.sort(key=lambda r: (r["rows"], r["value"], r["route"]))
    return kept


if __name__ == "__main__":
    rows = []
    for name in sys.argv[2:]:
        with open(name) as fh:
            rows += [r for r in map(json.loads, fh) if r.get("first_test", True)]
    kept = canon(rows)
    with open(sys.argv[1], "w") as fh:
        for r in kept:
            fh.write(json.dumps(r) + "\n")
    print(f"{len(rows)} main paths pass the first test, {len(kept)} kept, "
          f"{sum(r['palindrome'] for r in kept)} are their own mirror image", flush=True)
