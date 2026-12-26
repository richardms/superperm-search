"""Reconcile the short loop-only cases of #132 with completed earlier searches."""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from superperm.kernel import tables  # noqa: E402
from superperm.routes import lay  # noqa: E402


def records(name):
    with gzip.open(ROOT / "data" / (name + ".jsonl.gz"), "rt") as f:
        yield from map(json.loads, f)


def loop_input(text):
    """Occupied 1-cycles and allowed whole loops, in the stored orientation."""
    path = lay(text)
    assert path.score == 15
    t = tables(7)
    on = np.zeros(t.n_cycles, bool)
    on[path.cycles] = True
    usable = on[t.tc_cycles].sum(axis=1) <= 1
    usable[list(path.forbidden)] = False
    return frozenset(path.cycles), frozenset(np.flatnonzero(usable))


def test_short_paths_against_prior_verdicts():
    raw = records("near_palindromes/value15_left_open_by_settle")
    left = {d["route"]: d for d in raw if d["result"] in
            ("open", "no finish with a symbol that never hops")}
    assert len(left) == 498

    powers = records("powers/verdicts_three_and_more_copies")
    repeated = {d["route"] for d in powers if d["result"] == "dead"} & left.keys()
    assert repeated == {"46646664666" * 3}

    source = "6666466646664664[312]5[213]464[132]5[312]4664666466646666"
    full = records("sat_finish/mirror_value15_any_finish")
    assert any(d["route"] == source and d["result"] == "dead" for d in full)
    problem = loop_input(source)
    assert tuple(map(len, problem)) == (200, 456)
    same = {s for s in left if loop_input(s) == problem}
    assert same == {"6666466646664664[312]" + middle + "[312]4664666466646666"
                    for middle in ("5[213]463[213]6", "6[132]363[213]6")}
    remaining = left.keys() - repeated - same
    assert Counter(left[s]["rows"] <= 36 for s in remaining) == {True: 473, False: 22}

    # This is a separate restricted result. Leave the route in remaining.
    pending = {(s, int(z)) for s in remaining for z, verdict in left[s]["barred"].items()
               if verdict != "dead"}
    assert pending == {("6664666446664664666466466646666", 2)}
    bars = records("every_path/verdicts_value15_27_to_33_rows_one_symbol_barred")
    assert pending <= {(d["route"], d["never_hop"][0]) for d in bars if d["result"] == "dead"}
