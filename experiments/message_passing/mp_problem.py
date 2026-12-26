"""Problem files for the message-passing tools of issue 130 (estimate.cpp, count.cpp, beam.cpp).

    python experiments/message_passing/mp_problem.py beam TEXT OUT [--n 6]
    python experiments/message_passing/mp_problem.py many OUT TEXT [TEXT ...] [--n 6]
    python experiments/message_passing/mp_problem.py many OUT --jsonl FILE [--n 6]      (lines with route)

The usable loops are those of experiments/chain_parts/parts.py tree_problem: whole 2-cycles that meet the main path
at most once and are not barred by it.  `beam` writes "V L", the flags of the 1-cycles (1 = on the main path) and one
row of vertex numbers for each usable loop; `many` writes the same with a header "NAME V L R" for every main path
(R = n - 1 vertices in a loop), for estimate.cpp and count.cpp.  Main paths that fail the first test are left out.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "chain_parts"))

import parts  # noqa: E402
from superperm.routes import lay  # noqa: E402


def problem(text: str, n: int = 7):
    """(flags of the vertices, rows of the usable loops, their 2-cycle numbers) or None if the first test fails"""
    k = lay(text, n, 0)
    if k is None:
        return None
    pr = parts.tree_problem(k, (), (), n)
    if pr is None:
        return None
    rows, use, on = pr
    return [int(x) for x in on], [[int(v) for v in r] for r in rows], [int(q) for q in use]


def body(on, rows) -> str:
    return " ".join(map(str, on)) + "\n" + "".join(" ".join(map(str, r)) + "\n" for r in rows)


def write_beam(text: str, out: str, n: int = 7) -> int:
    pr = problem(text, n)
    if pr is None:
        raise SystemExit(f"{text} fails the first test")
    on, rows, _ = pr
    with open(out, "w") as fh:
        fh.write(f"{len(on)} {len(rows)}\n" + body(on, rows))
    return (len(on) - sum(on)) // (n - 2)


def write_many(texts, out: str, n: int = 7) -> int:
    k = 0
    with open(out, "w") as fh:
        for text in texts:
            pr = problem(text, n)
            if pr is None:
                continue
            on, rows, _ = pr
            fh.write(f"{text} {len(on)} {len(rows)} {n - 1}\n" + body(on, rows))
            k += 1
    return k


if __name__ == "__main__":
    args = sys.argv[1:]
    n = 7
    if "--n" in args:
        i = args.index("--n")
        n = int(args[i + 1])
        del args[i:i + 2]
    if args[0] == "beam":
        print(write_beam(args[1], args[2], n), "loops to place")
    else:
        texts = [json.loads(x)["route"] for x in open(args[3])] if args[2] == "--jsonl" else args[2:]
        print(write_many(texts, args[1], n), "main paths written")
