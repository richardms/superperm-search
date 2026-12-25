"""Every large set of data/set_walk/sets_with_a_finish.jsonl: the main paths at the lemma's bound.

    python experiments/set_walk/run_cuts.py OUT.jsonl [PROCS] [ONLY]
    python experiments/set_walk/run_cuts.py OUT.jsonl again      # the summaries again from the stored lists

ONLY: the kinds of set to do, in the order wanted, such as record,room (kinds: room, record, rest).

For each set: the partitions with the fewest rows whose bound (rows + L) is the least, and every main path of
exactly that cost that cuts their rows further (`cuts.walks_at_the_bound`).  When the bound is below the cost of the
walk on file ("room"), a main path found is a better one.  When it is the same, the list shows whether the walk on
file is the only one of its cost.  Restartable: sets already in OUT are skipped.
"""
from __future__ import annotations

import json
import os
import sys
import zlib
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from cuts import partition_of, walks_at_the_bound  # noqa: E402
from rewalk import N, lay  # noqa: E402
from superperm.routes import mirror  # noqa: E402
from run_sets import sets_on_file  # noqa: E402

DATA = HERE.parents[1] / "data" / "set_walk" / "sets_with_a_finish.jsonl"
LOGS = os.environ.get("SET_WALK_LOGS", "/tmp")
SECONDS = float(os.environ.get("SET_WALK_SECONDS", 900))          # one run of a solver
BUDGET = float(os.environ.get("SET_WALK_BUDGET", 3600))           # the list of partitions of one set


def one(args):
    line, on_file = args
    S = sorted(set(lay(line["route"], N, 0).cycles))
    base, bound = line["least_rows"], line["least_rows"] + line["fewest"]["links"]
    exact = line.get("exact", {}).get("links")          # walk_on_rows: the exact number for exactly `base` rows
    with open(f"{LOGS}/{line['size']}_{zlib.crc32(line['route'].encode())}.log", "w") as log:
        res = walks_at_the_bound(S, base, bound, seconds=SECONDS, threads=1, log=log, budget=BUDGET,
                                 known=[partition_of(r) for r in on_file])
    if exact is not None and base + exact > bound:      # then no main path with exactly `base` rows is that cheap
        assert not any(w[0] == 0 for each in res["each"] for w in each["walks"]), "walk_on_rows said none"
    return summary(line, res, on_file)


def summary(line, res, on_file):
    """One line of the data file from the lists of one set."""
    base, bound = line["least_rows"], line["least_rows"] + line["fewest"]["links"]
    walks = {(w[1], w[2]) for each in res["each"] for w in each["walks"]}
    known = {("1234567", r) for r in on_file}
    mirrors = {("1234567", mirror(r)) for r in on_file} - known       # a known string read backwards
    out = {"route": line["route"], "size": line["size"], "value": line["value"], "cost": line["cost"],
           "least_rows": base, "bound": bound, "room": line["cost"] - bound, "result": res,
           "walks_at_the_bound": len(walks), "on_file_among_them": len(known & walks),
           "mirror_images_of_walks_on_file": len(mirrors & walks),
           "not_on_file": sorted(walks - known - mirrors), "walks_on_file": sorted(on_file)}
    complete = (res["list_complete"] and all(each["cuts_complete"] for each in res["each"])
                and all(a[2] != "time" for each in res["each"] for a in each["answers"]))
    out["complete"] = complete
    if not complete:
        out["verdict"] = "open"
    elif bound < line["cost"]:
        out["verdict"] = "BETTER WALK" if walks else "no walk at the bound: every walk that cuts a fewest-row " \
                                                     "partition further costs more"
    elif out["not_on_file"]:
        out["verdict"] = "OTHER WALKS of the same cost"
    elif not walks:                              # the walks on file have more rows and other hopping symbols
        out["verdict"] = "no walk of the cost on file cuts a fewest-row partition"
    else:
        out["verdict"] = "the walks on file are the only ones of their cost" if not mirrors & walks \
            else "the walks on file and mirror images of them are the only ones of their cost"
    return out


if __name__ == "__main__":
    out = sys.argv[1]
    if sys.argv[2:] == ["again"]:                # write the lines of OUT again from their stored lists (no solver)
        by_route = {json.loads(x)["route"]: json.loads(x) for x in open(DATA)}
        old = [json.loads(x) for x in open(out)]
        new = [summary(by_route[r["route"]], r["result"], r["walks_on_file"]) for r in old]
        with open(out, "w") as fh:
            fh.write("".join(json.dumps(r) + "\n" for r in new))
        print(len(new), "lines written again;", sum(a != b for a, b in zip(old, new)), "changed")
        sys.exit()
    procs = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    only = sys.argv[3] if len(sys.argv) > 3 else ""
    done = {json.loads(x)["route"] for x in open(out)} if os.path.exists(out) else set()
    lines = [json.loads(x) for x in open(DATA)]
    lines = [r for r in lines if r["method"] == "fewest rows" and r["route"] not in done]
    kind = lambda r: "room" if r["least_rows"] + r["fewest"]["links"] < r["cost"] else \
        "record" if r["value"] == 15 else "rest"                                         # noqa: E731
    order = (only.split(",") if only else []) + ["room", "record", "rest"]
    lines.sort(key=lambda r: (order.index(kind(r)), r["size"]))
    if only:
        lines = [r for r in lines if kind(r) in only.split(",")]
    routes = {}
    for cycles, walks in sets_on_file().items():
        best = sorted(walks, key=lambda w: (w[1], w[3]))[0][3]
        routes[best] = sorted({w[3] for w in walks})
    jobs = [(r, routes[r["route"]]) for r in lines]
    print(len(jobs), "sets to do", flush=True)
    with Pool(procs) as pool, open(out, "a") as fh:
        for line in pool.imap_unordered(one, jobs):
            fh.write(json.dumps(line) + "\n")
            fh.flush()
            print(line["size"], line["value"], "cost", line["cost"], "bound", line["bound"], "partitions",
                  line["result"]["partitions"], "cuts kept", [e["reach_the_bound"] for e in line["result"]["each"]],
                  "walks", line["walks_at_the_bound"], "not on file", len(line["not_on_file"]), "|", line["verdict"],
                  flush=True)
