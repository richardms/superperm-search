"""Write the tables of data/corpus/README.md and FIRST_PART.md from index.jsonl and collections.json.

usage: readme_table.py          run it after gather.py and families.py, or after bulk.py build

Each table stands between `<!-- table: NAME -->` and `<!-- end -->`; the text around it is written by hand.
"""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

CORPUS = Path(__file__).resolve().parents[2] / "data" / "corpus"
LENGTHS = range(5905, 5911)
# symbols -> letters of the shortest known string: change a number here when a record falls
RECORDS = {7: 5905, 8: 46173, 9: 408689, 10: 4034836, 11: 43929494}


def lines(rows) -> str:
    return "".join("| " + " | ".join(map(str, r)) + " |\n" for r in rows)


def links(issues) -> str:
    return ", ".join(f"[{i}](https://github.com/richardms/superperm-search/issues/{i})" for i in issues)


def index() -> list[dict]:
    with open(CORPUS / "index.jsonl") as fh:
        return [json.loads(x) for x in fh]


def packed() -> list[dict]:
    return json.loads((CORPUS / "collections.json").read_text())["collections"]


def span(c: dict) -> str:
    lengths = [int(k) for k in c["by_length"]]
    return f"{min(lengths):,}" + (f" to {max(lengths):,}" if len(lengths) > 1 else "")


def lengths() -> str:
    """Strings of each length in both parts; the seven-symbol ones of more than 5,912 letters in one row."""
    count = collections.Counter((7, e["length"]) for e in index())
    for c in packed():
        for length, k in c["by_length"].items():
            count[c["n"], int(length)] += k
    rows = []
    for n, record in RECORDS.items():
        mine = {length: k for (m, length), k in sorted(count.items()) if m == n}
        for length, k in mine.items():
            if n > 7 or length <= 5912:
                rows.append([n, f"**{length:,}**, the record length" if length == record else f"{length:,}", f"{k:,}"])
        far = {length: k for length, k in mine.items() if n == 7 and length > 5912}
        if far:
            rows.append([n, f"{min(far):,} to {max(far):,}", f"{sum(far.values()):,}"])
        if len(mine) > 1:
            rows.append([n, "all lengths", f"**{sum(mine.values()):,}**"])
    return "| Symbols | Letters | Strings |\n|---|---|---:|\n" + lines(rows)


def ties(c: dict) -> bool:
    return str(RECORDS[c["n"]]) in c["by_length"]


def records() -> str:
    """The collections with strings of record length, and all of more than seven symbols: by number of symbols, the
    largest first."""
    rows = [[c["n"], span(c), f"{c['count']:,}", f"`{c['technique']}`", c["how"], links(c["issues"]), c["published"] or "",
             c["relation"]] for c in sorted(packed(), key=lambda c: (c["n"], -c["count"]))
            if ties(c) or c["n"] > 7]
    return ("| Symbols | Letters | Strings | `technique` | How | Issue | Published | Relation |\n"
            "|---|---|---:|---|---|---|---|---|\n" + lines(rows))


def longer() -> str:
    """The other collections of seven symbols, newest first and the largest of a day first."""
    mine = sorted((c for c in packed() if c["n"] == 7 and not ties(c)), key=lambda c: -c["count"])
    mine.sort(key=lambda c: c["found"], reverse=True)
    rows = [[c["found"], span(c), f"{c['count']:,}", f"`{c['technique']}`", c["how"], links(c["issues"]),
             c["published"] or "", c["relation"]] for c in mine]
    return ("| Found | Letters | Strings | `technique` | How | Issue | Published | Relation |\n"
            "|---|---|---:|---|---|---|---|---|\n" + lines(rows))


def gathered() -> str:
    """The techniques of the gathered strings of the first part."""
    groups = collections.defaultdict(list)
    for e in index():
        if e["file"].startswith("gathered/"):
            groups[e["technique"]].append(e)
    rows = []
    for name, es in sorted(groups.items(), key=lambda g: (min(e["found"] for e in g[1]), -len(g[1]))):
        count = collections.Counter(e["length"] for e in es)
        rows.append([f"`{name}`", es[0]["how"], links(sorted({e["issue"] for e in es if e["issue"]})),
                     *(count[n] or "" for n in LENGTHS), f"{len(es):,}", sum("published_as" in e for e in es) or "",
                     len({e["family"] for e in es})])
    head = ["`technique`", "How", "Issue", *(f"{n:,}" for n in LENGTHS), "All", "Published", "Families"]
    return lines([head]) + "|---" * len(head) + "|\n" + lines(rows)


PAGES = {"README.md": (lengths, records, longer), "FIRST_PART.md": (gathered,)}


def filled(page: str) -> str:
    """The text of a page with its tables written anew."""
    text = (CORPUS / page).read_text()
    for table in PAGES[page]:
        text, k = re.subn(rf"(<!-- table: {table.__name__} -->\n).*?(<!-- end -->)",
                          lambda m: m[1] + "\n" + table() + "\n" + m[2], text, flags=re.S)
        assert k == 1, (page, table.__name__)
    return text


if __name__ == "__main__":
    for page in PAGES:
        (CORPUS / page).write_text(filled(page))
