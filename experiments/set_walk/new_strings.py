"""Strings from the main paths that the walk tools found and that are not on file.

    python experiments/set_walk/new_strings.py OUT_DIR RESULTS.jsonl ...

RESULTS: files of `same_states.py` (field `walks`) or `run_cuts.py` (field `not_on_file`).  A walk found there
visits the same 1-cycles as a main path on file, so every finish on file of that set finishes it too.  Each
string is built and checked as a superpermutation, and compared with everything stored (up to renaming the
symbols and reading backwards).

Writes OUT_DIR/new_main_paths.jsonl (one line a main path: the main paths on file with the same 1-cycles, the
strings built, how many of them are stored) and, if any string is new, OUT_DIR/new_strings.jsonl and
OUT_DIR/new_strings_<length>.txt.
"""
from __future__ import annotations

import collections
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "experiments" / "group_finish"))

from superperm.corpus import canonical  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import build_string, lay, mirror  # noqa: E402
from run_sets import sets_on_file  # noqa: E402

N = 7


def finishes_on_file() -> dict:
    """{main path: [loops, ...]} from the complete lists of issue 73"""
    out = collections.defaultdict(list)
    for f in sorted((ROOT / "data" / "cross_finish").glob("every_finish_*.jsonl")):
        for line in open(f):
            r = json.loads(line)
            out[r["route"]] += [tuple(sorted(x)) for x in r["finishes"]]
    return out


def found_walks(files):
    """{(start, main path)} of the result files"""
    out = set()
    for f in files:
        for line in open(f):
            r = json.loads(line)
            out |= {tuple(w) for w in (r["not_on_file"] if "not_on_file" in r else r["walks"])}
    return out


def main(out_dir, files):
    from record import stored_strings
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    on_file = sets_on_file()
    texts = {w[3] for walks in on_file.values() for w in walks}
    fin = finishes_on_file()
    by_set = {frozenset(S): sorted({w[3] for w in walks}) for S, walks in on_file.items()}
    stored = stored_strings()
    lines, strings = [], {}
    for start, route in sorted(found_walks(files)):
        if route in texts or mirror(route) in texts:
            continue
        k = lay(route, N, start)
        same = by_set[frozenset(k.cycles)]                   # the main paths on file through the same 1-cycles
        loops = sorted({x for r in same for x in fin.get(r, [])})
        built = []
        for one in loops:
            w = build_string(route, one, N, start)
            assert w is None or is_superpermutation(w, N)
            if w is not None:
                built.append((canonical(w), one))
        new = [(c, one) for c, one in built if c not in stored]
        for c, one in new:
            strings.setdefault(c, (start, route, one))
        lines.append({"route": route, "start": start, "value": k.score, "rows": len(k.rows), "same_1_cycles_as": same,
                      "finishes_on_file": len(loops), "strings": len(built),
                      "lengths": sorted({len(c) for c, _ in built}), "stored_before": len(built) - len(new),
                      "new": [hashlib.sha256(c.encode()).hexdigest()[:16] for c, _ in new]})
    (out_dir / "new_main_paths.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines))
    by_length = collections.defaultdict(list)
    for c in sorted(strings):
        by_length[len(c)].append(c)
    for length, ws in by_length.items():
        (out_dir / f"new_strings_{length}.txt").write_text("".join(w + "\n" for w in ws))
    if strings:
        (out_dir / "new_strings.jsonl").write_text("".join(
            json.dumps({"sha": hashlib.sha256(c.encode()).hexdigest()[:16], "length": len(c), "start": s, "route": r,
                        "loops": list(one)}) + "\n" for c, (s, r, one) in sorted(strings.items())))
    print(len(lines), "main paths not on file;", sum(x["strings"] for x in lines), "strings built,",
          sum(x["stored_before"] for x in lines), "stored before,", len(strings), "new and different:",
          {k: len(v) for k, v in by_length.items()})
    return lines, strings


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
