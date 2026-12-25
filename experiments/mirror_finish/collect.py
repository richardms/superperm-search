"""Collect the strings found by run_list.py into one file, checked again and compared with every stored string.

usage: collect.py OUT.jsonl RESULTS.jsonl [MORE.jsonl ...]
Every string is checked with the evaluator, tested for being its own mirror image, and looked up (in canonical
form: the smaller of the string and its reverse, renamed to start 1234567) in data/corpus, data/known,
data/tsp_chain and the string files of the other experiments (everything under data/ but data/mirror_finish).
"""
from __future__ import annotations

import glob
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT))
from superperm.corpus import canonical  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import lay  # noqa: E402
from finish import renamed  # noqa: E402


def stored(skip=()) -> set:
    """canonical forms of every stored string of seven symbols"""
    known = set()

    def add(token):
        if len(token) > 5000 and token.isdigit():
            known.add(canonical(token))

    data = ROOT / "data"
    files = [f for f in glob.glob(str(data / "**" / "*"), recursive=True)
             if Path(f).is_file() and Path(f) not in skip and Path(f).parent.name != "mirror_finish"]
    for f in files:
        op = gzip.open if f.endswith(".gz") else open
        try:
            for line in op(f, "rt"):
                line = line.strip()
                if not line:
                    continue
                if line[0] == "{":
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    for v in r.values():
                        if isinstance(v, str):
                            add(v)
                else:
                    for token in line.replace(",", " ").split():
                        add(token)
        except (UnicodeDecodeError, OSError):
            continue
    return known


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    known = stored(skip={out})
    seen, rows = set(), []
    for path in sys.argv[2:]:
        for line in open(path):
            r = json.loads(line)
            if r.get("result") != "works":
                continue
            w = r["string"]
            c = canonical(w)
            if c in seen:
                continue
            seen.add(c)
            assert is_superpermutation(w, 7) and len(w) == r["length"]
            L = lay(r["route"], 7, 0)
            still = r.get("still") or []
            still = [still] if isinstance(still, int) else sorted(still)
            rows.append(dict(length=len(w), route=r["route"], rows=len(L.rows), value=L.score, never_hop=still,
                             mirror=renamed(w) == renamed(w[::-1]), known_before=c in known, steps=r["nodes"],
                             loops=sorted(r["loops"]), string=w))
    rows.sort(key=lambda r: (r["length"], r["rows"], r["route"], r["never_hop"]))
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    by = {}
    for r in rows:
        by.setdefault(r["length"], []).append(r)
    for length, rs in sorted(by.items()):
        print(length, "| strings", len(rs), "| main paths", len({r["route"] for r in rs}), "| known before", sum(r["known_before"] for r in rs),
              "| own mirror image", sum(r["mirror"] for r in rs))
