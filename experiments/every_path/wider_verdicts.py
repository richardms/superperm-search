"""Find unrestricted negatives among the wider value-15 paths left by settle (#135).

Run python experiments/every_path/wider_verdicts.py > matches.jsonl
Each line gives a stored target and a completed source, both with their aligned
reading for comparison. First matching archive wins. No barred verdicts or
timeouts are transferred. An absent path remains undecided by this check.
"""
import gzip
import json
from pathlib import Path

from loop_groups import mirror, signature

DATA = Path(__file__).resolve().parents[2] / "data"
WIDER = "wider_make/verdicts_value15_30_to_38_rows.jsonl.gz"
ARCHIVES = (
    "near_palindromes/value15_left_open_by_settle.jsonl.gz",
    "sat_finish/mirror_value15_any_finish.jsonl.gz",
    "sat_finish/step_up.jsonl",
    WIDER,
)


def records(name):
    path = DATA / name
    with (gzip.open(path, "rt") if name.endswith(".gz") else path.open()) as f:
        yield from map(json.loads, f)


def readings(route):
    yield route
    reverse = mirror(route)
    if reverse != route:
        yield reverse


def matches():
    dead = {}
    for name in ARCHIVES:
        field = "settle" if name == WIDER else "result"
        for d in records(name):
            if d[field] != "dead" or d["rows"] > 38:
                continue
            for s in readings(d["route"]):
                dead.setdefault(signature(s), (name, d["route"], s))

    for d in records(WIDER):
        if d["settle"] != "open":
            continue
        hits = []
        for t in readings(d["route"]):
            hit = dead.get(signature(t))
            if hit:
                name, source, s = hit
                hits.append((ARCHIVES.index(name), source, s, t))
        if hits:
            index, source, s, t = min(hits)
            yield dict(route=d["route"], aligned=t, archive=ARCHIVES[index], source=source, source_aligned=s)


if __name__ == "__main__":
    for match in matches():
        print(json.dumps(match))
