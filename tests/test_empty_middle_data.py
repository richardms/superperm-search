"""Data of issue 242 (docs/empty_middle.md): price walks from the stored Pantone-type strings into the middle of the
scale of issue 50, where no stored string lies, and a search for strings of 5,906 around the middle strings of 5,907.

The runs are in `data/empty_middle/empty_middle_runs.jsonl.gz` (one line a step, with a field `run`), the counts in
`empty_middle_summary.json` and the new strings, in canonical form, in `new_strings.txt.xz`.  A step that met a
published string keeps only that string's index and renaming, so that no copy of a stored string is written here.
"""
from __future__ import annotations

import collections
import gzip
import hashlib
import inspect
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
import region_relink as RL  # noqa: E402
import stored_strings as SS  # noqa: E402

DATA = ROOT / "data" / "empty_middle"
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
    return json.loads((DATA / "empty_middle_summary.json").read_text())


@pytest.fixture(scope="module")
def runs():
    rows = collections.defaultdict(list)
    for line in gzip.open(DATA / "empty_middle_runs.jsonl.gz", "rt"):
        r = json.loads(line)
        rows[r["run"]].append(r)
    return dict(rows)


@pytest.fixture(scope="module")
def new():
    return [x for x in lzma.open(DATA / "new_strings.txt.xz", "rt").read().split("\n") if x]


@pytest.fixture(scope="module")
def walks(runs):
    """For each price walk: the start string and the string of each row (the string the walk stands on after it)."""
    pub = RL.published()
    out = {}
    for run, rows in runs.items():
        head = rows[0]
        if "D" not in head:
            continue
        st = head["start"]
        if "file" in st:
            s = (ROOT / st["file"]).read_text().split("\n")[st["line"] - 1].strip()
        elif "published" in st:
            s = pub[st["published"]]
        else:
            s = out[st["run"]][-1]
        seq = [s]
        for r in rows[1:]:
            if r["status"] == "found":
                if "string" in r:
                    s = r["string"]
                else:
                    p = r["as_published"]
                    t = "".join(p["renaming"][int(c) - 1] for c in pub[p["index"]])
                    s = t[::-1] if p["reversed"] else t
            seq.append(s)
        out[run] = seq
    return out


def test_every_walk_starts_where_it_says(runs, walks, summary):
    for run, seq in walks.items():
        head = runs[run][0]
        route = PW.settle(seq[0])
        assert {k: head[k] for k in COUNTS} == counts(route), run
        assert head["cost"] == PW.cost_of(route, head["D"], head["MU"]) and head["M"] == 720 - 5 * head["X"]
        s = summary["runs"][run]
        assert s["start"] == head["start"] and s["start_counts"] == dict(L=head["L"], M=head["M"])
        if "file" in head["start"]:  # a stored Pantone-type string (or, for the walk towards the record, the
            # record's kind), in canonical form as the corpus writes it
            assert seq[0] == N.canon(seq[0])


def test_every_walk_draws_its_regions_from_its_seed(runs, walks):
    for run in walks:
        rows = runs[run]
        rng = random.Random(rows[0]["seed"])
        for r in rows[1:]:
            assert (r["cycle"], r["region_seed"]) == (rng.choice(CYCLES), rng.randrange(10 ** 9)), (run, r["step"])


def test_every_step_taken_is_a_cheaper_superpermutation_that_keeps_the_rest(runs, walks):
    for run, seq in walks.items():
        rows = runs[run]
        head = rows[0]
        route, cost = PW.settle(seq[0]), head["cost"]
        for r, s in zip(rows[1:], seq[1:]):
            if r["status"] != "found":
                continue
            assert N.is_superpermutation(s, 7)
            new = PW.settle(s)
            assert R.string_of(new) == s  # the walk writes the string of a settled route
            assert {k: r[k] for k in COUNTS} == counts(new) and r["cost"] == PW.cost_of(new, head["D"], head["MU"])
            assert r["cost"] <= cost - 1 and r["M"] == 720 - 5 * r["X"], (run, r["step"])
            assert head["cap"] is None or r["Y"] <= head["cap"]
            free = LS.region_of(r["cycle"], head["size"], NB, r["region_seed"])
            for piece in R.pieces(route, free):
                if R.one_cycle(piece[0]) not in free:
                    assert R.string_of(piece) in s, (run, r["step"])  # outside the region, letter for letter
            assert ("name" in r) == ("string" in r) and ("string" in r) != ("as_published" in r)
            if "name" in r:
                assert r["name"] == sha(N.canon(s))
            route, cost = new, r["cost"]


def test_the_summary_counts_the_runs(runs, summary):
    assert set(summary["runs"]) == set(runs)
    for run, rows in runs.items():
        s = summary["runs"][run]
        if s["kind"] == "price walk":
            steps = rows[1:]
            taken = [r for r in steps if r["status"] == "found"]
            assert s["steps"] == len(steps) == [r["step"] for r in steps][-1] and s["taken"] == len(taken)
            assert [r["step"] for r in steps] == list(range(1, len(steps) + 1))
            assert s["status"] == dict(sorted(collections.Counter(r["status"] for r in steps).items()))
            assert s["by"] == dict(sorted(collections.Counter(r["by"] for r in steps).items()))
            assert s["M"] == [r["M"] for r in taken] and s["lengths"] == sorted({r["L"] for r in taken})
            assert s["last_step"] == (taken[-1]["step"] if taken else None)
            assert (s["D"], s["MU"], s["size"], s["seed"], s["card"]) == tuple(rows[0][k] for k in
                                                                               ("D", "MU", "size", "seed", "card"))
            assert s["seconds"] == round(sum(r["seconds"] for r in steps), 1)
        else:
            assert s["regions"] == len(rows) and s["found"] == sum(r["status"] == "found" for r in rows)
            assert s["status"] == dict(sorted(collections.Counter(r["status"] for r in rows).items()))
            assert s["by"] == dict(sorted(collections.Counter(r["by"] for r in rows).items()))


def test_the_walks_from_the_pantone_end_go_into_the_middle(summary):
    """The walks from stored Pantone-type strings (M 715 or 720) and from the strings they reached take only strings
    with M from 615 to 715; the walks from the record's end met only published strings of 5,905."""
    pantone = [s for run, s in summary["runs"].items() if run.startswith("from_")]
    assert all(s["start_counts"]["M"] >= 630 for s in pantone)
    ms = [m for s in pantone for m in s["M"]]
    assert sum(s["taken"] for s in pantone) == len(ms) and [min(ms), max(ms)] == [615, 715]
    record = {run: s for run, s in summary["runs"].items() if run.startswith("record_")}
    assert {x["run"] for x in summary["stored_found"]} <= set(record)
    met = collections.Counter(x["run"] for x in summary["stored_found"])
    for run, s in record.items():
        assert s["MU"] == -1 and s["start_counts"]["M"] <= 415
        assert all(L <= s["start_counts"]["L"] for L in s["lengths"])
        assert s["taken"] == met[run], run  # every step taken there is a published string of 5,905


def test_the_steps_that_met_a_published_string(runs, walks, summary):
    pub = RL.published()
    met = []
    for run, seq in walks.items():
        for r, s in zip(runs[run][1:], seq[1:]):
            if "as_published" in r:
                assert N.canon(s) == pub[r["as_published"]["index"]] and len(s) == 5905
                met.append(dict(run=run, step=r["step"], published=r["as_published"]["index"]))
    assert met == summary["stored_found"]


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


def test_the_new_strings(runs, walks, summary, new, scan):
    pub = set(RL.published())
    found = {N.canon(s) for run, seq in walks.items() for r, s in zip(runs[run][1:], seq[1:])
             if r["status"] == "found"}
    found |= {N.canon(x["string"] if isinstance(x, dict) else x) for rows in runs.values() for r in rows
              if "found" in r and isinstance(r["found"], list) for x in r["found"]}
    assert summary["found_classes"] == len(found)
    assert set(new) == found - pub and len(new) == len(set(new)) and new == sorted(new, key=lambda k: (len(k), sha(k)))
    stored = set().union(*scan.values())
    assert not set(new) & stored and not named_in_data({sha(k) for k in new})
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
    assert summary["new_middle"] == sum(420 <= m <= 705 for _, _, m, *_ in rows)
    assert summary["new_M"] == [min(m for _, _, m, *_ in rows), max(m for _, _, m, *_ in rows)]


def test_no_stored_string_lies_in_the_middle(summary, scan):
    """The census of M over the data files the summary lists (main at ba2c848): exactly, when those files are all here
    unchanged; otherwise over those that are, as bounds."""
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
        route = R.route_of(k, 7)
        by[len(k)].append((720 - 5 * PW.counts(route)["X"], R.string_of(route) == k))
    for L, xs in by.items():
        s = C["by_length"][str(L)]
        ms = [m for m, _ in xs]
        mine = dict(classes=len(xs), tight=sum(t for _, t in xs), M=[min(ms), max(ms)],
                    middle=sum(420 <= m <= 705 for m in ms),
                    below_420_max=max((m for m in ms if m < 420), default=None), from_700=sum(m >= 700 for m in ms))
        assert mine["middle"] == s["middle"] == 0
        if complete:
            assert mine == s, L
        else:
            assert mine["classes"] <= s["classes"] and s["M"][0] <= mine["M"][0] and mine["M"][1] <= s["M"][1]
    if complete:
        assert set(map(str, by)) == set(C["by_length"]) and len(got) == C["classes"]
        assert sum(s["from_700"] for s in C["by_length"].values()) == C["from_700"] == 26


def test_the_search_for_5906_around_the_middle_strings_of_5907(runs, walks, summary):
    s = summary["runs"]["descent_5906"]
    rows = runs["descent_5906"]
    starts = sorted({N.canon(x) for run in s["starts_from"] for r, x in zip(runs[run][1:], walks[run][1:])
                     if r["status"] == "found"}, key=lambda k: hashlib.sha256(k.encode()).hexdigest())
    assert [sha(k) for k in starts] == s["starts"] and all(len(k) == 5907 for k in starts)
    got = [(r["a"], r["cycle"]) for r in rows]
    want = [(a, c) for a in range(len(starts)) for c in CYCLES[::s["every"]]]
    assert len(got) == len(set(got)) and set(got) <= set(want) and s["sweep"] == (set(got) == set(want))
    for r in rows:
        assert r["a_sha"] == sha(starts[r["a"]]) and r["target"] == 5906 and r["size"] == s["size"]
        assert r["status"] in ("none", "time") and r["found"] == [] and r["again"] == 0


def test_the_regions_out_of_time_were_run_again(runs, summary):
    first = {(r["a"], r["cycle"]): r for r in runs["descent_5906"]}
    late = sorted((r for r in first.values() if r["status"] == "time"), key=lambda r: (r["joins"], r["a"], r["cycle"]))
    rows = runs["descent_5906_retry"]
    assert [(r["a"], r["cycle"]) for r in rows] == [(r["a"], r["cycle"]) for r in late]
    for r in rows:
        x = first[(r["a"], r["cycle"])]
        assert (r["first_seconds"], r["first_joins"], r["seconds_limit"]) == (x["seconds"], x["joins"], 600)
        assert all(r[k] == x[k] for k in ("a_sha", "size", "target", "seed", "every", "card", "nodes", "budget"))
        assert r["status"] in ("none", "time") and r["found"] == []
    s = summary["runs"]["descent_5906_retry"]
    assert s["complete"] and s["late"] == len(late) == s["regions"]


def test_regions_settled_by_the_bound_come_out_again(runs, walks):
    """A few regions that the Lagrangian bound alone settled: the same answer from the tools here (the bound does not
    depend on the SAT encoding)."""
    pytest.importorskip("numba")
    done = 0
    for run in ("from_5907_more", "from_5910", "from_5908_b"):
        rows = runs[run]
        head = rows[0]
        seq = walks[run]
        picks = [(r, s) for r, s in zip(rows[1:], seq[:-1]) if r["status"] == "none" and r["by"] == "lagrange"][:2]
        for r, s in picks:
            free = LS.region_of(r["cycle"], head["size"], NB, r["region_seed"])
            status, new, info = PW.resolve(PW.settle(s), free, head["D"], head["MU"], 60)
            assert status == "none" and new is None and info["by"] == "lagrange", (run, r["step"])
            done += 1
    rows = runs["descent_5906"]
    starts = {sha(N.canon(x)): N.canon(x) for run in ("from_5907", "from_5907_more")
              for r, x in zip(runs[run][1:], walks[run][1:]) if r["status"] == "found"}
    for r in [r for r in rows if r["by"] == "lagrange"][:3]:
        route = R.route_of(starts[r["a_sha"]], 7)
        got = LS.one(route, LS.region_of(r["cycle"], r["size"], NB, r["seed"]), r["target"], 60)
        assert got["status"] == "none" and got["by"] == "lagrange", r["cycle"]
        done += 1
    assert done == 9


def test_the_first_steps_of_the_first_walk_come_out_again(runs, walks, tmp_path):
    """The walk from the stored 5,907 used the default encoding, so the tools here take its first two steps again,
    string for string (the third ran out of time)."""
    pytest.importorskip("numba")
    rows = runs["from_5907"]
    head = rows[0]
    assert head["card"] == "mtotalizer" and [r["status"] for r in rows[1:4]] == ["found", "none", "time"]
    start = tmp_path / "start.txt"
    start.write_text(walks["from_5907"][0] + "\n")
    out = tmp_path / "walk.jsonl"
    kw = {"card": "mtotalizer"} if "card" in inspect.signature(PW.walk).parameters else {}
    PW.walk(f"{start}:0", head["D"], head["MU"], head["size"], 600, 2, head["seed"], str(out), head["cap"], **kw)
    got = [json.loads(x) for x in open(out)]
    assert {k: got[0][k] for k in COUNTS} == {k: head[k] for k in COUNTS}
    for g, r in zip(got[1:], rows[1:3]):
        assert {k: v for k, v in g.items() if k != "seconds"} == {k: v for k, v in r.items()
                                                                  if k not in ("run", "seconds", "M", "name")}
