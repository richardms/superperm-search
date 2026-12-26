"""Print the tables of docs/mirror_finish.md from data/mirror_finish/ (verdicts and strings), as Markdown.

usage: summary.py
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data" / "mirror_finish"
FAMILY = {"plain": "plain mirror pairs", "one": "one symbol barred in loops", "two": "two symbols barred in loops"}
LENGTH = {5: "5,907", 10: "5,906", 15: "5,905", 20: "5,904"}


def band(rows: int) -> str:
    return "up to 19" if rows <= 19 else "20 to 26" if rows <= 26 else "27 to 35" if rows <= 35 else "36 to 52"


if __name__ == "__main__":
    verdicts = [json.loads(line) for line in gzip.open(DATA / "verdicts.jsonl.gz", "rt")]
    strings = [json.loads(line) for line in open(DATA / "strings_mirror.jsonl")]
    print("| string | family | rows | main paths | cases | finished | proved dead | open |")
    print("|---|---|---|---|---|---|---|---|")
    cells: dict[tuple, dict] = {}
    for r in verdicts:
        key = (-r["value"], r["family"], band(r["rows"]))
        cell = cells.setdefault(key, dict(paths=set(), works=0, dead=0, open=0))
        cell["paths"].add(r["route"])
        cell[r["result"]] += 1
    order = {"up to 19": 0, "20 to 26": 1, "27 to 35": 2, "36 to 52": 3}
    for key in sorted(cells, key=lambda k: (k[0], k[1], order[k[2]])):
        c = cells[key]
        total = c["works"] + c["dead"] + c["open"]
        print(f"| {LENGTH.get(-key[0], -key[0])} | {FAMILY[key[1]]} | {key[2]} | {len(c['paths']):,} | {total:,} | {c['works']:,} | {c['dead']:,} | {c['open']:,} |")
    print()
    print("| string | main path | rows | barred in loops | strings | known before |")
    print("|---|---|---|---|---|---|")
    groups: dict[tuple, dict] = {}
    for r in strings:
        g = groups.setdefault((r["length"], r["rows"], r["route"]), dict(still=set(), n=0, known=0))
        g["still"].add(" and ".join(str(z) for z in r["never_hop"]) or "none barred")
        g["n"] += 1
        g["known"] += bool(r["known_before"])
    for (length, rows, route), g in sorted(groups.items()):
        print(f"| {length:,} | `{route}` | {rows} | {'; '.join(sorted(g['still']))} | {g['n']} | {g['known']} |")
    print()
    new = [r for r in strings if not r["known_before"]]
    for length in sorted({r["length"] for r in strings}):
        mine = [r for r in new if r["length"] == length]
        print(f"{length:,}: {len(mine)} new strings on {len({r['route'] for r in mine})} main paths")
