"""Gather the parts of one run of `longpaths`: one main path of each mirror pair, and the counts.

    python experiments/long_paths/collect.py OUT.jsonl COUNTS.json MINROWS PART.txt [PART.txt ...]

The lister writes a main path in the reading direction whose first half has at least the value of its last half,
and in both when the two are equal; here the smaller of the text and its mirror image is kept, once.  OUT.jsonl
gets the main paths of MINROWS rows or more ({"route", "rows", "value"}; the shorter ones are counted only).

Every part must be there once, from the same run, and its lines must agree with its receipt PART.txt.json (the
number of main paths for every number of rows and value class); no main path may be listed twice.  Otherwise
nothing is written.  COUNTS.json.parts.jsonl gets one line for each part with its counts and checksum.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from superperm.routes import mirror  # noqa: E402


def read_part(f):
    """The lines of one part, checked against its receipt: the same number of main paths for every number of
    rows and value class as the lister counted when it wrote them.  A part cut short or swapped fails here."""
    info = json.loads(Path(f + ".json").read_text())
    raw = Path(f).read_bytes()
    assert raw == b"" or raw.endswith(b"\n"), f"{f}: last line is cut"
    lines, hist = [], {}
    for line in raw.decode().splitlines():
        text, rows, value = line.split()
        rows, value = int(rows), int(value)
        assert value >= info["vmin"] and rows <= info["mmax"], f"{f}: {line}"
        key = (rows, info["vmin"] + (5 if value > info["vmin"] else 0))
        hist[key] = hist.get(key, 0) + 1
        lines.append((text, rows, value))
    want = {(r, v): p for r, v, _, p in info["counts"] if p}
    assert hist == want, f"{f}: the lines do not match the receipt"
    assert len(lines) == info["passed"] == sum(want.values()), f"{f}: {len(lines)} lines, receipt {info['passed']}"
    info["lines"] = len(lines)
    info["sha256"] = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    return lines, info


def gather(parts):
    seen, info, directed = {}, [], set()
    for f in parts:
        lines, i = read_part(f)
        info.append(i)
        for text, rows, value in lines:
            assert text not in directed, f"{f}: {text} is listed twice"
            directed.add(text)
            m = mirror(text)
            seen[min(text, m)] = (rows, value, text == m)
    return seen, info


if __name__ == "__main__":
    out, counts, minrows, parts = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
    seen, info = gather(parts)
    first = info[0]
    assert sorted(i["part"] for i in info) == list(range(first["nparts"])), "parts missing"
    keys = ("mmax", "vmin", "nparts", "split", "tests", "slack", "window")
    assert all([i[k] for k in keys] == [first[k] for k in keys] for i in info), "parts of different runs"
    by_rows = {}
    for i in info:
        for rows, value, listed, passed in i["counts"]:
            c = by_rows.setdefault(rows, {"rows": rows, "listed": 0, "pass": 0, "different": 0, "palindromes": 0})
            c["listed"] += listed
            c["pass"] += passed
    with open(out, "w") as fh:
        for text, (rows, value, pal) in sorted(seen.items(), key=lambda kv: (kv[1][0], kv[0])):
            by_rows[rows]["different"] += 1
            by_rows[rows]["palindromes"] += pal
            if rows >= minrows:
                fh.write(json.dumps({"route": text, "rows": rows, "value": value}) + "\n")
    summary = {k: first[k] for k in ("mmax", "vmin", "tests", "slack", "window", "nparts", "split")}
    summary.update(steps=sum(i["steps"] for i in info), window_steps=sum(i["window_steps"] for i in info),
                   seconds=round(sum(i["seconds"] for i in info)), different=len(seen),
                   by_rows=[by_rows[r] for r in sorted(by_rows)])
    Path(counts).write_text(json.dumps(summary, indent=1) + "\n")
    # one line for each part: what the lister counted and the checksum of what it wrote
    info.sort(key=lambda i: i["part"])
    Path(counts + ".parts.jsonl").write_text("".join(json.dumps(
        {k: i[k] for k in ("part", "steps", "window_steps", "listed", "passed", "lines", "seconds", "sha256")}) + "\n"
        for i in info))
    print(summary["steps"], "steps,", len(seen), "different main paths,", summary["seconds"], "core-seconds")
