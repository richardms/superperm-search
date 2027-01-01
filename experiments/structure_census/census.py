"""Census of every stored string of 5,905 to 5,907 by structure (issue 77).

Gathers the strings (published ones first, then our own in the order of the issues), reads the walked 2-cycles
of each off the string, compares every pair under all renamings and both directions (structure.shared), and
writes data/structure_census/: one line per string, the walked sets for nearest.py, and the tables.

usage: census.py [EXTRA_5905_FOLDER] [--cache FILE.npz]
       about 25 minutes on one core for 2,265 strings; with --cache the comparison is stored and reused
"""
from __future__ import annotations

import collections
import glob
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from structure import classes, shared, steps2  # noqa: E402
from superperm.corpus import canonical  # noqa: E402

OUT = ROOT / "data" / "structure_census"
LEVELS = (("same", dict(apart=0)), ("apart4", dict(apart=4)), ("share90", dict(part=0.9)),
          ("share75", dict(part=0.75)), ("share50", dict(part=0.5)))
WORDS = {"same": "the same walked 2-cycles", "apart4": "at most 4 apart", "share90": "share 90%",
         "share75": "share 75%", "share50": "share half"}
PUBLISHED = ("published 5,905", "Egan 5,906", "published 5,907 (Jupiter)", "corpus")


def gather(extra=()) -> list[dict]:
    """Every stored string of 5,905 to 5,907, once (by canonical form), with the first source that has it."""
    items = {}

    def add(w, source, route=None):
        if 5905 <= len(w) <= 5907 and w.isdigit():
            c = canonical(w)
            if c not in items:
                items[c] = dict(sha=hashlib.sha256(c.encode()).hexdigest()[:16], length=len(w), source=source,
                                route=route, string=c)

    def lines(path):
        op = gzip.open if str(path).endswith(".gz") else open
        with op(path, "rt") as f:
            yield from (x.strip() for x in f if x.strip())

    folders = [ROOT / "data" / "known" / "5905", *map(Path, extra)]
    for folder in folders:
        for f in sorted(glob.glob(str(folder / "*.txt"))):
            add(open(f).read().split()[0], "published 5,905")
    for x in lines(ROOT / "data/known/egan_7_5906_all83.txt"):
        add(x.split()[0], "Egan 5,906")
    add(open(ROOT / "data/known/5907-jupiter.txt").read().split()[0], "published 5,907 (Jupiter)")
    for name in ("5905", "5906", "5907"):
        for x in lines(ROOT / f"data/corpus/first_corpus/strings_{name}.txt"):
            add(x.split()[0], "corpus")
    for x in lines(ROOT / "data/sym_chains/symmetric_strings.jsonl"):
        r = json.loads(x)
        if "string" in r:
            add(r["string"], "issue 48 symmetric chains")
    for name in ("5905", "5906", "5907"):
        for x in lines(ROOT / f"data/tsp_chain/harvest_from_{name}.txt.gz"):
            for token in x.split():
                add(token, "issue 49 annealer harvest")
    for x in lines(ROOT / "data/between_ends/strings_5906_record_type.jsonl.gz"):
        r = json.loads(x)
        add(r["string"], "issue 50 record-type", r.get("route"))
    for x in lines(ROOT / "data/mirror_finish/strings_mirror.jsonl"):
        r = json.loads(x)
        if "string" in r:
            add(r["string"], "issue 70 mirror pairs", r.get("route"))
    for x in lines(ROOT / "data/cross_finish/strings_new.jsonl.gz"):
        r = json.loads(x)
        add(r["string"], "issue 73 " + ("complete lists" if r["how"] == "complete list" else "crossing and flips"),
            r.get("route"))
    for x in lines(ROOT / "data/carry_finish/strings_carry.jsonl.gz"):
        r = json.loads(x)
        add(r["string"], "issue 75 re-readings", r.get("route"))
    return list(items.values())


def known_routes() -> dict:
    """fingerprint of a string -> its main path, for the stored strings whose main path can be read"""
    sys.path.insert(0, str(ROOT / "experiments" / "cross_finish"))
    from cross import read
    from superperm.routes import build_string
    out = {}
    for x in open(ROOT / "data/cross_finish/every_finish_5905.jsonl"):
        r = json.loads(x)
        for fp in r["strings"]:
            out.setdefault(fp, r["route"])
    for name in ("data/known/egan_7_5906_all83.txt", "data/corpus/first_corpus/strings_5906.txt", "data/corpus/first_corpus/strings_5907.txt",
                 "data/known/5907-jupiter.txt", "data/sym_chains/symmetric_strings.jsonl"):
        try:
            found = read(str(ROOT / name))
        except Exception:                                  # a file this reader cannot decode
            continue
        for route, fins in found.items():
            for loops in fins:
                w = build_string(route, sorted(loops))
                if w:
                    out.setdefault(hashlib.sha256(canonical(w).encode()).hexdigest()[:16], route)
    return out


def table(rows) -> str:
    head, *body = rows
    return "\n".join(["| " + " | ".join(map(str, head)) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in body])


if __name__ == "__main__":
    args = sys.argv[1:]
    cache = None
    if "--cache" in args:
        cache = Path(args[args.index("--cache") + 1])
        args = [a for a in args if a not in ("--cache", str(cache))]
    OUT.mkdir(parents=True, exist_ok=True)
    items = gather(args)
    routes = known_routes()
    for it in items:
        it["route"] = it["route"] or routes.get(it["sha"])
    print("strings", collections.Counter(it["length"] for it in items), "with a known main path",
          sum(1 for it in items if it["route"]), flush=True)
    C = np.array([steps2(it["string"]) for it in items], np.int8)
    X = C >= 4
    key = hashlib.sha256(X.tobytes()).hexdigest()
    if cache and cache.exists() and str(np.load(cache)["key"]) == key:
        S = np.load(cache)["S"]
    else:
        S = shared(X, show=True)
        if cache:
            np.savez_compressed(cache, S=S, key=key)
    size = X.sum(axis=1)
    L = np.array([it["length"] for it in items])
    D = np.maximum(size[:, None], size[None, :]) - S               # walked 2-cycles apart
    order = {s: k for k, s in enumerate(dict.fromkeys(it["source"] for it in items))}
    rank = np.array([order[it["source"]] for it in items])
    labels = {}
    for length in (5905, 5906, 5907):
        idx = np.flatnonzero(L == length)
        for name, kw in LEVELS:
            lab = classes(S[np.ix_(idx, idx)], size[idx], **kw)
            for i, c in zip(idx, lab):
                labels[(name, int(i))] = int(c)
    for i, it in enumerate(items):
        other = D[i].copy()
        other[i] = 999
        earlier = np.where(rank < rank[i], D[i], 999)
        it.update(walked=int(size[i]), loops=int((C[i] == 6).sum()), rows_of_6=int((C[i] == 5).sum()),
                  rows_of_5=int((C[i] == 4).sum()), nearest=int(other.min()),
                  nearest_earlier=int(earlier.min()) if earlier.min() < 999 else None,
                  nearest_5905=int(D[i][L == 5905].min()) if (L == 5905).any() else None,
                  **{name: labels[(name, i)] for name, _ in LEVELS})
    with gzip.open(OUT / "strings.jsonl.gz", "wt") as f:
        for it in items:
            f.write(json.dumps({k: v for k, v in it.items() if k != "string"}) + "\n")
    np.savez_compressed(OUT / "walked.npz", walked=np.packbits(X, axis=1), sha=np.array([it["sha"] for it in items]),
                        length=L.astype(np.int16), source=np.array([it["source"] for it in items]))

    out = ["# Census of the stored strings of 5,905 to 5,907 by structure (issue 77)\n",
           "Made by `experiments/structure_census/census.py`. Walked 2-cycles: at least 4 of the 6 two-letter steps "
           "(a loop, or a row of 5 or 6 of the main path). Two strings are compared under all 5,040 renamings and "
           "both directions. Classes: strings linked by a chain of strings that are that close.\n",
           "## How many really different strings\n"]
    rows = [("length", "strings", *[WORDS[n] for n, _ in LEVELS])]
    for length in (5905, 5906, 5907):
        idx = [i for i in range(len(items)) if L[i] == length]
        rows.append((f"{length:,}", len(idx), *[len({labels[(n, i)] for i in idx}) for n, _ in LEVELS]))
    out += [table(rows), "\n## By source\n",
            "New structures: classes of the same walked 2-cycles that hold no string of an earlier source "
            "(sources in this order). Apart: walked 2-cycles apart from the nearest string of an earlier source.\n"]
    rows = [("source", "length", "strings", "structures", "new structures", "apart: least", "median", "most")]
    seen = set()
    for s in order:
        for length in (5905, 5906, 5907):
            idx = [i for i in range(len(items)) if items[i]["source"] == s and L[i] == length]
            if not idx:
                continue
            cls = {(length, labels[("same", i)]) for i in idx}
            ap = [items[i]["nearest_earlier"] for i in idx if items[i]["nearest_earlier"] is not None]
            rows.append((s, f"{length:,}", len(idx), len(cls), len(cls - seen),
                         *((min(ap), int(np.median(ap)), max(ap)) if ap else ("", "", ""))))
            seen |= cls
    out += [table(rows), "\n## Families (classes that share half)\n"]
    rows = [("length", "strings", "structures", "walked", "apart from the nearest 5,905", "sources", "main paths")]
    for length in (5905, 5906, 5907):
        fam = collections.defaultdict(list)
        for i in range(len(items)):
            if L[i] == length:
                fam[labels[("share50", i)]].append(i)
        for idx in sorted(fam.values(), key=len, reverse=True):
            src = collections.Counter(items[i]["source"] for i in idx)
            routes = collections.Counter(items[i]["route"] for i in idx if items[i]["route"])
            near = sorted({items[i]["nearest_5905"] for i in idx})
            rows.append((f"{length:,}", len(idx), len({labels[("same", i)] for i in idx}),
                         f"{min(size[i] for i in idx)} to {max(size[i] for i in idx)}",
                         f"{near[0]} to {near[-1]}" if length != 5905 else "",
                         "; ".join(f"{k} {v}" for k, v in src.most_common()),
                         f"{len(routes)} known" + (": " + ", ".join(f"`{r}`" for r, _ in routes.most_common(3))
                                                  if 0 < len(routes) <= 3 else "")))
    out += [table(rows), "\n## The structures of 5,905\n",
            "Apart: walked 2-cycles in which two structures differ (the same for every pair of their strings).\n"]
    idx5 = [i for i in range(len(items)) if L[i] == 5905]
    groups = collections.defaultdict(list)
    for i in idx5:
        groups[labels[("same", i)]].append(i)
    order5 = sorted(groups, key=lambda c: (-len(groups[c]), c))
    rows = [("structure", "strings", "main paths", "walked", "loops", "rows of 6", *[f"apart from {k + 1}" for k in range(len(order5))])]
    for k, c in enumerate(order5):
        g = groups[c]
        gaps = []
        for c2 in order5:
            block = D[np.ix_(g, groups[c2])]
            assert block.min() == block.max()
            gaps.append(int(block.min()))
        rows.append((k + 1, len(g), len({items[i]["route"] for i in g}), size[g[0]], int((C[g[0]] == 6).sum()),
                     int((C[g[0]] == 5).sum()), *gaps))
    out += [table(rows), "", f"Largest difference between two strings of 5,905: {int(D[np.ix_(idx5, idx5)].max())} "
            f"walked 2-cycles; least number shared: {int(S[np.ix_(idx5, idx5)].min())}.", ""]
    (OUT / "summary.md").write_text("\n".join(out))
    print("\n".join(out))
