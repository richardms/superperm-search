"""Where every main path of value 15 stands that the list of docs/every_path.md left without a verdict (section 7).

    python experiments/every_path/state15.py OUT.jsonl.gz COUNTS.json [PASS.jsonl ...] [bars=FILE ...] [few=FILE ...]

The run over the main paths of value 15 to 40 rows (section 3.2) left 11,547 of them open or untried.  Other runs of
this repository have decided some of them, because the same main path is a palindrome, a unit walked several times, or
a closed chain of rows cut open.  Here all verdicts are compared by text (a main path and its mirror image are one),
and later passes of the SAT finisher (PASS files: lines with route and result) are added.

Only verdicts for ANY finish with whole 2-cycles count (ARCHIVES).  Verdicts for mirror-symmetric finishes or with a
symbol barred are left out.

A closed chain of rows is one finish problem wherever it is cut.  The 1-cycles on the path are the same.  The
2-cycles that no loop may use are the same too: they are the 2-cycles of the permutations that the path leaves by a
step of two letters or by a join and of its last permutation, and the join that a cut drops would be left from the
permutation that becomes the last one.  So a verdict for a chain alone with loops (chain_parts.md, section 3.16)
holds for every main path that the chain gives.  Cut at a join of three letters the main path has the value of the
chain, cut at a join of four letters it has 5 more.  Codex found the same link in pull request 125.

OUT has one line for each of the 11,547: route, rows, result, by (the sources that decide it), and for the closed
chains the chain; COUNTS the totals.

For the main paths that stay open, bars= files (sat_bars.py, one symbol barred from the loops) and few= files
(sat_few.py; only its cases of at most one loop are read) add the fields "barred" and "at_most_one_loop": "dead" if in
one reading direction every symbol that has to be run is dead (one of each pair that the mirror renaming swaps, as in
sat_bars.py), "open" if they were run but some case is open.  Such a verdict holds only for finishes in which some
symbol has no loop (barred), or at most one loop.
"""
from __future__ import annotations

import collections
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from superperm.routes import lay, mirror, parse, unparse  # noqa: E402

LIST = "every_path/verdicts_value15_to_40_rows.jsonl.gz"
CHAINS = "chain_parts/closed_chains_verdicts.jsonl.gz"
ARCHIVES = {
    "palindromes (102)": ["long_palindromes/verdicts_pure.jsonl.gz", "sat_finish/mirror_value15_any_finish.jsonl.gz"],
    "repeated units (103, 105)": ["powers/verdicts_squares.jsonl.gz", "powers/verdicts_three_and_more_copies.jsonl.gz",
                                  "sat_finish/two_fold_chains.jsonl"],
    "one step up from 5,906 (75)": ["sat_finish/step_up.jsonl"],
}


def read(path):
    with (gzip.open(path, "rt") if str(path).endswith(".gz") else open(path)) as fh:
        return [json.loads(x) for x in fh]


def key(text: str) -> str:
    """One text for a main path and its mirror image, as in `canon.py`."""
    return min(text, mirror(text))


def cuts(text: str, n: int = 7):
    """Every cut of the closed chain `text`: the join that is dropped, the main path, and where it starts if the
    chain starts at 0."""
    laid = lay(text, n, 0)
    if laid is None or not laid.closes:
        raise ValueError(f"not a closed chain: {text!r}")
    whole = [(d, j or "321") for d, j in parse(text)]
    for i, (_, dropped) in enumerate(whole):
        turned = whole[i + 1:] + whole[:i + 1]
        yield dropped, unparse(turned[:-1] + [(turned[-1][0], "")]), int(laid.entries[(i + 1) % len(whole)])


def standing(data: Path, passes=()):
    """{route: line} for the listed main paths of value 15 that the run of section 3.2 did not decide."""
    out = {d["route"]: dict(route=d["route"], rows=d["rows"], result="open", by=[])
           for d in read(data / LIST) if d["value"] == 15 and d["result"] != "dead"}

    def note(route, result, source, **more):
        line = out.get(route)
        if line is None or result not in ("dead", "works"):
            return
        if line["result"] not in ("open", result):
            raise ValueError(f"{source} says {result} for {route}, before: {line}")
        line["result"] = result
        if source not in line["by"]:
            line["by"].append(source)
        line.update(more)

    for source, names in ARCHIVES.items():
        for name in names:
            for d in read(data / name):
                note(key(d["route"]), d["result"], source)
    for d in read(data / "carry_finish/step_up_5906.jsonl"):     # the direct search of #75 (Codex, PR 125)
        note(key(d["route"]), d["plain_search"], "one step up from 5,906 (75)")
    for d in read(data / CHAINS):
        if d["run"] == "alone_with_loops":
            for _, path, _ in cuts(d["chain"]):
                route = key(path)
                if route in out:
                    out[route]["closed_chain"] = d["chain"]
                    note(route, d["result"], "closed chain (112)")
    for name in passes:
        for d in read(name):
            note(key(d["route"]), d["result"], "SAT finisher, more time")
            line = out.get(key(d["route"]))
            if line is not None and d.get("sat_seconds"):
                line["sat_seconds"] = max(d["sat_seconds"], line.get("sat_seconds", 0))
    return out


def symbol_runs(out, files, field, k=None):
    """Add `field` to the open main paths from cases with one symbol each (see the module text)."""
    sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))
    from sat_bars import symbols_to_bar
    runs = collections.defaultdict(dict)
    for name in files:
        for d in read(name):
            if k is not None and d.get("k") != k:
                continue
            if d.get("least") or d.get("first"):       # only plain caps ("at most k loops of z") count here
                continue
            z = d["z"] if "z" in d else d["never_hop"][0]
            if runs[d["route"]].get(z) != "dead":
                runs[d["route"]][z] = d["result"]
    for text, zs in runs.items():
        line = out.get(key(text))
        if line is None or line["result"] != "open":
            continue
        dead = {z + 1 for z in symbols_to_bar(text)} <= {z for z, v in zs.items() if v == "dead"}
        if dead or line.get(field) != "dead":
            line[field] = "dead" if dead else "open"


def totals(out) -> dict:
    rows = sorted({d["rows"] for d in out.values()})
    at = collections.Counter((d["rows"], d["result"]) for d in out.values())
    alone = collections.Counter(d["by"][0] for d in out.values() if len(d["by"]) == 1)
    sym = collections.defaultdict(collections.Counter)
    for d in out.values():
        if d["result"] == "open":
            for f in FIELDS:
                sym[f, d["rows"]][d.get(f, "not run")] += 1
    any_ = collections.Counter(s for d in out.values() for s in d["by"])
    return dict(
        what="the main paths of value 15 to 40 rows that the run of section 3.2 left open or untried, after every "
             "verdict for any finish in this repository, compared by text",
        main_paths=len(out), dead=sum(d["result"] == "dead" for d in out.values()),
        works=sum(d["result"] == "works" for d in out.values()), open=sum(d["result"] == "open" for d in out.values()),
        by_rows=[dict(rows=m, dead=at[m, "dead"], works=at[m, "works"], open=at[m, "open"],
                      **{f: dict(sym[f, m]) for f in FIELDS if sym[f, m]}) for m in rows],
        open_by_symbols={f: dict(sum((sym[f, m] for m in rows), collections.Counter())) for f in FIELDS},
        decided_by={s: dict(all=any_[s], only=alone[s]) for s in sorted(any_)},
        cuts_of_closed_chains=dict(all=sum("closed_chain" in d for d in out.values()),
                                   open=sum("closed_chain" in d and d["result"] == "open" for d in out.values())))


FIELDS = ("barred", "at_most_one_loop")


if __name__ == "__main__":
    rest = sys.argv[3:]
    out = standing(ROOT / "data", [a for a in rest if "=" not in a])
    symbol_runs(out, [a[5:] for a in rest if a.startswith("bars=")], "barred")
    symbol_runs(out, [a[4:] for a in rest if a.startswith("few=")], "at_most_one_loop", k=1)
    counts = totals(out)
    with gzip.GzipFile(sys.argv[1], "wb", mtime=0) as fh:
        for d in sorted(out.values(), key=lambda d: (d["rows"], d["route"])):
            fh.write((json.dumps(d) + "\n").encode())
    with open(sys.argv[2], "w") as fh:
        json.dump(counts, fh, indent=1)
    print(json.dumps({k: v for k, v in counts.items() if k != "what"}))
