"""CP-SAT (cp_route.py) on the closed chains that decide.py left open.  Appends to OUT.jsonl; a chain is tried
again only if it is not yet decided there.

usage: cp_open.py DECIDED.jsonl OUT.jsonl SECONDS WORKERS [SHARD NSHARDS]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cp_route import cp_settle  # noqa: E402
from superperm.routes import build_string  # noqa: E402

if __name__ == "__main__":
    inp, out, seconds, workers = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4])
    shard, nshards = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, 1)
    todo = [r for r in map(json.loads, open(inp)) if r["any"] == "open"]
    decided = set()
    if os.path.exists(out):
        decided = {(r["unit"], r["k"]) for r in map(json.loads, open(out)) if r["any"] != "open"}
    f = open(out, "a")
    for i, r in enumerate(sorted(todo, key=lambda r: (-r["rows"], r["unit"]))):
        if i % nshards != shard or (r["unit"], r["k"]) in decided:
            continue
        text = r["unit"] * r["k"]
        res, loops, used = cp_settle(text, 7, seconds, workers)
        rec = dict(unit=r["unit"], k=r["k"], rows=r["rows"], classes=r["classes"], V=r["V"], joins=r["joins"],
                   any=res, seconds=used)
        if res == "works":
            w = build_string(text, loops, 7, 0)
            rec["length"], rec["string"] = len(w), w
        f.write(json.dumps(rec) + "\n")
        f.flush()
        print(r["unit"], "x", r["k"], "V", r["V"], res, rec.get("length", ""), f"{used}s", flush=True)
