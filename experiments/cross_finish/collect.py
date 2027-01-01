"""Run the three tools on every stored main path they apply to and write data/cross_finish/.

1. complete lists (every.py):   the 91 known main paths of 5,905 and the 70 record-type main paths of 5,906
2. flips (flips.py), regions (regions.py) and crossing (cross.py):   every other main path with a known finish
   of 5,906 or 5,907 (Egan's seven, the corpus, the new main paths of data/mirror_finish)
3. crossing on a sample of the two big stored families (5,907 and 5,908), kept as loops only

Every new string is built, checked with the evaluator, and looked up in canonical form (the smaller of the
string and its reverse, renamed to start 1234567) among all strings under data/ outside data/cross_finish.

usage: collect.py [EXTRA_5905_FOLDER]
"""
from __future__ import annotations

import collections
import glob
import gzip
import hashlib
import json
import random
import sys
import time
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))
sys.path.insert(0, str(ROOT))
from cross import MainPath, close, read  # noqa: E402
from every import every  # noqa: E402
from flips import close_flips, flips_of  # noqa: E402
from hops import never_hopping  # noqa: E402
from regions import neighbours  # noqa: E402
from superperm.corpus import canonical, relabel_from_start  # noqa: E402
from superperm.routes import lay  # noqa: E402

OUT = ROOT / "data" / "cross_finish"
SMALL = ["data/known/egan_7_5906_all83.txt", "data/corpus/first_corpus/strings_5906.txt", "data/mirror_finish/strings_mirror.jsonl"]
BIG = ["data/corpus/first_corpus/strings_5907.txt", "data/corpus/first_corpus/strings_5908.txt"]


def stored(extra=()) -> set:
    """canonical forms of every stored string of seven symbols (everything under data/ but data/cross_finish)"""
    known = set()

    def add(token):
        if len(token) > 5000 and token.isdigit():
            known.add(canonical(token))

    files = [f for f in glob.glob(str(ROOT / "data" / "**" / "*"), recursive=True)
             if Path(f).is_file() and "cross_finish" not in Path(f).parts]
    for folder in extra:
        files += [f for f in glob.glob(str(Path(folder) / "*")) if Path(f).is_file()]
    for f in files:
        op = gzip.open if f.endswith(".gz") else open
        try:
            for line in op(f, "rt"):
                line = line.strip()
                if not line:
                    continue
                if line[0] == "{":
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    for v in r.values():
                        if isinstance(v, str):
                            add(v)
                else:
                    for token in line.replace(",", " ").split():
                        add(token)
        except (UnicodeDecodeError, OSError):
            continue
    return known


def sha(w: str) -> str:
    return hashlib.sha256(canonical(w).encode()).hexdigest()[:16]


def record(P: MainPath, loops, how: str, given, known: set, seen: set):
    """A row for a new string, or None if the string is stored already or was found before."""
    w = P.string(loops)
    assert w, "a finish does not build a string"
    c = canonical(w)
    if c in known or c in seen:
        return None
    seen.add(c)
    L = lay(P.text, 7, 0)
    f = set(loops)
    return dict(length=len(w), route=P.text, rows=len(L.rows), value=L.score, how=how,
                own_mirror=relabel_from_start(w) == relabel_from_start(w[::-1]),
                never_hop=[int(ch) for ch in never_hopping(w, 7)],
                differs=min(len(f ^ set(g)) // 2 for g in given) if given else None,
                loops=sorted(int(q) for q in loops), string=w)


def complete_list(text):
    result = every(text)
    if result["result"] != "complete":
        raise RuntimeError(f"Incomplete enumeration for {text} ({result['result']})")
    return result


if __name__ == "__main__":
    extra = sys.argv[1:2]
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    known = stored(extra)
    print("stored strings:", len(known), flush=True)
    seen, rows, lines = set(), [], []

    # 1. complete lists
    paths = [json.loads(x) for x in open(ROOT / "data" / "never_hop" / "known_5905_paths.jsonl")]
    paths = [p["route"] for p in paths if "route" in p]
    with StringIO() as f:
        classes, fins, steps = set(), 0, []
        for text in paths:
            a = complete_list(text)
            P = MainPath(text)
            ws = [P.string(g) for g in a["finishes"]]
            if not all(w and len(w) == 5905 for w in ws):
                raise ValueError(f"Invalid 5,905 finish for {text}")
            if not all(canonical(w) in known for w in ws):
                raise ValueError(f"Unrecognised 5,905 string for {text}. Check EXTRA_5905_FOLDER before updating the list.")
            classes |= {sha(w) for w in ws}
            fins += len(ws)
            steps.append(a["nodes"])
            f.write(json.dumps(dict(route=text, finishes=a["finishes"], strings=[sha(w) for w in ws],
                                    steps=a["nodes"])) + "\n")
        (OUT / "every_finish_5905.jsonl").write_text(f.getvalue())
    with open(OUT / "strings_5905_reached.txt", "w") as f:      # first 16 hex digits of sha256(canonical string)
        f.write("\n".join(sorted(classes)) + "\n")
    rows5 = [json.loads(x) for x in open(OUT / "every_finish_5905.jsonl")]
    really = len({frozenset(r["strings"]) for r in rows5})           # spellings of one path have the same strings
    lines.append(f"| 5,905, the {len(paths)} known main paths as written ({really} really different) | complete list | "
                 f"{len(paths)} | {fins} ({4 * really} on the {really}) | {len(classes)} strings, all published | 0 |")
    print("5,905:", len(paths), "main paths,", fins, "finishes,", len(classes), "strings, steps", min(steps), "to", max(steps), flush=True)

    src = read(str(ROOT / "data" / "between_ends" / "strings_5906_record_type.jsonl.gz"))
    with StringIO() as f:
        fins = new = 0
        for text in sorted(src, key=lambda x: (len(x), x)):
            a = complete_list(text)
            P = MainPath(text)
            fins += len(a["finishes"])
            for g in a["finishes"]:
                r = record(P, g, "complete list", src[text], known, seen)
                if r:
                    rows.append(r)
                    new += 1
            f.write(json.dumps(dict(route=text, finishes=a["finishes"], steps=a["nodes"])) + "\n")
        (OUT / "every_finish_record_type_5906.jsonl").write_text(f.getvalue())
    lines.append(f"| 5,906, the {len(src)} record-type main paths | complete list | {len(src)} | {fins} | "
                 f"{len(src)} stored | {new} |")
    print("record-type 5,906:", len(src), "main paths,", fins, "finishes,", new, "new strings", flush=True)

    # 2. regions and crossing on the short main paths
    groups = collections.defaultdict(set)
    for s in SMALL:
        for text, fs in read(str(ROOT / s)).items():
            groups[text] |= {frozenset(x) for x in fs}
    table = []
    for text in sorted(groups, key=lambda x: (len(lay(x, 7, 0).rows), x)):
        given = sorted(map(sorted, groups[text]))
        P = MainPath(text)
        tries = min(600, max(150, 12 * len(given)))
        by_flips = set(close_flips(P, given, 20000)) - groups[text]
        found, st = neighbours(text, given, 40, tries)
        found -= by_flips
        pool = given + sorted(map(sorted, found))
        trees, lib = close(P, pool, 20000, 3, extra=flips_of)
        made = collections.Counter()
        for g in sorted(map(sorted, trees)):
            fs = frozenset(g)
            if fs in groups[text]:
                continue
            r = record(P, g, "flips" if fs in by_flips else "region" if fs in found else "crossing", given, known, seen)
            if r:
                rows.append(r)
                made[(r["how"], r["own_mirror"])] += 1
        L = lay(text, 7, 0)
        n_new = sum(made.values())
        table.append((5908 - L.score // 5, len(L.rows), text, len(given), len(by_flips), len(found), len(trees), n_new,
                      sum(v for (h, m), v in made.items() if m)))
        print(table[-1], round(time.time() - t0), "s", flush=True)
    for length in sorted({x[0] for x in table}):
        part = [x for x in table if x[0] == length]
        lines.append(f"| {length:,}, {len(part)} short main paths | flips, regions and crossing | {len(part)} | "
                     f"{sum(x[6] for x in part)} | {sum(x[3] for x in part)} stored | {sum(x[7] for x in part)} |")

    # 3. the two big families: a sample
    with gzip.open(OUT / "sample_big_families.jsonl.gz", "wt") as f:
        for s in BIG:
            (text, fs), = read(str(ROOT / s)).items()
            fs = sorted({tuple(x) for x in fs})
            P = MainPath(text)
            trees, lib = close(P, random.Random(1).sample(fs, 40), 3000, 1)
            have, kept = {frozenset(x) for x in fs}, 0
            for g in sorted(map(sorted, trees)):
                if frozenset(g) in have or kept == 500:
                    continue
                w = P.string(g)
                assert w
                if canonical(w) in known:
                    continue
                f.write(json.dumps(dict(length=len(w), route=text, loops=g)) + "\n")
                kept += 1
            L = lay(text, 7, 0)
            lines.append(f"| {5908 - L.score // 5:,}, main path `{text}` | crossing, from 40 of the {len(fs)} stored | 1 | "
                         f"{len(trees)} (stopped there) | {len(fs)} stored | {kept} kept as loops |")
            print(text, "sample kept", kept, flush=True)

    rows.sort(key=lambda r: (r["length"], r["rows"], r["route"], r["how"], r["loops"]))
    with gzip.open(OUT / "strings_new.jsonl.gz", "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    with open(OUT / "short_main_paths.md", "w") as f:
        f.write("| length | rows | main path | finishes stored | more by flips | more by regions | finishes after crossing | new strings | of them own mirror image |\n|---|---|---|---|---|---|---|---|---|\n")
        for x in table:
            f.write(f"| {x[0]:,} | {x[1]} | `{x[2]}` | {x[3]} | {x[4]} | {x[5]} | {x[6]} | {x[7]} | {x[8]} |\n")
    with open(OUT / "summary.md", "w") as f:
        f.write("| strings | tool | main paths | finishes | before | new strings |\n|---|---|---|---|---|---|\n" + "\n".join(lines) + "\n")
    by = collections.Counter((r["length"], r["how"]) for r in rows)
    print(sorted(by.items()), "own mirror image:", sum(r["own_mirror"] for r in rows), "of", len(rows), round(time.time() - t0), "s")
