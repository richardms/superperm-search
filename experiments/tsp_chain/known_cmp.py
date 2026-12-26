"""Compare harvested strings of one length with the published strings of 5,905 (up to relabelling and reversal).
Reads data/known/5905 and any further folders given.
usage: known_cmp.py DISTINCT_FILE LENGTH [FOLDER ...]"""
import collections
import glob
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from superperm.corpus import canonical  # noqa: E402

files = [str(ROOT / "data" / "n7_5905_rebuilt_from_teodorescu_kernel.txt")]
for folder in [str(ROOT / "data" / "known" / "5905")] + sys.argv[3:]:
    files += sorted(glob.glob(folder + "/*.txt"))
known = {}
for fn in files:
    s = "".join(c for c in open(fn).read() if c in "1234567")
    if len(s) == 5905:
        known[canonical(s)] = fn.split("/")[-1]
print("published 5,905 strings read:", len(known))
L, hit, n = int(sys.argv[2]), collections.Counter(), 0
for line in open(sys.argv[1]):
    a = line.split()
    if int(a[0]) != L:
        continue
    n += 1
    c = canonical(a[-1])
    if c in known:
        hit[known[c]] += 1
print("harvested at", L, ":", n, "| equal to a published string:", sum(hit.values()), dict(hit))
