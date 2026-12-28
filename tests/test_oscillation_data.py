"""Data of issue 249 (docs/oscillation.md): price walks that charge loops and letters at another rate (D 4, MU 3)
from strings of issue 247, and walks back at the price of issues 242 and 247 (D 4, MU 1) from where they ended.

The walks are in `data/oscillation/oscillation_runs.jsonl.gz` (one line a step, with a field `run`), the counts in
`oscillation_summary.json` and the new strings, in canonical form, in `new_strings.txt.xz`.  A walk starts at a string
of `data/sideways` (by run and step, or by run and attempt of a kick) or at the last string of a walk here, never at
a copy; a step that took a string `data/sideways` holds already says so in `same_as` instead of writing it out.
"""
from __future__ import annotations

import collections
import gzip
import hashlib
import json
import lzma
import random
import re
import sys
import zipfile
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
for sub in ("price_walk", "region_walk", "region_control", "never_hop"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import hops as H  # noqa: E402
import lagrange_sweep as LS  # noqa: E402
import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402

DATA = ROOT / "data" / "oscillation"
SIDEWAYS = "data/sideways/sideways_runs.jsonl.gz"
NB = R.neighbours(7)
CYCLES = sorted(NB)
COUNTS = ("L", "X", "Y", "w3", "w4", "more")


def sha(k: str) -> str:
    return hashlib.sha256(k.encode()).hexdigest()[:16]


def counts(route: list) -> dict:
    c = PW.counts(route)
    return {k: c[k] for k in COUNTS}


@pytest.fixture(scope="module")
def summary():
    return json.loads((DATA / "oscillation_summary.json").read_text())


@pytest.fixture(scope="module")
def runs():
    rows = collections.defaultdict(list)
    for line in gzip.open(DATA / "oscillation_runs.jsonl.gz", "rt"):
        r = json.loads(line)
        rows[r["run"]].append(r)
    return dict(rows)


@pytest.fixture(scope="module")
def new():
    return [x for x in lzma.open(DATA / "new_strings.txt.xz", "rt").read().split("\n") if x]


@pytest.fixture(scope="module")
def sideways():
    return [json.loads(x) for x in gzip.open(ROOT / SIDEWAYS, "rt")]


def from_sideways(rows: list, ref: dict) -> str:
    """The string that a row of data/sideways wrote: a walk's step, its last step, or a kick of a hop run."""
    assert ref["data"] == SIDEWAYS
    if "attempt" in ref:
        got = [r for r in rows if r["run"] == ref["run"] and r.get("attempt") == ref["attempt"]
               and r.get("phase") == ref["phase"] == "kick" and r.get("status") == "found"]
    else:
        got = [r for r in rows if r["run"] == ref["run"] and r.get("status") == "found" and "string" in r]
        got = got[-1:] if ref["step"] == "last" else [r for r in got if r["step"] == ref["step"]]
    assert len(got) == 1, ref
    return got[0]["string"]


@pytest.fixture(scope="module")
def strings(runs, sideways):
    """run -> the strings of the walk: its start, then the string after each step (None where it did not move)."""
    out = {}
    for run, rows in runs.items():  # a walk that starts where another ends comes after it
        st = rows[0]["start"]
        s = out[st["run"]][-1] if "data" not in st else from_sideways(sideways, st)
        seq = [s]
        for r in rows[1:]:
            if r["status"] == "found":
                s = from_sideways(sideways, r["same_as"]) if "same_as" in r else r["string"]
            seq.append(s)
        out[run] = seq
    return out


def test_every_walk_starts_where_it_says(runs, strings, summary):
    assert list(runs) == list(summary["runs"])
    for run, rows in runs.items():
        head, s = rows[0], strings[run][0]
        route = PW.settle(s)
        assert R.string_of(route) == s
        assert {k: head[k] for k in COUNTS} == counts(route), run
        assert head["cost"] == PW.cost_of(route, head["D"], head["MU"]) and head["M"] == 720 - 5 * head["X"]
        assert summary["runs"][run]["start"] == head["start"]
        assert (head["D"], head["MU"], head["card"], head["size"]) == (4, 3 if run.startswith("out") else 1,
                                                                        "kmtotalizer", 80)
        if not run.startswith("out"):
            assert head["start"] == {"run": "out" + run[2:], "step": "last"}


def test_every_walk_draws_its_regions_from_its_seed(runs):
    for run, rows in runs.items():
        rng = random.Random(rows[0]["seed"])
        steps = rows[1:]
        assert [r["step"] for r in steps] == list(range(1, len(steps) + 1))
        for r in steps:
            assert (r["cycle"], r["region_seed"]) == (rng.choice(CYCLES), rng.randrange(10 ** 9)), (run, r["step"])


def outside_kept(route: list, free: set, s: str) -> bool:
    """Every piece of the route outside the region is in the new string letter for letter."""
    return all(R.string_of(piece) in s for piece in R.pieces(route, free) if R.one_cycle(piece[0]) not in free)


def test_every_step_is_a_superpermutation_at_its_price_that_keeps_the_rest(runs, strings):
    for run, rows in runs.items():
        head = rows[0]
        d, mu = head["D"], head["MU"]
        seq = strings[run]
        cur = (PW.settle(seq[0]), head["cost"])
        met = {seq[0]}
        for i, r in enumerate(rows[1:], start=1):
            if r["status"] != "found":
                assert r["status"] in ("none", "time") and "string" not in r and seq[i] == seq[i - 1]
                continue
            s = seq[i]
            assert N.is_superpermutation(s, 7) and s not in met, (run, r["step"])
            met.add(s)
            route = PW.settle(s)
            assert R.string_of(route) == s  # the tools write the string of a settled route
            assert {k: r[k] for k in COUNTS} == counts(route) and r["cost"] == PW.cost_of(route, d, mu) < cur[1]
            assert r["M"] == 720 - 5 * r["X"]
            assert ("same_as" in r) != ("string" in r) and ("name" in r) == ("string" in r)
            if "name" in r:
                assert r["name"] == sha(N.canon(s))
            free = LS.region_of(r["cycle"], head["size"], NB, r["region_seed"])
            assert outside_kept(cur[0], free, s), (run, r["step"])
            cur = (route, r["cost"])


def test_the_summary_counts_the_walks(runs, summary):
    for run, rows in runs.items():
        s, head, steps = summary["runs"][run], rows[0], rows[1:]
        assert s["regions"] == len(steps) and s["status"] == dict(collections.Counter(r["status"] for r in steps))
        moves = [[r["step"], r["L"], r["M"], r["cost"]] for r in steps if r["status"] == "found"]
        assert s["moves"] == moves and s["end_cost"] == (moves[-1][3] if moves else head["cost"])
        assert (s["start_L"], s["start_M"], s["start_cost"]) == (head["L"], head["M"], head["cost"])
        assert (s["D"], s["MU"], s["size"], s["seconds"], s["seed"]) == (head["D"], head["MU"], head["size"],
                                                                         head["seconds"], head["seed"])


def test_what_the_walks_did(summary, strings):
    """Outward, 6 steps in 180 regions, all to 5,908 in the end, the lowest M 605; back at the old price, 1 step in
    240 regions, and that one to the string the outward walk had started from."""
    S = summary["runs"]
    path = {run: [(L, M) for _, L, M, _ in S[run]["moves"]] for run in S}
    assert path["out_5906_635"] == [(5908, 610)] and path["out_5907_620"] == [(5908, 605)]
    assert path["out_5906_650"] == [(5906, 645), (5908, 620), (5908, 615), (5908, 610)]
    assert (S["out_5906_635"]["start_L"], S["out_5906_635"]["start_M"]) == (5906, 635)
    assert (S["out_5906_650"]["start_L"], S["out_5906_650"]["start_M"]) == (5906, 650)
    assert (S["out_5907_620"]["start_L"], S["out_5907_620"]["start_M"]) == (5907, 620)
    assert sum(len(S[r]["moves"]) for r in S if r.startswith("out")) == 6
    assert sum(S[r]["regions"] for r in S if r.startswith("out")) == 180
    assert sum(len(S[r]["moves"]) for r in S if r.startswith("in")) == 1
    assert sum(S[r]["regions"] for r in S if r.startswith("in")) == 240
    assert strings["in_5907_620"][-1] == strings["out_5907_620"][0]
    for run in S:  # the price of each walk: D 4, MU 3 is 23,060 + 4 X + 7 Y; D 4, MU 1 is 23,060 + 4 X + 5 Y
        mu = S[run]["MU"]
        for s in {strings[run][0], strings[run][-1]}:
            c = PW.counts(PW.settle(s))
            assert PW.cost_of(PW.settle(s), 4, mu) == 23060 + 4 * c["X"] + (7 if mu == 3 else 5) * c["Y"]


def named_in_data(names: set) -> set:
    """Which of these short names a data file other than this note's holds (gzip, xz and npz unpacked)."""
    seen = set()
    for p in sorted((ROOT / "data").rglob("*")):
        if not p.is_file() or p.is_relative_to(DATA):
            continue
        raw = [SS.contents(p, DATA)]
        if p.suffix == ".gz":
            raw = [gzip.decompress(raw[0])]
        elif p.suffix == ".xz":
            raw = [lzma.decompress(raw[0])]
        elif p.suffix == ".npz":
            with zipfile.ZipFile(p) as z:
                raw = [z.read(m) for m in z.namelist()]
        seen |= {n for n in names for b in raw if n.encode() in b or n.encode("utf-32-le") in b}
    return seen


@pytest.fixture(scope="module")
def scan(new):
    """The classes of the new strings' lengths that each other data file writes out (as `stored_strings` reads it),
    but for the corpus's copies of this folder's strings."""
    lengths = sorted({len(k) for k in new})
    pat = re.compile("(?<![0-9])[1-7]{%d,%d}(?![0-9])" % (lengths[0], lengths[-1]))
    out = {}
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and not p.is_relative_to(DATA):
            ks = {N.canon(w) for t in SS.texts(p, DATA) for w in pat.findall(t)}
            out[p] = {k for k in ks if len(k) in lengths and N.is_superpermutation(k, 7)}
    return out


def test_the_new_strings(runs, summary, new, scan):
    took = {N.canon(r["string"]) for rows in runs.values() for r in rows if "string" in r}
    assert set(new) == took and len(new) == len(took) == 6
    assert new == sorted(new, key=lambda k: (len(k), sha(k)))
    assert not took & set().union(*scan.values()) and not named_in_data({sha(k) for k in took})
    rows = []
    for k in new:
        route = R.route_of(k, 7)
        c = PW.counts(route)
        assert R.string_of(route) == k and c["L"] == 5765 + c["X"] + c["Y"]  # spelled tightly by its own route
        rows.append((sha(k), len(k), 720 - 5 * c["X"], c["X"], c["Y"], c["w3"], c["w4"], H.never_hopping(k, 7),
                     H.hop_counts(k, 7)))
    keys = ("name", "length", "M", "X", "Y", "w3", "w4", "never", "hops")
    assert [tuple(x[k] for k in keys) for x in summary["new"]] == rows
    assert summary["new_by_length"] == {"5906": 1, "5908": 5}
    low = min((r for r in rows if r[1] == 5908), key=lambda r: r[2])
    assert low[2] == 605 and len(low[7]) == 4  # the lowest M, and three symbols hop
    assert all(len(r[7]) == 5 for r in rows if r[2] > 605)  # in the others only two do


def test_the_lowest_m_stored_above_the_record_s_kind(summary, scan):
    """Over the data files the summary lists: exactly, when they are all here unchanged; otherwise as bounds.  At
    5,908 the lowest M above 415 was 615, so the new 5,908 with M 605 is lower; at 5,906 it was 635."""
    got, complete = set(), True
    for s in summary["sources"]:
        p = ROOT / s["path"]
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != s["sha256"]:
            complete = False
            continue
        assert scan[p], s["path"]
        got |= scan[p]
    low = {}
    for k in got:
        m = 720 - 5 * PW.counts(R.route_of(k, 7))["X"]
        if m > 415:
            low[str(len(k))] = min(low.get(str(len(k)), m), m)
    want = summary["lowest_stored_M_above_415"]
    assert want == {"5906": 635, "5908": 615}
    for L, m in low.items():
        assert m == want[L] if complete else m >= want[L]
    if complete:
        assert set(low) == set(want)


def test_regions_settled_by_the_bound_come_out_again(runs, strings):
    """Two regions of an outward walk and two of a walk back that the Lagrangian bound alone settled: the same
    answer from the tools here (the bound does not depend on the SAT encoding)."""
    pytest.importorskip("numba")
    done = 0
    for run in ("out_5906_650", "in_5906_635"):
        rows, seq = runs[run], strings[run]
        head = rows[0]
        picks = [(r, seq[i - 1]) for i, r in enumerate(rows[1:], start=1)
                 if r["status"] == "none" and r["by"] == "lagrange"][:2]
        for r, s in picks:
            free = LS.region_of(r["cycle"], head["size"], NB, r["region_seed"])
            status, got, info = PW.resolve(PW.settle(s), free, head["D"], head["MU"], 60, card="kmtotalizer")
            assert status == "none" and got is None and info["by"] == "lagrange", (run, r["step"])
            done += 1
    assert done == 4
