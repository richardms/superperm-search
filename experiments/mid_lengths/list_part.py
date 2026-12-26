"""One part of the complete list of main paths of the record's make (rows of 6, 4 and 3, joins 321 and [4321]) of
value VMIN or more up to MMAX rows (experiments/every_path/allpaths.py), keeping only what issue 147 decides: the
main paths that pass the first test and have at least MINROWS rows, one of each mirror pair (the text that is not
larger than its mirror image).  OUT.counts.json holds the part's counts as allpaths.py writes them.

    python experiments/mid_lengths/list_part.py MMAX VMIN MINROWS PART NPARTS OUT.jsonl [SPLIT [ROOM]]

ROOM (default 6,000,000) is how many passers (all row counts, both directions) the part may hold; a part with
more stops with "more main paths than room" and is listed again with more room (part 27 of the 128 parts to 50
rows had more than 6,000,000).
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for sub in ("experiments/every_path", "experiments/powers", ""):
    sys.path.insert(0, str(ROOT / sub))
import allpaths  # noqa: E402
from powers import join_codes  # noqa: E402
from superperm.routes import mirror  # noqa: E402

mmax, vmin, minrows, part, nparts, out = (int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]),
                                          int(sys.argv[5]), sys.argv[6])
split = int(sys.argv[7]) if len(sys.argv) > 7 else allpaths.SPLIT
room = int(sys.argv[8]) if len(sys.argv) > 8 else 6_000_000
joins, rows = join_codes("321,4321"), [6, 4, 3]
t0 = time.time()
gain = allpaths.gains(joins, rows, mmax)
found, hist, nodes = allpaths.grow(mmax, vmin, joins, rows, part, nparts, gain=gain, room=room, split_at=split)
kept = 0
with open(out, "w") as fh:
    for text, value, nrows, good in found:
        if good and nrows >= minrows:
            m = mirror(text)
            if text <= m:
                fh.write(json.dumps({"route": text, "rows": nrows, "value": value, "palindrome": text == m}) + "\n")
                kept += 1
with open(out + ".counts.json", "w") as fh:
    json.dump({"mmax": mmax, "vmin": vmin, "joins": joins, "rows": rows, "part": part, "nparts": nparts, "split": split,
               "nodes": int(nodes), "seconds": round(time.time() - t0, 1), "gain": gain, "kept": kept,
               "counts": [[m, v, a, b] for (m, v), (a, b) in sorted(hist.items())]}, fh)
print(f"part {part} of {nparts}: {nodes} nodes, {sum(b for _, b in hist.values())} pass, {kept} kept, "
      f"{time.time() - t0:.0f} s", flush=True)
