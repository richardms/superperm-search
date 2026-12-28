"""Data of issue 247 (docs/sideways.md): price walks at the strings where the walks of issue 242 stopped (M 630), with
sideways steps, without them on other regions, and basin hopping and a search for 5,905 around the strings of 5,906
they reached.

The runs are in `data/sideways/sideways_runs.jsonl.gz` (one line a step, attempt phase or region, with a field `run`),
the counts in `sideways_summary.json` and the new strings, in canonical form, in `new_strings.txt.xz`.  A run starts at
the last string of a walk of issue 242 (`data/empty_middle`, by run and step) or of a walk here, never at a copy.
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

DATA = ROOT / "data" / "sideways"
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
    return json.loads((DATA / "sideways_summary.json").read_text())


@pytest.fixture(scope="module")
def runs():
    rows = collections.defaultdict(list)
    for line in gzip.open(DATA / "sideways_runs.jsonl.gz", "rt"):
        r = json.loads(line)
        rows[r["run"]].append(r)
    return dict(rows)


@pytest.fixture(scope="module")
def new():
    return [x for x in lzma.open(DATA / "new_strings.txt.xz", "rt").read().split("\n") if x]


@pytest.fixture(scope="module")
def starts(runs):
    """The start string of each walk and hop run, from its reference."""
    em = collections.defaultdict(list)
    for line in gzip.open(ROOT / "data" / "empty_middle" / "empty_middle_runs.jsonl.gz", "rt"):
        r = json.loads(line)
        em[r["run"]].append(r)
    out, last = {}, {}
    for run, rows in runs.items():
        head = rows[0]
        if head["kind"] == "around":
            continue
        st = head["start"]
        if "data" in st:
            assert st["data"] == "data/empty_middle/empty_middle_runs.jsonl.gz"
            found = [r for r in em[st["run"]] if r.get("status") == "found"]
            assert found[-1]["step"] == st["step"]  # the last string that walk took
            out[run] = found[-1]["string"]
        elif "attempt" in st:  # a string that a kick of a hop run took
            assert st["phase"] == "kick"
            out[run] = [r["string"] for r in runs[st["run"]] if r.get("attempt") == st["attempt"]
                        and r.get("phase") == "kick" and r.get("status") == "found"][0]
        else:
            assert st["step"] == "last"
            out[run] = last[st["run"]]
        s = out[run]
        if head["kind"] == "walk":
            for r in rows[1:]:
                if r["status"] in ("found", "side"):
                    s = r["string"]
        else:  # the best string of a hop run: where its last kept attempt ended
            best = cur = s
            for r in rows[1:]:
                if r["phase"] == "kick":
                    cur = best
                if r.get("status") == "found":
                    cur = r["string"]
                if r["phase"] == "end" and r["kept"]:
                    best = cur
            s = best
        last[run] = s
    return out


def test_every_run_starts_where_it_says(runs, starts, summary):
    for run, s in starts.items():
        head = runs[run][0]
        route = PW.settle(s)
        assert R.string_of(route) == s
        assert {k: head[k] for k in COUNTS} == counts(route), run
        assert head["cost"] == PW.cost_of(route, head["D"], head["MU"]) and head["M"] == 720 - 5 * head["X"]
        assert summary["runs"][run]["start"] == head["start"]
        assert (head["D"], head["MU"], head["card"]) == (4, 1, "kmtotalizer")


def test_every_run_draws_its_regions_from_its_seed(runs):
    for run, rows in runs.items():
        head = rows[0]
        if head["kind"] == "around":
            continue
        rng = random.Random(head["seed"])
        kick = None
        for r in rows[1:]:
            if head["kind"] == "walk":
                assert (r["cycle"], r["region_seed"]) == (rng.choice(CYCLES), rng.randrange(10 ** 9)), (run, r["step"])
            elif r["phase"] == "kick":
                assert (r["cycle"], r["region_seed"]) == (rng.choice(CYCLES), rng.randrange(10 ** 9))
                kick = LS.region_of(r["cycle"], head["size"], NB, r["region_seed"])
            elif r["phase"] == "down":
                assert r["cycle"] in kick
                assert (r["cycle"], r["region_seed"]) == (rng.choice(sorted(kick)), rng.randrange(10 ** 9))


def outside_kept(route: list, free: set, s: str) -> bool:
    """Every piece of the route outside the region is in the new string letter for letter."""
    return all(R.string_of(piece) in s for piece in R.pieces(route, free) if R.one_cycle(piece[0]) not in free)


def test_every_move_is_a_superpermutation_at_its_price_that_keeps_the_rest(runs, starts):
    for run, rows in runs.items():
        head = rows[0]
        if head["kind"] == "around":
            continue
        d, mu = head["D"], head["MU"]
        s0 = starts[run]
        met = {s0}
        best = cur = (PW.settle(s0), head["cost"])
        for r in rows[1:]:
            if head["kind"] == "hop":
                if r["phase"] == "end":
                    assert r["cost"] == cur[1] and r["kept"] == (cur[1] < best[1]) and r["best"] == min(best[1], cur[1])
                    if r["kept"]:
                        best = cur
                    continue
                if r["phase"] == "kick":
                    cur = best
            if r["status"] not in ("found", "side"):
                assert "string" not in r
                continue
            s = r["string"]
            assert N.is_superpermutation(s, 7) and s not in met, (run, r.get("step"), r.get("attempt"))
            met.add(s)
            route = PW.settle(s)
            assert R.string_of(route) == s  # the tools write the string of a settled route
            assert {k: r[k] for k in COUNTS} == counts(route) and r["cost"] == PW.cost_of(route, d, mu)
            assert r["M"] == 720 - 5 * r["X"] and r["name"] == sha(N.canon(s))
            if head["kind"] == "walk":
                assert r["cost"] < cur[1] if r["status"] == "found" else r["cost"] <= cur[1]
            elif r["phase"] == "kick":
                assert r["cost"] <= best[1] + head["slack"]
            else:
                assert r["cost"] < cur[1]
            free = LS.region_of(r["cycle"], head["size"], NB, r["region_seed"])
            assert outside_kept(cur[0], free, s), (run, r.get("step"), r.get("attempt"))
            cur = (route, r["cost"])


def test_sideways_steps_come_only_after_a_none_and_only_in_sideways_walks(runs):
    for run, rows in runs.items():
        head = rows[0]
        if head["kind"] != "walk":
            continue
        for r in rows[1:]:
            assert ("side" in r) == (head["sideways"] and r["status"] in ("none", "side")), (run, r["step"])
            if "side" in r:
                assert (r["side"] == "found") == (r["status"] == "side") and r["side"] in ("found", "none", "time")


def test_the_summary_counts_the_runs(runs, summary):
    assert set(summary["runs"]) == set(runs)
    for run, rows in runs.items():
        s = summary["runs"][run]
        head = rows[0]
        assert s["kind"] == head["kind"]
        if head["kind"] == "walk":
            steps = rows[1:]
            assert [r["step"] for r in steps] == list(range(1, len(steps) + 1)) and s["regions"] == len(steps)
            assert s["status"] == dict(collections.Counter(r["status"] for r in steps))
            assert s["side"] == dict(collections.Counter(r["side"] for r in steps if "side" in r))
            moves = [[r["step"], r["status"], r["L"], r["M"], r["cost"]] for r in steps if "string" in r]
            assert s["moves"] == moves and s["sideways"] == head["sideways"]
            assert s["end_cost"] == (moves[-1][4] if moves else head["cost"])
        elif head["kind"] == "hop":
            ends = [r for r in rows[1:] if r["phase"] == "end"]
            assert s["attempts"] == len(ends) == head["attempts"] and s["kept"] == sum(r["kept"] for r in ends)
            got = collections.Counter(f"{r['phase']} {r['status']}" for r in rows[1:] if r["phase"] != "end")
            assert s["status"] == dict(sorted(got.items())) and s["best_cost"] == ends[-1]["best"]
        else:
            assert s["regions"] == len(rows) and s["status"] == dict(collections.Counter(r["status"] for r in rows))
            assert s["by"] == dict(collections.Counter(r["by"] for r in rows))


def test_the_walk_that_went_on_to_5906(summary):
    """With the regions of seed 11, the walk from the 5,908 where issue 242's walk `from_5908_a` stopped went on to
    four strings of 5,906 with M 650 down to 635; with sideways steps on the same regions it ran out of time where
    the plain walk took its second step, and took only sideways steps after it."""
    plain, side = summary["runs"]["plain_5908_s11"], summary["runs"]["side_5908_s11"]
    assert plain["start"]["run"] == side["start"]["run"] == "from_5908_a" and plain["start_M"] == 630
    assert [(L, M) for _, _, L, M, _ in plain["moves"]] == [(5908, 625), (5907, 630), (5906, 650), (5906, 645),
                                                            (5906, 640), (5906, 635)]
    assert side["moves"][0] == plain["moves"][0] and {st for _, st, *_ in side["moves"][1:]} == {"side"}


def test_the_search_for_5905_around_the_strings_of_5906(runs, summary, new):
    s = summary["runs"]["around_5906_k100"]
    rows = runs["around_5906_k100"]
    fam = sorted({N.canon(r["string"]) for r in runs["plain_5908_s11"] if "string" in r and r["L"] == 5906},
                 key=lambda k: hashlib.sha256(k.encode()).hexdigest())  # numbered as family_relink.family
    assert s["from_runs"] == ["plain_5908_s11"] and [sha(k) for k in fam] == s["strings"] and len(fam) == 4
    assert set(fam) <= set(new)
    got = [(r["a"], r["cycle"]) for r in rows]
    want = [(a, c) for a in range(len(fam)) for c in CYCLES[::s["every"]]]
    assert sorted(got) == sorted(want) and len(got) == len(set(got))
    for r in rows:
        assert r["a_sha"] == sha(fam[r["a"]]) and r["target"] == 5905 and r["size"] == s["size"] == 100
        assert r["status"] in ("none", "time") and r["found"] == [] and r["again"] == 0


@pytest.fixture(scope="module")
def scan():
    """The classes of 5,905 to 5,912 letters that each other data file writes out (as `stored_strings` reads it), but
    for the corpus's copies of this folder's strings."""
    pat = re.compile("(?<![0-9])[1-7]{5905,5912}(?![0-9])")
    out = {}
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and not p.is_relative_to(DATA):
            ks = {N.canon(w) for t in SS.texts(p, DATA) for w in pat.findall(t)}
            out[p] = {k for k in ks if len(set(k)) == 7 and N.is_superpermutation(k, 7)}
    return out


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


def test_the_new_strings(runs, summary, new, scan):
    """Every string a run took, in canonical form, is new; those that their own order does not spell tightly when
    read from the canonical end (a loose spelling of another order, as a kick can find) are listed apart."""
    took = {N.canon(r["string"]) for rows in runs.values() for r in rows if "string" in r}
    loose = sorted((k for k in took if R.string_of(R.route_of(k, 7)) != k), key=lambda k: (len(k), sha(k)))
    assert [x["name"] for x in summary["loose"]] == [sha(k) for k in loose]
    for x, k in zip(summary["loose"], loose):
        t = N.canon(R.string_of(PW.settle(k)))
        assert x["tight"] == sha(t) and x["tight_length"] == len(t) <= len(k) == x["length"]
    assert set(new) == took - set(loose) and len(new) == len(set(new))
    assert new == sorted(new, key=lambda k: (len(k), sha(k)))
    stored = set().union(*scan.values())
    assert not took & stored and not named_in_data({sha(k) for k in took})
    rows = []
    for k in new:
        route = R.route_of(k, 7)
        c = PW.counts(route)
        assert R.string_of(route) == k and c["L"] == 5765 + c["X"] + c["Y"]  # spelled tightly by its own route
        rows.append((sha(k), len(k), 720 - 5 * c["X"], c["X"], c["Y"], c["w3"], c["w4"], H.never_hopping(k, 7),
                     H.hop_counts(k, 7)))
    keys = ("name", "length", "M", "X", "Y", "w3", "w4", "never", "hops")
    assert [tuple(x[k] for k in keys) for x in summary["new"]] == rows
    assert summary["new_by_length"] == {str(L): n for L, n in sorted(collections.Counter(len(k) for k in new).items())}
    assert summary["new_middle"] == sum(420 <= m <= 705 for _, _, m, *_ in rows) == len(new)
    assert all(len(never) == 5 for name, L, m, x, y, w3, w4, never, hops in rows if L == 5906)  # Pantone's build


def test_no_stored_string_of_5906_lies_in_the_middle(summary, scan):
    """The census of M over the data files the summary lists: exactly, when those files are all here unchanged;
    otherwise over those that are, as bounds.  The record's kind of 5,906 reaches M 415 at most."""
    C = summary["census"]
    got, complete = set(), True
    for s in C["sources"]:
        p = ROOT / s["path"]
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != s["sha256"]:
            complete = False
            continue
        assert len(scan[p]) == s["classes"], s["path"]
        got |= scan[p]
    by = collections.defaultdict(list)
    for k in got:
        by[len(k)].append(720 - 5 * PW.counts(R.route_of(k, 7))["X"])
    for L, ms in by.items():
        s = C["by_length"][str(L)]
        mine = dict(classes=len(ms), M=[min(ms), max(ms)], middle=sum(420 <= m <= 705 for m in ms))
        if complete:
            assert mine == s, L
        else:
            assert mine["classes"] <= s["classes"] and s["M"][0] <= mine["M"][0] and mine["M"][1] <= s["M"][1]
    assert C["by_length"]["5905"]["middle"] == C["by_length"]["5906"]["middle"] == 0
    assert C["by_length"]["5906"]["M"][1] == 415
    if complete:
        assert set(map(str, by)) == set(C["by_length"]) and len(got) == C["classes"]


def test_regions_settled_by_the_bound_come_out_again(runs, starts):
    """A few regions that the Lagrangian bound alone settled: the same answer from the tools here (the bound does not
    depend on the SAT encoding)."""
    pytest.importorskip("numba")
    done = 0
    for run in ("plain_5908_s11", "down_5906_s22"):
        rows = runs[run]
        head = rows[0]
        s = starts[run]
        picks = []
        for r in rows[1:]:
            if r["status"] == "none" and r["by"] == "lagrange" and len(picks) < 2:
                picks.append((r, s))
            if "string" in r:
                s = r["string"]
        for r, s in picks:
            free = LS.region_of(r["cycle"], head["size"], NB, r["region_seed"])
            status, got, info = PW.resolve(PW.settle(s), free, head["D"], head["MU"], 60, card="kmtotalizer")
            assert status == "none" and got is None and info["by"] == "lagrange", (run, r["step"])
            done += 1
    assert done == 4
