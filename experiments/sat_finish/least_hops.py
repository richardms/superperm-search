"""How often the least-hopping symbol of each string hops (issue 138), read off the string alone.

A symbol hops at a 2-letter step between neighbouring permutations (experiments/never_hop/hops.py).  At n = 7 a
loop of the symbol z makes z hop 6 times (5 times at n = 6); the main path adds its own hops, so these counts are
total hops in the string, not loops.

usage: least_hops.py N FILE|FOLDER [...]  -> one JSON line per argument: {"file", "strings", "least": {hops: strings}}
Files hold one string per line (first word), plain or .xz/.gz, or JSON lines with a "string" field.  A folder
stands for the different strings of its .txt files (data/known/5905 holds one published string a file).
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "never_hop"))
from hops import hop_counts, read  # noqa: E402


def least(strings: list[str], n: int) -> dict[int, int]:
    """{least hops of a symbol: number of strings}."""
    c = collections.Counter(min(hop_counts(s, n)) for s in strings)
    return dict(sorted(c.items()))


if __name__ == "__main__":
    n = int(sys.argv[1])
    for f in sys.argv[2:]:
        p = Path(f)
        if p.is_dir():
            strings = sorted({s for x in sorted(p.glob("*.txt")) for s in read(str(x), n)})
        else:
            strings = read(f, n)
        print(json.dumps(dict(file=p.name, strings=len(strings), least=least(strings, n))))
