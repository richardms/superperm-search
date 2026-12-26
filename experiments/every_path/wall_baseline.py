"""Check the seven-symbol inputs to #151 before its 100,000-step pass.

From the PR root, with a separate checkout of the research branch at
85d80b27cd9af5351d71cd150bac4b292880f474, run

    python experiments/every_path/wall_baseline.py /path/to/research
    python experiments/every_path/wall_baseline.py /path/to/research --replay

Only --replay runs the unrestricted forest solver. Use NumPy 2.3.5 for the
recorded permutations, with compatible Numba. The CSV gives one replay
setting for each of 268 distinct unrestricted negatives. The cap
applies per search order. At cap 100000, settle includes a preliminary pass
of 3000 and reports total steps. Compare verdicts by route, never by summing
the sizes of two runs. No timeout is an exclusion.

#109 marked 1,522 of its 1,866 open paths untried in its unrestricted passes.
At least 99 of those 1,522 already had unrestricted attempts elsewhere. The
barred-symbol runs exclude a finish with a missing loop symbol on 1,519.
The other three have one unresolved symbol each. None of these comparisons
removes a path from the 1,866.

For a fixed search tree, the product of branching factors to depth k is
the reciprocal probability of sampling a given node there. Its expectation
(counting zero after a dive ends) gives the number of nodes at that depth.
Summing from depth one estimates all child visits. A search that stops at
a first solution or a cap may visit fewer. With two solution leaves at the
root, for example, the estimate is always two and the first success costs one.
"""
import argparse
import csv
import gzip
import json
import sys
from pathlib import Path


def records(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt") as stream:
        yield from map(json.loads, stream)


def check(data):
    paths = data / "every_path"
    state = {x["route"]: x for x in records(paths / "state_value15_27_to_40_rows.jsonl.gz")
             if x["result"] == "open"}
    untried = {x["route"] for x in records(paths / "verdicts_value15_to_40_rows.jsonl.gz")
               if x["route"] in state and x["tool"] == "none"}
    retried = {x["route"] for x in records(paths / "sat_passes_value15_35_to_40_rows.jsonl.gz")}
    cohort = untried - retried
    assert (len(state), len(cohort)) == (1866, 1522)
    short_paths = {t for t in state if state[t]["rows"] <= 33}
    assert cohort == short_paths | {t for t in untried if state[t]["rows"] == 35}
    assert sum(state[t]["rows"] == 35 for t in cohort) == 1100

    # Both allowed joins (321, 4321) are self-mirrors. Compare only unrestricted
    # attempts this way. Reversal can rename the symbol in a barred case.
    directions = {t: t for t in cohort}
    for t in cohort:
        short = t.replace("[4321]", "X")
        assert set(short) <= set("346X")
        backward = short[::-1].replace("X", "[4321]")
        assert backward == t or backward not in cohort
        directions[backward] = t

    near = {directions[x["route"]] for x in records(
        data / "near_palindromes/value15_left_open_by_settle.jsonl.gz") if x["route"] in directions}
    pal = {directions[x["route"]] for x in records(data / "long_palindromes/verdicts_pure.jsonl.gz")
           if x["route"] in directions and x["tool"] == "settle" and x["result"] == "open"}
    step = {directions[x["route"]] for x in records(data / "carry_finish/step_up_5906.jsonl")
            if x["route"] in directions and x["plain_search"] == "open"}
    counts = len(near), len(pal - near), len(step - near - pal)
    assert counts == (69, 8, 22)
    print("Earlier attempts in #132, #102 and #75 after deduplication", counts, "total", sum(counts))

    exceptions = {t for t in cohort if state[t]["barred"] == "open"}
    barred = {t for t in cohort if state[t]["barred"] == "dead"}
    few = {t for t in cohort if state[t]["at_most_one_loop"] == "dead"}
    assert few <= barred and (len(few), len(barred), len(exceptions)) == (1468, 1519, 3)
    print("Of 1,522, paths requiring at least one loop per symbol", len(barred))
    print("Of these, paths requiring at least two loops per symbol", len(few))

    # Only these exceptions need identifying by symbol. All seven were tested
    # on each. Keep a completed negative even if another pass timed out.
    sources = [paths / f"verdicts_value15_{span}_rows_one_symbol_barred.jsonl.gz"
               for span in ("27_to_33", "34_to_40")]
    sources.append(data / "sat_finish/mirror_value15_one_bar.jsonl")
    unresolved = {t: set(range(1, 8)) for t in exceptions}
    timeouts = set()
    for source in sources:
        for x in records(source):
            t = x["route"]
            if t in exceptions:
                z, = x["never_hop"]
                if x["result"] == "dead":
                    unresolved[t].discard(z)
                elif x["result"] == "open":
                    timeouts.add((t, z))
    for t in sorted(exceptions, key=lambda route: state[route]["rows"]):
        z, = unresolved[t]
        assert (t, z) in timeouts
        print(state[t]["rows"], "rows, barred symbol", z, "open", t)
    return state


def replay(root, state):
    sys.path.insert(0, str(root))
    from superperm.forest import settle

    inputs = Path(__file__).resolve().parents[2] / "data/every_path/wall_replay_151.csv"
    dead = set()
    with inputs.open(newline="") as stream:
        for row in csv.DictReader(stream):
            route = row["route"]
            if route in dead or state[route]["rows"] != int(row["rows"]):
                raise ValueError(f"duplicate or mismatched route: {route}")
            verdict, _, steps = settle(route, 7, cap=int(row["cap"]), seed=int(row["seed"]))
            if verdict != "dead" or steps != int(row["steps"]):
                raise ValueError(f"{route}: got {verdict} in {steps} steps")
            dead.add(route)
    if len(dead) != 268:
        raise ValueError(f"expected 268 distinct negatives, got {len(dead)}")
    print("Unrestricted negatives verified", len(dead))
    print("Outside this replay", len(state.keys() - dead))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    baseline = check(args.research / "data")
    if args.replay:
        replay(args.research, baseline)
