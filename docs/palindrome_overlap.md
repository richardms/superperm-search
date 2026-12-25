# Palindrome counts for the seven-symbol search through 40 rows

[Issue #109](https://github.com/richardms/superperm-search/issues/109) drops the symmetry requirement and allows only rows of 6, 4 or 3, joined by 321 or [4321]. The first list in [#102](https://github.com/richardms/superperm-search/issues/102) also tries a **central row of 2**. Remove those paths before comparing. Parse the rows first, since the join [4321] itself contains the digit 2.

These are counts of distinct palindrome texts of value at least 15 and divisible by 5. A pass means every off-path 1-cycle belongs to a whole 2-cycle meeting the path at most once. Open cases are passes without a decision for an unrestricted whole-2-cycle finish in the [pinned archive](https://github.com/richardms/superperm-search/blob/0854a35116c5ceb6e9c1f973af2cb8f02f5dc459/data/long_palindromes/verdicts_pure.jsonl.gz).

| Maximum rows | Family | Listed | Pass | Open |
|---:|---|---:|---:|---:|
| 36 | #102 first list | 47 | 41 | 13 |
| 36 | Also in #109 | 40 | 34 | 12 |
| 36 | With a central 2 | 7 | 7 | 1 |
| 40 | #102 first list | 215 | 155 | 14 |
| 40 | Also in #109 | 184 | 136 | 13 |
| 40 | With a central 2 | 31 | 19 | 1 |

For example, `6666466646646662666466466646666` has 31 rows and remains open in #102. Its central 2 puts it outside #109. The other 13 open paths through 40 rows are in both families.

A separate forward traversal starting at 1234567 matched the filtered sets text for text, both before and after the first test. Among the 209,448 passing texts through 40 rows in #109, 136 equal their mirror. The two joins are self-mirror, so reversal pairs the others. That gives (209,448 + 136) / 2 = **104,792** representatives. This counts candidates and makes no new exclusion.

## Reproduce the reference counts

Run the following from the repository root at [0854a35](https://github.com/richardms/superperm-search/tree/0854a35116c5ceb6e9c1f973af2cb8f02f5dc459) on the research branch with NumPy available. The [Python lister](https://github.com/richardms/superperm-search/blob/0854a35116c5ceb6e9c1f973af2cb8f02f5dc459/experiments/mirror_finish/list_paths.py) takes a half-length bound. Filter the full length as a central row can add one more row.

```python
import gzip
import json
from experiments.mirror_finish import list_paths
from superperm.routes import parse

paths = set()
list_paths.grow(20, 15, ["321", "4321"], [6, 4, 3], lambda t, v: paths.add(t))
with gzip.open("data/long_palindromes/verdicts_pure.jsonl.gz", "rt") as f:
    passed = {r["route"]: r["result"] for r in map(json.loads, f) if r["rows"] <= 40}

for limit in (36, 40):
    listed = {t for t in paths if len(parse(t)) <= limit}
    strict = {t for t in listed if all(d in (6, 4, 3) for d, _ in parse(t))}
    for group in (listed, strict, listed - strict):
        hits = group & passed.keys()
        print(limit, len(group), len(hits), sum(passed[t] == "open" for t in hits))
```
