"""Record the finishes with a prescribed symmetry group: verdicts, every finish, the different ones, strings.

usage: record.py OUT_DIR RESULTS.jsonl [RESULTS.jsonl ...]
       RESULTS: files written by run_groups.py (lists of finishes) and by two_maps.py (single finishes)

Two finishes of a main path count as the same here when a map that keeps the main path's set of 1-cycles takes
one to the other: their strings are then the same up to renaming, direction and the spelling of the main path.
(The spelling matters to the census of issue 77: a whole 3-cycle entered by `[4312]` instead of `[4321]` is
walked in rows of another symbol, so one finish with two spellings can be up to 10 walked 2-cycles apart.)
Writes into OUT_DIR

  classes.jsonl                per main path (as a set of 1-cycles) and class of subgroups: the verdict
  finishes.jsonl.xz            every finish that the lists hold, per main path and class of subgroups
  two_maps.jsonl.gz            the runs with groups of two maps (two_maps.py), one line per run
  different_finishes.jsonl.gz  one line per different finish: its smallest image, its own group, the count of
                               its images, how it was found, whether a stored finish or string is the same, and
                               how far its string is from the stored strings (structure census) and from the
                               408 strings of the mirror searches, which the census store does not hold
  strings_5907.txt.xz          the checked strings of different_finishes.jsonl, in the same order
  summary.json                 the counts
"""
from __future__ import annotations

import collections
import gzip
import hashlib
import json
import lzma
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "experiments" / "structure_census"))

from orbits import (TC, class_representative, describe, first_image, group, loop_maps, own_group,  # noqa: E402
                    subgroups)
from cross import loops_of  # noqa: E402
from superperm.corpus import canonical, relabel_from_start  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import build_string, lay  # noqa: E402

LIMITS = ("step limit", "stopped at MOST")
_ON: dict = {}


def on_set(route: str):
    if route not in _ON:
        L = lay(route, 7, 0)
        _ON[route] = None if L is None else frozenset(int(c) for c in L.cycles)
    return _ON[route]


def read(files):
    """-> (the best line of every main path and class of subgroups, the runs with two maps)"""
    lists, single = {}, {}
    for fn in files:
        for x in open(fn):
            r = json.loads(x)
            if "finishes" in r:
                key = (r["route"], tuple(r["maps"]))
                rank = (r["result"] not in LIMITS, len(r["finishes"]), r["steps"])
                if key not in lists or rank > lists[key][0]:
                    lists[key] = (rank, r)
            else:
                single[(r["route"], r["map"], tuple(r["barred"]), r["seed"], r["cap"])] = r
    return [r for _, r in lists.values()], list(single.values())


def group_orders(finishes, lmaps) -> np.ndarray:
    """How many of the maps keep each finish (all finishes of one main path have the same count of loops)."""
    F = np.asarray(finishes, np.int64)
    rows = np.arange(len(F))[:, None]
    have = np.zeros((len(F), len(lmaps[0])), bool)
    have[rows, F] = True
    out = np.zeros(len(F), np.int64)
    for lm in lmaps:
        out += have[rows, lm[F]].all(axis=1)
    return out


def stored_finishes() -> dict:
    """{set of 1-cycles of a main path: [(file, loops)]}: the finishes kept by the mirror searches (issues 70
    and 86), whose strings are not all in the stores that `stored_strings` reads"""
    out = collections.defaultdict(list)
    D = ROOT / "data" / "mirror_finish"
    for f in sorted(D.glob("many_orders_*.jsonl.gz")) + sorted(D.glob("strings_*.jsonl")):
        for line in (gzip.open if f.suffix == ".gz" else open)(f, "rt"):
            r = json.loads(line)
            if isinstance(r.get("loops"), list) and on_set(r["route"]) is not None:
                out[on_set(r["route"])].append((f.name, tuple(sorted(int(q) for q in r["loops"]))))
    for f in sorted(D.glob("islands_*.jsonl.xz")):
        for line in lzma.open(f, "rt"):
            r = json.loads(line)
            for F in r["finishes"]:
                out[on_set(r["route"])].append((f.name, tuple(sorted(int(q) for q in F))))
    return out


def stored_strings() -> set:
    """canonical forms of the stored strings: everything under data/ outside mirror_finish, and the string
    files of the mirror searches"""
    sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))
    from collect import stored
    known = stored()
    D = ROOT / "data" / "mirror_finish"
    for f in sorted(D.glob("strings_*.jsonl")):
        for line in open(f):
            r = json.loads(line)
            if isinstance(r.get("string"), str):
                known.add(canonical(r["string"]))
    for f in sorted(D.glob("strings_*.txt.xz")):
        for line in lzma.open(f, "rt"):
            if line.strip():
                known.add(canonical(line.split()[0]))
    return known


def apart_from(strings, others) -> np.ndarray:
    """For every string: the walked 2-cycles it does not share with the nearest of `others`, under the best
    renaming and direction (the measure of structure_census/nearest.py)."""
    from structure import shared, walked
    X = np.array([walked(w) for w in strings])
    Y = np.array([walked(w) for w in others])
    return (np.maximum(X.sum(axis=1)[:, None], Y.sum(axis=1)[None, :]) - shared(X, Y)).min(axis=1)


def name(nm) -> str:
    return f"{nm[0]}{'r' if nm[1] else ''}"


CENSUS = ("walked", "apart_stored", "nearest", "nearest_source", "apart_mirror_searches")


def record(out_dir, files, census: bool = True, fresh: bool = False) -> dict:
    """census: measure every string against the stored strings (minutes for a thousand strings).  The values of
    strings that OUT_DIR already holds are taken from there unless `fresh`."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    measured = {}
    if census and not fresh and (out_dir / "different_finishes.jsonl.gz").exists():
        for x in gzip.open(out_dir / "different_finishes.jsonl.gz", "rt"):
            r = json.loads(x)
            if all(k in r for k in CENSUS):
                measured[r["sha"]] = {k: r[k] for k in CENSUS}
    lists, single = read(files)
    by_set = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in lists:
        by_set[on_set(r["route"])][r["route"]].append(r)
    finishes_before = stored_finishes()
    strings_before = stored_strings()
    mirror_strings = [line.split()[0] for f in sorted((ROOT / "data" / "mirror_finish").glob("strings_*.txt.xz"))
                      for line in lzma.open(f, "rt") if line.strip()] if census else []
    classes, every, different, strings, summary = [], [], [], [], []
    for number, (on, spellings) in enumerate(sorted(by_set.items(), key=lambda kv: (len(kv[0]), min(kv[1])))):
        def weight(route):
            rs = spellings[route]
            return (sum(r["result"] not in LIMITS for r in rs), sum(len(r["finishes"]) for r in rs),
                    -route.count("[4312]"), route)
        route = max(spellings, key=weight)
        mine = {tuple(r["maps"]): r for r in spellings[route]}
        for other, rs in spellings.items():          # the spellings of one set must agree wherever both are final
            for r in rs:
                m = mine.get(tuple(r["maps"]))
                if m is not None and m is not r and r["result"] not in LIMITS and m["result"] not in LIMITS:
                    assert m["result"] == r["result"] and sorted(map(tuple, m["finishes"])) == sorted(
                        map(tuple, r["finishes"])), (route, other, r["maps"])
        rows, names = group(route)
        lmaps = loop_maps(rows)
        subs, mult = subgroups(rows)
        kind_of = class_representative(subs, mult, len(rows))
        L = lay(route, 7, 0)
        found = collections.defaultdict(lambda: dict(lists=set(), searches=0))
        order_key = lambda r: (r["order"], r["maps"])
        for k, r in enumerate(sorted(mine.values(), key=order_key)):
            cid = f"m{number + 1}c{k + 1:02d}"
            classes.append(dict(id=cid, route=route, rows=len(L.rows), value=int(L.score),
                                spellings=sorted(s for s in spellings if s != route), group_order=r["group_order"],
                                order=r["order"], reversing=r["reversing"], conjugates=r["conjugates"],
                                maps=r["maps"], cycle_types=r["cycle_types"], result=r["result"], steps=r["steps"],
                                cap=r["cap"], loop_orbits=r["loop_orbits"], node_orbits_off=r["node_orbits_off"],
                                finishes=len(r["finishes"])))
            if r["finishes"]:
                every.append(dict(id=cid, route=route, maps=r["maps"], result=r["result"], finishes=r["finishes"]))
                for F in r["finishes"]:
                    found[first_image(F, lmaps)]["lists"].add(cid)
        runs = [r for r in single if on_set(r["route"]) == on]
        for r in runs:
            if r["result"] == "works":
                found[first_image(r["loops"], lmaps)]["searches"] += 1
        # stored finishes of this main path with any symmetry, by their smallest image
        before = {}
        old = finishes_before.get(on, [])
        if old:
            orders = group_orders([F for _, F in old], lmaps)
            for (src, F), o in zip(old, orders):
                if o > 1:
                    before.setdefault(first_image(F, lmaps), src)
        # stored strings that are finishes of this set of 1-cycles in any spelling of the main path
        on_mask = np.zeros(len(lmaps[0]) * 6 // 7, bool)
        on_mask[list(on)] = True
        count = int((~on_mask).sum()) // 5
        for c in strings_before:
            if len(c) != 5908 - int(L.score) // 5:
                continue
            for cand in (c, relabel_from_start(c[::-1])):
                loops = loops_of(cand)
                if len(loops) != count or (on_mask[TC[loops]].sum(axis=1) > 1).any():
                    continue
                covered = on_mask.copy()
                covered[TC[loops].ravel()] = True
                if covered.all() and len(own_group(loops, lmaps)) > 1:
                    before.setdefault(first_image(loops, lmaps), "a stored string, read as a finish of this main path")
        lines = []
        for image in sorted(found, key=lambda im: (-len(own_group(im, lmaps)), im)):
            own = own_group(image, lmaps)
            w = build_string(route, list(image), 7, 0)
            assert w and is_superpermutation(w, 7) and len(w) == 5908 - int(L.score) // 5
            d = describe([names[i] for i in own])
            known = before.get(image) or ("a stored string" if canonical(w) in strings_before else None)
            lines.append(dict(sha=hashlib.sha256(canonical(w).encode()).hexdigest()[:16], length=len(w), route=route,
                              group_order=len(own), reversing=d["reversing"], maps=[name(names[i]) for i in own],
                              kind=[name(names[i]) for i in kind_of[tuple(own)]],
                              images=len(rows) // len(own), lists=sorted(found[image]["lists"]),
                              searches=found[image]["searches"], known_before=known, loops=list(image)))
            strings.append(w)
        if census and lines:
            from nearest import nearest
            mine_w = strings[-len(lines):]
            todo = [i for i, line in enumerate(lines) if line["sha"] not in measured]
            if todo:
                far = apart_from([mine_w[i] for i in todo], mirror_strings)
                for i, r, a in zip(todo, nearest([mine_w[i] for i in todo]), far):
                    measured[lines[i]["sha"]] = dict(walked=r["walked"], apart_stored=r["apart"], nearest=r["nearest"],
                                                     nearest_source=r["nearest_source"], apart_mirror_searches=int(a))
            for line in lines:
                line.update(measured[line["sha"]])
                if line["known_before"] is None and line["apart_stored"] == 0:
                    line["known_before"] = f"the structure of a stored string ({line['nearest_source']})"
                elif line["known_before"] is None and line["apart_mirror_searches"] == 0:
                    line["known_before"] = "the structure of a string of the mirror searches"
        different += lines
        tally = collections.Counter((ln["group_order"], ln["known_before"] is None) for ln in lines)
        summary.append(dict(route=route, rows=len(L.rows), value=int(L.score), maps=len(rows),
                            spellings=sorted(s for s in spellings if s != route),
                            classes_of_subgroups=len(mine),
                            verdicts=dict(collections.Counter(r["result"] for r in mine.values())),
                            runs_with_two_maps=dict(collections.Counter(f"{r['map']} {r['result']}" for r in runs)),
                            different_finishes=len(lines), images_in_all=sum(ln["images"] for ln in lines),
                            new=sum(ln["known_before"] is None for ln in lines),
                            by_group_order={str(o): dict(different=sum(n for (oo, _), n in tally.items() if oo == o),
                                                         new=tally.get((o, True), 0))
                                            for o in sorted({o for o, _ in tally})},
                            by_kind={" ".join(k[1:]): dict(
                                different=sum(ln["kind"] == k for ln in lines),
                                new=sum(ln["kind"] == k and ln["known_before"] is None for ln in lines))
                                for k in sorted({tuple(ln["kind"]) for ln in lines}, key=lambda k: (len(k), k))
                                for k in [list(k)]},
                            known_before=dict(collections.Counter(ln["known_before"] for ln in lines
                                                                  if ln["known_before"] is not None)),
                            apart_stored=([min(a), int(np.median(a)), max(a)] if census and lines and
                                          (a := [min(ln["apart_stored"], ln["apart_mirror_searches"])
                                                 for ln in lines if ln["known_before"] is None]) else None)))
        print(json.dumps(summary[-1]), flush=True)
    with open(out_dir / "classes.jsonl", "w") as f:
        for r in classes:
            f.write(json.dumps(r) + "\n")
    with lzma.open(out_dir / "finishes.jsonl.xz", "wt") as f:
        for r in every:
            f.write(json.dumps(r) + "\n")
    with gzip.open(out_dir / "two_maps.jsonl.gz", "wt") as f:
        for r in sorted(single, key=lambda r: (r["route"], r["map"], r["barred"], r["seed"])):
            f.write(json.dumps(r) + "\n")
    with gzip.open(out_dir / "different_finishes.jsonl.gz", "wt") as f:
        for r in different:
            f.write(json.dumps(r) + "\n")
    with lzma.open(out_dir / "strings_5907.txt.xz", "wt") as f:
        for w in strings:
            f.write(w + "\n")
    total = dict(main_paths=len(summary), different_finishes=len(different),
                 new=sum(r["known_before"] is None for r in different), different_strings=len(set(strings)),
                 per_main_path=summary)
    (out_dir / "summary.json").write_text(json.dumps(total, indent=1) + "\n")
    return total


if __name__ == "__main__":
    t = record(sys.argv[1], sys.argv[2:])
    print({k: v for k, v in t.items() if k != "per_main_path"})
