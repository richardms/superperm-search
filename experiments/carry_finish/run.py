"""Run the carry on every short main path with a known finish and write data/carry_finish/.

1. same value: every main path of 5,906 and 5,907 with at most 40 rows (pool.py), read in both directions,
   with its right end changed (the last 3 rows or fewer replaced by up to 4 rows, three-letter joins); every
   known finish is carried over, first as it is, then with about 20 more loops freed around the change
2. one step up: the same main paths of 5,906 with an end changed so that the value rises to that of 5,905
   (up to 4 rows replaced by up to 14); each is given to the plain exact search with a small limit, and three
   known finishes are carried over

usage: run.py [EXTRA_5905_FOLDER]     about 5 minutes on one core
"""
from __future__ import annotations

import collections
import glob
import gzip
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))
from carry import MainPath, backwards, carry, end_changes  # noqa: E402
from hops import never_hopping  # noqa: E402
from pool import known_finishes  # noqa: E402
from superperm.corpus import canonical, relabel_from_start  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import lay  # noqa: E402

OUT = ROOT / "data" / "carry_finish"


def stored(extra=()) -> set:
    """canonical forms of every stored string of seven symbols (everything under data/ but data/carry_finish)"""
    known = set()

    def add(token):
        if len(token) > 5000 and token.isdigit():
            known.add(canonical(token))

    files = [f for f in glob.glob(str(ROOT / "data" / "**" / "*"), recursive=True)
             if Path(f).is_file() and "carry_finish" not in Path(f).parts]
    for folder in extra:
        files += [f for f in glob.glob(str(Path(folder) / "*")) if Path(f).is_file()]
    for f in files:
        op = gzip.open if f.endswith(".gz") else open
        try:
            for line in op(f, "rt"):
                line = line.strip()
                if line[:1] == "{":
                    try:
                        for v in json.loads(line).values():
                            if isinstance(v, str):
                                add(v)
                    except ValueError:
                        pass
                else:
                    for token in line.replace(",", " ").split():
                        add(token)
        except (UnicodeDecodeError, OSError):
            continue
    return known


def both_readings(K: dict, value: int) -> dict:
    pool = collections.defaultdict(set)
    for text, fs in K.items():
        if lay(text, 7, 0).score != value:
            continue
        for f in fs:
            pool[text].add(frozenset(f))
            m, g = backwards(text, f)
            pool[m].add(frozenset(g))
    return pool


if __name__ == "__main__":
    extra = sys.argv[1:2]
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    known = stored(extra)
    print("stored strings:", len(known), flush=True)
    K = known_finishes()
    seen, rows, lines, table = set(), [], [], []

    # 1. same value
    for value in (10, 5):
        pool = both_readings(K, value)
        tot = collections.Counter()
        for text in sorted(pool, key=lambda x: (len(lay(x, 7, 0).rows), x)):
            fins = sorted(map(sorted, pool[text]))
            changes = end_changes(text, 3, 4, 0)
            found = collections.defaultdict(dict)
            for v in changes:
                for f in fins:
                    for more in (0, 20):
                        c = carry(text, f, v, more, cap=300_000)
                        tot["searches"] += 1
                        tot["not ended"] += c["result"] != "complete"
                        for g in c["finishes"]:
                            found[v].setdefault(tuple(g), f)
                        if c["finishes"]:
                            break
            tot["main paths"] += 1
            tot["changed"] += len(changes)
            tot["with a finish"] += len(found)
            for v, gs in sorted(found.items()):
                P, L = MainPath(v), lay(v, 7, 0)
                for g, f in sorted(gs.items()):
                    w = P.string(g)
                    assert w and len(w) == 5908 - value // 5
                    c = canonical(w)
                    if c in known or c in seen:
                        continue
                    seen.add(c)
                    rows.append(dict(length=len(w), route=v, rows=len(L.rows), value=L.score, source=text,
                                     loops_added=len(set(g) - set(f)), loops_dropped=len(set(f) - set(g)),
                                     own_mirror=relabel_from_start(w) == relabel_from_start(w[::-1]),
                                     never_hop=[int(ch) for ch in never_hopping(w, 7)], loops=list(g), string=w))
                table.append((5908 - value // 5, text, v, len(gs)))
            print(5908 - value // 5, len(lay(text, 7, 0).rows), text, "finishes", len(fins), "changed", len(changes),
                  "with a finish", len(found), round(time.time() - t0), "s", flush=True)
        lines.append(f"| {5908 - value // 5:,} | {tot['main paths']} | {tot['changed']} | {tot['searches']:,} | "
                     f"{tot['not ended']} | {tot['with a finish']} | {sum(1 for r in rows if r['value'] == value)} |")

    # 2. one step up
    pool = both_readings(K, 10)
    up, stats = [], collections.Counter()
    for text in sorted(pool, key=lambda x: (len(lay(x, 7, 0).rows), x)):
        fins = sorted(map(sorted, pool[text]))[:3]
        for v in end_changes(text, 4, 14, 5):
            verdict, loops, steps = settle(v, 7, 0, cap=100_000)
            got = 0
            for f in fins:
                c = carry(text, f, v, 0, cap=300_000)
                got += len(c["finishes"])
                stats["carried, search ended"] += c["result"] == "complete"
                stats["carried"] += 1
            assert verdict != "works" and not got, ("a main path of 5,905", v)
            stats[verdict] += 1
            up.append(dict(source=text, route=v, rows=len(lay(v, 7, 0).rows), value=15, plain_search=verdict,
                           steps=int(steps), carried_finishes=got))
        print("step up", text, dict(stats), round(time.time() - t0), "s", flush=True)

    with gzip.open(OUT / "strings_carry.jsonl.gz", "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    with open(OUT / "step_up_5906.jsonl", "w") as f:
        for r in up:
            f.write(json.dumps(r) + "\n")
    with open(OUT / "summary.md", "w") as f:
        f.write("# Carrying finishes to main paths with one end changed (issue 75)\n\n"
                "Made by `experiments/carry_finish/run.py`.\n\n## Same value\n\n"
                "| length | main paths (both readings) | changed main paths | searches | not ended | changed main "
                "paths with a finish | new strings |\n|---|---|---|---|---|---|---|\n" + "\n".join(lines) + "\n\n"
                "| length | known main path | changed main path | finishes |\n|---|---|---|---|\n"
                + "\n".join(f"| {a:,} | `{b}` | `{c}` | {d} |" for a, b, c, d in table) + "\n\n"
                "## One step up (5,906 to 5,905)\n\n"
                f"{len(up)} changed main paths of value 15. Plain exact search with a limit of 100,000 steps: "
                f"{stats['dead']} proved dead, {stats['open']} not decided, {stats['works']} work. "
                f"Carried finishes: {stats['carried']} searches, {stats['carried, search ended']} ended, "
                "no finish.\n")
    print("new strings", len(rows), collections.Counter(r["length"] for r in rows), round(time.time() - t0), "s")
