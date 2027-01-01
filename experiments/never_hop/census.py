"""Count the never-hopping symbols in every stored family of strings, and describe what is left of a string
when a never-hopping symbol is deleted.  Prints the two Markdown tables of docs/never_hop.md.

usage: census.py [EXTRA_5905_FOLDER] [ALL_N6_OPTIMA.txt.xz]
       EXTRA_5905_FOLDER: a folder with all published strings of 5,905 (85 files in data/known/5905)
"""
from __future__ import annotations

import collections
import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hops import less, never_hopping, read  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def families(extra_5905: str | None, n6: str | None) -> list[tuple[str, int, list[str]]]:
    d = ROOT / "data"
    rec = sorted({s for f in glob.glob(str(d / "known" / "5905" / "*")) for s in read(f, 7)})
    if extra_5905:
        rec = sorted({s for f in glob.glob(extra_5905.rstrip("/") + "/*") for s in read(f, 7)})
    out = [("5,905, published" + (" (all)" if extra_5905 else " (stored)"), 7, rec),
           ("5,906 of the record's kind (issue 50)", 7, read(str(d / "between_ends" / "strings_5906_record_type.jsonl.gz"), 7)),
           ("5,906, Egan", 7, read(str(d / "known" / "egan_7_5906_all83.txt"), 7))]
    mirror = [json.loads(line) for line in open(d / "mirror_finish" / "strings_mirror.jsonl")]
    out.append(("5,906, new in issue 70", 7, [r["string"] for r in mirror if r["length"] == 5906 and not r["known_before"]]))
    out.append(("5,907, stored (one main path)", 7, [s for s in read(str(d / "corpus" / "first_corpus" / "strings_5907.txt"), 7) if len(s) == 5907]))
    out.append(("5,907, new in issue 70", 7, [r["string"] for r in mirror if r["length"] == 5907]))
    out.append(("5,908, stored (one main path)", 7, [s for s in read(str(d / "corpus" / "first_corpus" / "strings_5908.txt"), 7) if len(s) == 5908]))
    out.append(("5,912, built from an 872", 7, read(str(d / "known" / "5912-derived-from-872.txt"), 7)))
    out.append(("5,913, textbook", 7, read(str(d / "known" / "5913-palindromic.txt"), 7)))
    if n6:
        out.append(("six symbols, all 45,116 of 872", 6, read(n6, 6)))
    return out


if __name__ == "__main__":
    fams = families(sys.argv[1] if len(sys.argv) > 1 else None, sys.argv[2] if len(sys.argv) > 2 else None)
    print("| Family | Strings | No symbol | One | Two | More |")
    print("|---|---|---|---|---|---|")
    for name, n, strings in fams:
        c = collections.Counter(len(never_hopping(s, n)) for s in strings)
        more = sum(v for k, v in c.items() if k > 2)
        print(f"| {name} | {len(strings):,} | {c.get(0, 0):,} | {c.get(1, 0):,} | {c.get(2, 0):,} | {more:,} |")
    print()
    print("| Family | (string, symbol) pairs | Letters left | Times the symbol stood | Arrangements of the rest: times each occurs |")
    print("|---|---|---|---|---|")
    for name, n, strings in fams:
        rows = collections.Counter()
        for s in strings:
            zs = never_hopping(s, n)
            if len(zs) > 2:
                continue
            for z in zs:
                d = less(s, z, n)
                rows[(d["length"], d["count"], json.dumps(d["times"]))] += 1
        for (length, count, times), k in sorted(rows.items(), key=lambda kv: -kv[1])[:4]:
            t = ", ".join(f"{v} occur {a} times" for a, v in json.loads(times).items())
            print(f"| {name} | {k:,} | {length:,} | {count} | {t} |")
