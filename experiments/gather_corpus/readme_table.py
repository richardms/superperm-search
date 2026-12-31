"""Write the tables of techniques in data/corpus/README.md from data/corpus/index.jsonl and collections.json.

usage: readme_table.py          run it after gather.py and families.py, or after bulk.py build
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


def packed() -> str:
    rows = []
    for c in json.loads((CORPUS / "collections.json").read_text())["collections"]:
        lengths = [int(k) for k in c["by_length"]]
        span = f"{min(lengths):,}" + (f" to {max(lengths):,}" if len(lengths) > 1 else "")
        issues = ", ".join(f"[{i}](https://github.com/richardms/superperm-search/issues/{i})" for i in c["issues"])
        rows.append([c["n"], f"`{c['technique']}`", c["how"], issues, span, f"{c['count']:,}", c["published"] or "",
                     c["relation"]])
    return "".join("| " + " | ".join(map(str, r)) + " |\n" for r in rows)


if __name__ == "__main__":
    path = CORPUS / "README.md"
    head, rest = re.split(r"(?<=\|---\|---\|---\|---\|---\|---\|---\|---\|---\|---\|---\|\n)", path.read_text(), maxsplit=1)
    text = head + table() + rest[rest.index("\nA string that several"):]
    head, rest = re.split(r"(?<=\| n \| `technique` \| How \| Issue \| Letters \| Strings \| Published \| Relation \|\n"
                          r"\|---\|---\|---\|---\|---\|---\|---\|---\|\n)", text, maxsplit=1)
    path.write_text(head + packed() + rest[rest.index("\nThe packed files"):])
