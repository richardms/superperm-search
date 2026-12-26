"""Check earlier whole-loop negatives for the 59–70 row samples of #143.

Run with no arguments for archive counts or pass sample_parts.py JSONL files
(plain or gzip) for matches. One line per route up to reversal. An unmatched
route has no verdict from this comparison. These sources cover selected
families only. The counts say nothing about the rest of the interval.
"""
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from superperm.routes import mirror, parse  # noqa: E402

SOURCES = {
    "long_palindromes/verdicts_pure": 102,
    "powers/verdicts_squares_rows_of_5": 105,
    "powers/verdicts_three_and_more_copies": 105,
    "near_palindromes/cases_5904": 132,
}


def records(path):
    with (gzip.open(path, "rt") if path.suffix == ".gz" else path.open()) as f:
        yield from map(json.loads, f)


def prior():
    sources = {}
    for name, issue in SOURCES.items():
        for d in records(ROOT / "data" / (name + ".jsonl.gz")):
            if d["value"] != 20 or d["result"] != "dead" or d.get("count", 0) != 0:
                continue
            s = d["route"]
            rows = parse(s)
            if not 59 <= len(rows) <= 70 or s.endswith("]"):
                continue
            if all(n in (6, 5, 4, 3) and j in ("", "321", "4321", "312", "231", "132", "213")
                   for n, j in rows):
                sources.setdefault(min(s, mirror(s)), set()).add(issue)
    return sources


def matches(paths, sources):
    seen = set()
    for path in paths:
        for d in records(path):
            s = d["route"]
            key = min(s, mirror(s))
            if key in sources and key not in seen:
                seen.add(key)
                yield {"route": s, "issues": sorted(sources[key])}


if __name__ == "__main__":
    sources = prior()
    if len(sys.argv) == 1:
        narrow = sum(all(n != 5 and j in ("", "321", "4321") for n, j in parse(s)) for s in sources)
        print(f"{narrow} record make, {len(sources) - narrow} wider additions, {len(sources)} total")
    else:
        for match in matches(map(Path, sys.argv[1:]), sources):
            print(json.dumps(match))
