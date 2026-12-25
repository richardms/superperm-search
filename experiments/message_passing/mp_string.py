"""The string of the last FOUND line of a beam.cpp log, built and checked (issue 130).

    python experiments/message_passing/mp_string.py TEXT LOG [OUT.jsonl]

TEXT is the main path that the problem file was made from (mp_problem.py beam).  The row numbers of the FOUND line are
turned back into 2-cycle numbers, the string is built with superperm.routes.build_string, which checks that it holds
every permutation, and with OUT the result is appended there.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mp_problem import problem  # noqa: E402
from superperm.routes import build_string  # noqa: E402


def string_of(text: str, rows_used, n: int = 7):
    """(2-cycle numbers, string or None)"""
    _, _, use = problem(text, n)
    loops = sorted(use[i] for i in rows_used)
    return loops, build_string(text, loops, n, 0)


if __name__ == "__main__":
    text, log = sys.argv[1], sys.argv[2]
    found = [x for x in open(log) if x.startswith("FOUND")]
    if not found:
        raise SystemExit("no FOUND line")
    line = found[-1].split(")", 1)[1] if "(" in found[-1] else found[-1][len("FOUND"):]
    rows_used = [int(w) for w in line.split()]
    loops, s = string_of(text, rows_used)
    print(text, len(loops), "loops:", f"a string of {len(s)} letters" if s else "NO STRING")
    if s and len(sys.argv) > 3:
        with open(sys.argv[3], "a") as fh:
            fh.write(json.dumps(dict(route=text, length=len(s), loops=loops, string=s)) + "\n")
