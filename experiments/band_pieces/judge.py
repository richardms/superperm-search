"""Issue 334 (docs/band_pieces.md): decide the candidates that mapl_band left open at its step cap (state -1),
and rebuild any string that works.

    python judge.py OUT.jsonl SAT_SECONDS MAPL_OUTPUT [MAPL_OUTPUT ...]

Lines of mapl: H/W value rows route state steps usable-loops edit.  State 0 is a finished search without a finish
(dead), 1 a finish, -1 the step cap.  Uses superperm.forest.settle, then the SAT finisher (needs numba, python-sat).
"""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments" / "sat_finish")]
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import build_string  # noqa: E402


def decide(route, seconds):
    result, loops, _ = settle(route, 7, 0, 30_000)
    if result == "open":
        from satfin import finish

        answer = finish(route, "full", seconds)
        result, loops = answer["result"], answer.get("loops")
    row = dict(route=route, result=result)
    if result == "works":
        word = build_string(route, loops, 7, 0)
        assert is_superpermutation(word, 7)
        row.update(length=len(word), string=word)
    return row


if __name__ == "__main__":
    out, seconds = sys.argv[1], float(sys.argv[2])
    todo = set()
    for name in sys.argv[3:]:
        for line in open(name):
            v = line.split()
            if v and v[0] in "HW" and v[4] != "0":
                todo.add(v[3])
    count = collections.Counter()
    with open(out, "w") as f:
        for route in sorted(todo):
            row = decide(route, seconds)
            f.write(json.dumps(row) + "\n")
            count[row["result"], row.get("length")] += 1
    print(len(todo), dict(count))
