"""Tests of the price walks of issue 140 (data/price_walk/, experiments/price_walk/price_walk.py): every step of every
run, the strings the walks took, the summary, the new strings, and a replay of the first steps of the walk with D 2."""
from __future__ import annotations

import collections
import gzip
import itertools
import json
import random
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "price_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))

import family_relink as FR  # noqa: E402
import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import region_relink as RL  # noqa: E402
import stored_strings as SS  # noqa: E402

DATA = ROOT / "data" / "price_walk"
# issue 226's walks met one of these strings again; its data lists it among the strings stored before
LATER = ROOT / "data" / "price_walk_harvest"
COUNTS = ("L", "X", "Y", "w3", "w4", "more")
SETTINGS = ("start", "D", "MU", "size", "seconds", "seed", "cap")


@pytest.fixture(scope="module")
def runs():
    out = {}
    for line in gzip.open(DATA / "price_walk_runs.jsonl.gz", "rt"):
        r = json.loads(line)
        out.setdefault(r["run"], []).append(r)
    return out


@pytest.fixture(scope="module")
def summary():
    return json.loads((DATA / "price_walk_summary.json").read_text())


@pytest.fixture(scope="module")
def new_lines():
    return [x.split() for x in (DATA / "new_strings.txt").read_text().splitlines()]


def taken(rows):
    return [r for r in rows if r["status"] == "found"]


def start_of(start, runs):
    """The start string of a run: `published:I`, `FILE:I` (family_relink order) or `RUN:I` (that run's I-th step)."""
    src, i = start.rsplit(":", 1)
    if src == "published":
        return RL.published()[int(i)]
    if src in runs:
        return taken(runs[src][1:])[int(i)]["string"]
    return FR.family(str(ROOT / src))[int(i)]


def every_order(route, free, maxw=4):
    """Every order of the region's nodes with joins of at most maxw letters between them: the route it makes and the
    settled route of the string it spells (exhaustive: for regions of a few nodes only)."""
    nodes = R.pieces(route, free)
    n = len(route[0])
    out = []
    for order in itertools.permutations(range(len(nodes))):
        if all(R.weight(nodes[a][-1], nodes[b][0]) <= maxw for a, b in zip(order, order[1:])):
            tour = [p for i in order for p in nodes[i]]
            out.append((tour, PW.settle(R.string_of(tour), n)))
    return out


def test_resolve_agrees_with_every_order_at_four_symbols():
    """At four symbols every order of a small region's nodes can be tried: `resolve` finds a route exactly when one
    of them costs less at the changed price and keeps the cap both as it is and settled, and a route it finds is
    settled, costs less and keeps the cap."""
    nb = R.neighbours(4)
    checked = collections.Counter()
    for seed in range(1, 25):
        rng = random.Random(seed)
        route = R.route_of(R.greedy(4, rng), 4)
        if seed % 2:  # a worse route: a block of it shuffled, so that the regions hold shorter routes
            i = rng.randrange(len(route) - 6)
            block = route[i:i + 6]
            rng.shuffle(block)
            route = route[:i] + block + route[i + 6:]
        for _ in range(4):
            free = R.region_around(rng.choice(sorted(nb)), rng.choice([1, 2]), nb, rng)
            if len(R.pieces(route, free)) > 7:
                continue
            orders = every_order(route, free)
            for d, mu in ((1, 0), (2, 1), (1, 1), (2, -1), (3, 1)):
                below = PW.cost_of(route, d, mu)
                ys = [max(PW.counts(t)["Y"], PW.counts(x)["Y"]) for t, x in orders
                      if PW.cost_of(t, d, mu) < below and PW.cost_of(x, d, mu) < below]
                for cap in [None] + ([min(ys), min(ys) - 1] if ys else [PW.counts(route)["Y"]]):
                    status, new, info = PW.resolve(route, free, d, mu, 60, cap=cap)
                    want = any(cap is None or y <= cap for y in ys)
                    assert status == ("found" if want else "none"), (seed, sorted(free), d, mu, cap, info)
                    if new is not None:
                        assert sorted(new) == sorted(route) and new == PW.settle(R.string_of(new), 4)
                        assert PW.cost_of(new, d, mu) < PW.cost_of(route, d, mu)
                        assert cap is None or PW.counts(new)["Y"] <= cap
                    checked[(status, cap is not None, info.get("by"))] += 1
    # both answers, with and without a cap, and the cap's encoding at work in SAT
    assert checked[("found", True, "sat")] >= 5 and checked[("none", True, "sat")] >= 5, checked
    assert checked[("found", False, "sat")] >= 5 and sum(v for k, v in checked.items() if k[0] == "none") >= 20


def test_prices_the_model_cannot_take_are_refused():
    route = R.route_of(R.greedy(4, random.Random(1)), 4)
    free = set(route[:6])
    for d, mu in ((1, -2), (0, 1), (2, -3)):
        with pytest.raises(ValueError):
            PW.resolve(route, free, d, mu, 60)
    assert PW.resolve(route, free, 2, -2, 60)[0] in ("found", "none")


def test_the_starts_of_the_runs_are_read_again(runs):
    for rows in runs.values():
        head = rows[0]
        assert PW.settle(PW.start_string(head["start"])) == PW.settle(start_of(head["start"], runs))


def test_every_run_draws_its_regions_from_its_seed(runs):
    cycles = sorted(R.neighbours(7))
    assert len(runs) == 8
    for rows in runs.values():
        head, steps = rows[0], rows[1:]
        assert head["step"] == 0 and [r["step"] for r in steps] == list(range(1, len(steps) + 1))
        rng = random.Random(head["seed"])
        for r in steps:
            assert (r["cycle"], r["region_seed"]) == (rng.choice(cycles), rng.randrange(10 ** 9))
            assert r["status"] in ("found", "none", "time") and (r["status"] == "found") == ("string" in r)
            assert r["by"] == "sat" or r["status"] == "none"


def test_every_string_taken_is_a_superpermutation_with_its_counts_and_a_lower_cost(runs):
    for rows in runs.values():
        head = rows[0]
        d, mu, cap = head["D"], head["MU"], head["cap"]
        route = PW.settle(start_of(head["start"], runs))
        assert {k: head[k] for k in COUNTS} == PW.counts(route) and head["cost"] == PW.cost_of(route, d, mu)
        prev = head["cost"]
        for r in taken(rows[1:]):
            s = r["string"]
            assert N.is_superpermutation(s, 7) and len(s) == r["L"]
            route = R.route_of(s, 7)
            assert R.string_of(route) == s
            assert {k: r[k] for k in COUNTS} == PW.counts(route)
            assert r["cost"] == PW.cost_of(route, d, mu) <= prev - 1
            assert cap is None or r["Y"] <= cap
            prev = r["cost"]


def test_the_descents_keep_the_start_cap_and_find_nothing(runs):
    descents = [rows for run, rows in runs.items() if run.startswith("descent")]
    assert len(descents) == 3
    for rows in descents:
        head = rows[0]
        assert (head["D"], head["MU"], head["cap"]) == (1, 0, head["Y"])
        assert not taken(rows[1:])
    for run, rows in runs.items():
        if not run.startswith("descent"):
            assert rows[0]["cap"] is None


def test_the_summary_counts_the_runs(runs, summary):
    assert set(summary) == set(runs) | {"new_strings", "published_met"}
    for run, rows in runs.items():
        s, head, steps = summary[run], rows[0], rows[1:]
        assert {k: s[k] for k in SETTINGS} == {k: head[k] for k in SETTINGS}
        status = [r["status"] for r in steps]
        assert (s["regions"], s["found"], s["none"], s["time"]) == (
            len(steps), status.count("found"), status.count("none"), status.count("time"))
        assert s["start_counts"] == {k: head[k] for k in COUNTS}
        assert s["path"] == [[r["step"], r["L"], 1 + r["w3"] + r["w4"] + r["more"], 720 - 5 * r["X"]]
                             for r in taken(steps)]
        last = taken(steps)[-1] if taken(steps) else None
        assert s["last_taken"] == (dict(step=last["step"], **{k: last[k] for k in COUNTS}) if last else None)
        assert s["stopped_by_hand"] == (run != "probe_p0_D1_mu1_k50")


def test_the_strings_of_5905_are_published_and_the_others_listed_as_new(runs, summary, new_lines):
    met = {}
    for run, rows in runs.items():
        for r in taken(rows[1:]):
            met.setdefault(N.canon(r["string"]), (run, r["step"]))
    short = {c for c in met if len(c) <= 5905}
    assert short <= {N.canon(s) for s in RL.published()} and len(short) == 3
    assert summary["published_met"] == sorted(
        [dict(name=RL.sha(c), first_run=met[c][0], first_step=met[c][1]) for c in short], key=lambda e: e["name"])
    assert {x[4] for x in new_lines} == set(met) - short and len(new_lines) == 32
    for length, name, run, step, s in new_lines:
        assert len(s) == int(length) > 5905 and RL.sha(s) == name and N.canon(s) == s and met[s] == (run, int(step))
    assert new_lines == sorted(new_lines, key=lambda x: (int(x[0]), x[1]))
    assert summary["new_strings"] == [dict(length=int(x[0]), name=x[1], run=x[2], step=int(x[3])) for x in new_lines]


def test_no_other_data_file_holds_a_new_string(new_lines):
    new = {x[4] for x in new_lines}
    names = {x[1] for x in new_lines}
    lengths = {len(s) for s in new}
    pat = re.compile("(?<![0-9])[1-7]{%d,%d}(?![0-9])" % (min(lengths), max(lengths)))
    words, seen = set(), set()
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and not p.is_relative_to(DATA) and not p.is_relative_to(LATER):
            for t in SS.texts(p, DATA):  # but for the corpus's copies of this folder's
                words.update(w for w in pat.findall(t) if len(w) in lengths)
                seen.update(n for n in names if n in t)
    stored = {N.canon(w) for w in words if len(set(w)) == 7 and N.is_superpermutation(w, 7)}
    assert not stored & new and not seen


def test_the_tool_replays_the_first_steps_of_the_walk_with_d_2(runs, tmp_path):
    pytest.importorskip("numba")  # the Lagrangian bound compiled; the plain one gives the same numbers, slowly
    rows = runs["walk_p0_D2_mu1_k80"]
    head = rows[0]
    out = tmp_path / "walk.jsonl"
    # a longer time limit than the run's 60 seconds, so that a slow machine answers as the run did (none ran out)
    assert not any(r["status"] == "time" for r in rows[1:24])
    PW.walk(head["start"], head["D"], head["MU"], head["size"], 600, 23, head["seed"], str(out), head["cap"])
    got = [json.loads(x) for x in open(out)]
    assert {k: got[0][k] for k in SETTINGS if k != "seconds"} == {k: head[k] for k in SETTINGS if k != "seconds"}

    def same(r):
        return {k: v for k, v in r.items() if k not in ("run", "seconds")}

    assert [same(r) for r in got[1:]] == [same(r) for r in rows[1:24]]
    assert [r["step"] for r in taken(got[1:])] == [22, 23]
