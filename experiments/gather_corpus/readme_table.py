"""Write the table of techniques in data/corpus/README.md from data/corpus/index.jsonl.

usage: readme_table.py          run it after gather.py and families.py
"""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

CORPUS = Path(__file__).resolve().parents[2] / "data" / "corpus"
LENGTHS = range(5905, 5911)


def table() -> str:
    groups = collections.defaultdict(list)
    for x in open(CORPUS / "index.jsonl"):
        e = json.loads(x)
        if e["file"].startswith("gathered/"):
            groups[e["technique"]].append(e)
    rows = []
    for name, es in sorted(groups.items(), key=lambda g: (min(e["found"] for e in g[1]), -len(g[1]))):
        count = collections.Counter(e["length"] for e in es)
        issues = ", ".join(f"[{i}](https://github.com/richardms/superperm-search/issues/{i})"
                           for i in sorted({e["issue"] for e in es if e["issue"]}))
        rows.append([f"`{name}`", es[0]["how"], issues, *(count[n] or "" for n in LENGTHS), f"{len(es):,}",
                     sum("published_as" in e for e in es) or "", len({e["family"] for e in es})])
    return "".join("| " + " | ".join(map(str, r)) + " |\n" for r in rows)


if __name__ == "__main__":
    path = CORPUS / "README.md"
    head, rest = re.split(r"(?<=\|---\|---\|---\|---\|---\|---\|---\|---\|---\|---\|---\|\n)", path.read_text(), maxsplit=1)
    path.write_text(head + table() + rest[rest.index("\nA string that several"):])
