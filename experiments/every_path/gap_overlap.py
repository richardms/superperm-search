"""Prior unrestricted whole-loop negatives for the value-10 gap (#140).

Run with no arguments for the cross-check, or pass allpaths JSONL files
to print matching route texts and their sources. Never modify the samples.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments" / "chain_parts"))
from closed_chains import turns  # noqa: E402
from superperm.routes import lay, mirror, parse  # noqa: E402


def read(name):
    with gzip.open(ROOT / "data" / (name + ".jsonl.gz"), "rt") as f:
        yield from map(json.loads, f)


def prior():
    """Keys are route texts up to reversal. Keep only passes of the first test."""
    pal = {d["route"]: d["result"] for d in read("long_palindromes/verdicts_pure_value10")
           if 30 <= d["rows"] <= 59 and d["value"] == 10}
    dead = {s for s in pal if pal[s] == "dead"}
    chains = {}
    for d in read("chain_parts/closed_chains_verdicts"):
        if (d["run"] != "alone_with_loops" or d["value"] != 10 or d["stranded"]
                or d["result"] != "dead" or not 30 <= d["rows"] <= 59):
            continue
        text = d["chain"]
        # Cutting at a 321 preserves value. A cut at [4321] would add five.
        for s in turns(text, "321"):
            chains[min(s, mirror(s))] = text
    return pal, dead, chains


def check(pal, dead, chains):
    assert len(pal) == 42591 and len(dead) == 41094 and len(chains) == 38661
    assert len(dead & chains.keys()) == 8
    extra = (pal.keys() & chains.keys()) - dead
    assert len(extra) == 9 and len({chains[s] for s in extra}) == 5
    for s in sorted(extra):
        text = chains[s]
        assert pal[s] == "open" and s == mirror(s)
        a = lay(text)
        assert a.closes and a.score == 10
        # Restore the cut's starting permutation so both paths use the same labels.
        starts = [a.entries[(i + 1) % len(a.rows)] for i, (_, j) in enumerate(parse(text))
                  if j in ("321", "")]
        for cut, start in zip(turns(text, "321"), starts):
            if cut == s:
                b = lay(s, start=start)
                assert b.closes and b.score == 10
                assert set(a.cycles) == set(b.cycles) and a.forbidden == b.forbidden
                break
        else:
            raise AssertionError(s)
        print(s, "from", text)
    print(len(dead | chains.keys()), "distinct dead paths after the first test")


if __name__ == "__main__":
    pal, dead, chains = prior()
    if not sys.argv[1:]:
        check(pal, dead, chains)
    for name in sys.argv[1:]:
        with open(name) as f:
            for row in map(json.loads, f):
                s = row["route"]
                key = min(s, mirror(s))
                if key in dead or key in chains:
                    print(json.dumps(dict(route=s, palindrome_dead=key in dead, dead_chain=chains.get(key))))
