"""Data of issue 257 (docs/band.md): walks into the band of M 420 to 600, where no stored string of 5,905 to 5,912
letters lay, from the record's side and from the Pantone side.

The rows are in `data/band/band_runs.jsonl.gz` (one line a region, with fields `run` and `kind`: "walk" for
`price_walk.py`, "sweep" and "shed" for `loop_wall.py`), the counts in `band_summary.json`.  Starts are references
(`published`, a `data` file and `line`, or a `run` here and the index of the string it `taken`).  A string found that
another data file holds already is given by `stored_in`, a `key` (the first 16 hex digits of the sha256 of its
canonical form + "|257"), `relabel` and `reversed`, which turn the canonical form into the string.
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
from pathlib import Path

import pytest

pytest.importorskip("pysat")
pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parent.parent
for sub in ("price_walk", "region_walk", "region_control", "never_hop"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import hops as H  # noqa: E402
import lagrange_sweep as LS  # noqa: E402
import loop_wall as LW  # noqa: E402
import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import region_relink as RL  # noqa: E402
import stored_strings as SS  # noqa: E402

DATA = ROOT / "data" / "band"
NB = R.neighbours(7)
CYCLES = sorted(NB)
COUNTS = ("L", "X", "Y", "w3", "w4", "more")
PAT = re.compile(r"(?<![0-9])[1-7]{5905,5999}(?![0-9])")


def sha(k):
    return hashlib.sha256(k.encode()).hexdigest()[:16]


def m_of(k):
    """M as the string reads (first occurrences; a string that holds a permutation twice can read otherwise
    backwards)."""
    return 720 - 5 * PW.counts(R.route_of(k, 7))["X"]


@pytest.fixture(scope="module")
def data():
    rows = collections.defaultdict(list)
    for line in gzip.open(DATA / "band_runs.jsonl.gz", "rt"):
        r = json.loads(line)
        rows[r["run"]].append(r)
    summary = json.loads((DATA / "band_summary.json").read_text())
    new = [x for x in lzma.open(DATA / "new_strings.txt.xz", "rt").read().split("\n") if x]
    return dict(rows), summary, new


_stored = {}


def string_of(r):
    """The string a row found, written out or by reference to the file that holds it."""
    if "string" in r:
        return r["string"]
    path = ROOT / r["stored_in"]
    if path not in _stored:
        _stored[path] = {hashlib.sha256((N.canon(w) + "|257").encode()).hexdigest()[:16]: N.canon(w)
                         for t in SS.texts(path, DATA) for w in PAT.findall(t)}
    k = _stored[path][r["key"]]
    u = "".join(r["relabel"][int(d) - 1] for d in k)
    return u[::-1] if r["reversed"] else u


@pytest.fixture(scope="module")
def replay(data):
    """Every run replayed in order: for each row found, (run, row, the route before it, its region, its string);
    and the strings each run took."""
    rows, summary, _ = data
    taken, out = {}, []

    def start(ref):
        if "published" in ref:
            return RL.published()[ref["published"]]
        if "data" in ref:
            return [x for x in lzma.open(ROOT / ref["data"], "rt").read().split("\n") if x][ref["line"]]
        return taken[ref["run"]][ref["taken"]]

    starts = {}
    for run, s in summary["runs"].items():
        rr = rows[run]
        route = PW.settle(start(s["start"]))
        starts[run] = route
        mine = []
        if s["kind"] == "sweep":
            for r in rr:
                if r["status"] == "found":
                    out.append((run, r, route, LS.region_of(r["cycle"], s["size"], NB, s["seed"]), string_of(r)))
        elif s["kind"] == "walk":
            for r in rr[1:]:
                if r["status"] == "found":
                    t = string_of(r)
                    out.append((run, r, route, LS.region_of(r["cycle"], s["size"], NB, r["region_seed"]), t))
                    route = PW.settle(t)
                    mine.append(t)
        else:
            for r in rr[1:]:
                if r["status"] == "found":
                    t = string_of(r)
                    out.append((run, r, route, LS.region_of(r["cycle"], s["size"], NB, s["seed"]), t))
                    route = PW.settle(t)
                    mine.append(t)
        taken[run] = mine
    return out, taken, starts


def test_the_starts_and_their_counts(data, replay):
    rows, summary, _ = data
    _, _, starts = replay
    for run, s in summary["runs"].items():
        c = PW.counts(starts[run])
        assert (s["start_L"], s["start_M"]) == (c["L"], 720 - 5 * c["X"]), run
        if s["kind"] != "sweep":
            head = rows[run][0]
            assert head["step"] == 0 and head["start"] == s["start"]
            assert {k: head[k] for k in COUNTS} == {k: c[k] for k in COUNTS}, run
        else:
            assert all((r["L"], r["X"]) == (c["L"], c["X"]) for r in rows[run]), run
    assert summary["runs"]["record_d3"]["start"] == {"published": 0}


def test_walks_draw_their_regions_from_their_seed(data):
    rows, summary, _ = data
    for run, s in summary["runs"].items():
        if s["kind"] == "walk":
            rng = random.Random(s["seed"])
            for r in rows[run][1:]:
                assert (r["cycle"], r["region_seed"]) == (rng.choice(CYCLES), rng.randrange(10 ** 9)), run


def test_sweeps_take_their_regions_once(data):
    rows, summary, _ = data
    for run, s in summary["runs"].items():
        if s["kind"] == "sweep":
            chosen = CYCLES[::s["every"]]
            got = [r["cycle"] for r in rows[run]]
            assert len(set(got)) == len(got) and set(got) <= set(chosen), run
            if not s["ended"]:
                assert set(got) == set(chosen), run


def test_shedding_walks_ask_the_regions_in_order(data, replay):
    """Each step asks the regions in the order drawn for it, at slack 0, 1, ... until one gives a string; then the
    pass at the true length asks every region once."""
    rows, summary, _ = data
    for run, s in summary["runs"].items():
        if s["kind"] != "shed":
            continue
        rng = random.Random(s["seed"])
        chosen = CYCLES[::s["every"]]
        rr, i, step = rows[run][1:], 0, 0
        while i < len(rr):
            step += 1
            order = list(chosen)
            rng.shuffle(order)
            took = False
            for sl, cyc in [(a, c) for a in range(s["slack"] + 1) for c in order]:
                if i == len(rr):
                    break
                assert (rr[i]["step"], rr[i]["phase"], rr[i]["slack"], rr[i]["cycle"]) == (step, "shed", sl, cyc)
                took = rr[i]["status"] == "found"
                i += 1
                if took:
                    break
            if not took:
                break
            if s["down"]:
                for cyc in order:
                    if i == len(rr):
                        break
                    assert (rr[i]["step"], rr[i]["phase"], rr[i]["cycle"]) == (step, "down", cyc)
                    i += 1
        assert i == len(rr), run
        assert s["steps_taken"] == sum(1 for r in rr if r["phase"] == "shed" and r["status"] == "found")


def test_every_string_found(data, replay):
    """Every string found is a superpermutation, settled, with the counts its row gives, keeps the pieces outside its
    region, and keeps what its run asked: a lower changed cost and the window of loops (walks), at most the target
    and the window (sweeps), a loop fewer or more at most the slack in letters more (shedding steps), shorter with the
    loops kept (the passes after them)."""
    _, summary, _ = data
    out, _, _ = replay
    seen = collections.Counter()
    for run, r, route, free, t in out:
        s = summary["runs"][run]
        new = PW.settle(t)
        c, c0 = PW.counts(new), PW.counts(route)
        assert N.is_superpermutation(t, 7) and R.string_of(new) == t, (run, r.get("step"))
        assert all(R.string_of(p) in t for p in R.pieces(route, free) if R.one_cycle(p[0]) not in free)
        if s["kind"] == "walk":
            assert {k: r[k] for k in COUNTS} == {k: c[k] for k in COUNTS}
            assert r["cost"] == PW.cost_of(new, s["D"], s["MU"]) < PW.cost_of(route, s["D"], s["MU"])
            assert (s["loops"] is None or c["X"] <= s["loops"]) and (s["fewest_loops"] is None or
                                                                     c["X"] >= s["fewest_loops"])
        elif s["kind"] == "sweep":
            assert r["found"] == c and c["L"] <= s["target"]
            assert (s["loops"] is None or c["X"] <= s["loops"]) and (s["fewest_loops"] is None or
                                                                     c["X"] >= s["fewest_loops"])
        elif r["phase"] == "shed":
            assert (c["X"] > c0["X"] if s["gain"] else c["X"] < c0["X"]) and c["L"] <= c0["L"] + r["slack"]
        else:
            assert c["L"] < c0["L"] and (c["X"] >= c0["X"] if s["gain"] else c["X"] <= c0["X"])
        seen[s["kind"]] += 1
    assert seen["walk"] and seen["sweep"] and seen["shed"], seen


def test_the_summary_counts(data):
    rows, summary, new = data
    for run, s in summary["runs"].items():
        rr = rows[run] if s["kind"] == "sweep" else rows[run][1:]
        assert s["regions"] == len(rr), run
        if s["kind"] == "shed":
            assert s["status"] == dict(collections.Counter(f'{r["phase"]} {r["status"]}' for r in rr)), run
        else:
            assert s["status"] == dict(collections.Counter(r["status"] for r in rr)), run
    assert summary["found"] == sum(1 for rr in rows.values() for r in rr if r.get("status") == "found")
    assert len(new) == len(summary["new"]) == sum(summary["new_by_length"].values())


def side_of(summary, ref):
    """The side of a start: the record's for a published string, Pantone's for a stored string of that kind, else that
    of the run whose string it is."""
    if "published" in ref:
        return "record"
    if "data" in ref:
        return "pantone"
    return side_of(summary, summary["runs"][ref["run"]]["start"])


def test_the_sides_and_their_hops(data, replay):
    """Each run's side follows from its start; the hop counts of the classes each side found are as the summary says,
    and a class found from both sides is named."""
    _, summary, _ = data
    out, _, _ = replay
    for run, s in summary["runs"].items():
        assert s["side"] == side_of(summary, s["start"]), run
    assert {s["start"]["data"] for s in summary["runs"].values() if "data" in s["start"]} == {
        "data/oscillation/new_strings.txt.xz", "data/sideways/new_strings.txt.xz"}
    sides = collections.defaultdict(set)
    for run, _, _, _, t in out:
        sides[N.canon(t)].add(summary["runs"][run]["side"])
    assert summary["both_sides"] == sorted(sha(k) for k, v in sides.items() if len(v) > 1)
    for side, v in summary["hops_by_side"].items():
        hc = [sorted(H.hop_counts(k, 7)) for k, s in sides.items() if side in s]
        assert v == dict(classes=len(hc), largest=[min(h[-1] for h in hc), max(h[-1] for h in hc)],
                         never=sorted({sum(1 for x in h if x == 0) for h in hc})), side


def test_the_shortest_string_found_at_each_M_of_the_band(data, replay):
    """By side; a class stands at the M of each of its two readings, and its cell gives the M of the other."""
    _, summary, _ = data
    out, _, _ = replay
    best, other = {}, {}
    for run, r, _, _, t in out:
        k = N.canon(t)
        readings = (m_of(k), m_of(k[::-1]))
        for m in set(readings):
            b = (m, summary["runs"][run]["side"])
            if 420 <= m <= 600 and (b not in best or len(k) < best[b]):
                best[b] = len(k)
            other.setdefault((len(k), b), set()).add(readings[1] if m == readings[0] else readings[0])
    got = {(int(m), b): x["L"] for m, v in summary["shortest_in_band"].items() for b, x in v.items()}
    assert got == best
    for m, v in summary["shortest_in_band"].items():
        for b, x in v.items():
            assert x["M_other"] in other[(x["L"], (int(m), b))]
            assert x["never"] == sum(1 for h in x["hops"] if h == 0)


def test_the_band_was_empty_before(data):
    """Over the data files the summary lists, when they are all here unchanged: no stored class of 5,905 to 5,912
    letters had M between 420 and 600, read either way, and the highest below and lowest above (canonical reading)
    are as the summary says."""
    _, summary, _ = data
    for s in summary["sources"]:
        p = ROOT / s["path"]
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != s["sha256"]:
            pytest.skip(f"{s['path']} changed since the summary was written")
    ms = collections.defaultdict(dict)
    for s in summary["sources"]:
        for t in SS.texts(ROOT / s["path"], DATA):
            for w in re.findall(r"(?<![0-9])[1-7]{5905,5912}(?![0-9])", t):
                k = N.canon(w)
                if N.is_superpermutation(k, 7) and k not in ms[len(k)]:
                    ms[len(k)][k] = (m_of(k), m_of(k[::-1]))
    for L, v in summary["band_before"].items():
        m = [x for x, _ in ms[int(L)].values()]
        b = [y for _, y in ms[int(L)].values()]
        assert v["classes"] == len(m) and v["in_band"] == sum(1 for x in m if 420 <= x <= 600) == 0, L
        assert v["in_band_backwards"] == sum(1 for y in b if 420 <= y <= 600) == 0, L
        assert v["read_differently"] == sum(1 for x, y in zip(m, b) if x != y), L
        assert v["highest_below"] == max((x for x in m if x < 420), default=None), L
        assert v["lowest_above"] == min((x for x in m if x > 600), default=None), L


def test_six_symbols(data):
    """The shortest strings of six symbols (all 872-letter strings, `data/known/`) on the scale M6 = 120 - 4 X, by
    class, and how many read with another M6 backwards."""
    _, summary, _ = data
    seen = {}
    for w in lzma.open(ROOT / "data" / "known" / "n6_minimal_872_all45116.txt.xz", "rt").read().split():
        k = N.canon(w)
        if k not in seen:
            seen[k] = (120 - 4 * PW.counts(R.route_of(k, 6))["X"], 120 - 4 * PW.counts(R.route_of(k[::-1], 6))["X"])
    six = summary["six"]
    assert six["classes"] == len(seen) == 22560
    assert six["by_M"] == [list(x) for x in sorted(collections.Counter(m for m, _ in seen.values()).items())]
    assert six["read_differently"] == sum(1 for m, b in seen.values() if m != b)


def test_the_new_strings(data, replay):
    """The new strings are the classes found that no other data file holds, written out or by name; each is in its
    row; the strings given by reference are where their rows say."""
    rows, summary, new = data
    out, _, _ = replay
    classes = {N.canon(t) for _, _, _, _, t in out}
    refd = {N.canon(t) for _, r, _, _, t in out if "stored_in" in r}
    assert set(new) == classes - refd and new == sorted(new, key=lambda k: (len(k), sha(k)))
    names = {sha(k) for k in new}
    for x, k in zip(summary["new"], new):
        c = PW.counts(R.route_of(k, 7))
        assert (x["name"], x["length"], x["M"], x["X"], x["Y"]) == (sha(k), len(k), 720 - 5 * c["X"], c["X"], c["Y"])
        assert x["never"] == H.never_hopping(k, 7) and x["hops"] == H.hop_counts(k, 7)
        assert x["M_backwards"] == m_of(k[::-1]) and x["tight"] == (R.string_of(R.route_of(k, 7)) == k)
        assert x["side"] == summary["runs"][x["run"]]["side"]
    for p in sorted((ROOT / "data").rglob("*")):
        if not p.is_file() or p.is_relative_to(DATA):
            continue
        raw = SS.contents(p, DATA)
        raw = gzip.decompress(raw) if p.suffix == ".gz" else lzma.decompress(raw) if p.suffix == ".xz" else raw
        assert not any(n.encode() in raw for n in names), p
        for t in SS.texts(p, DATA):
            for w in PAT.findall(t):
                assert N.canon(w) not in set(new), p


def test_some_regions_decided_again(data, replay):
    """The quickest "none" of each kind of run, solved again: still "none"."""
    rows, summary, _ = data
    _, taken, starts = replay
    picked = {}
    for run, s in summary["runs"].items():
        if s["kind"] == "walk" and s["D"] == 1 and s["MU"] == 0:
            before = []
            for r in rows[run][1:]:
                if r["status"] == "found":
                    break
                if r["status"] == "none" and r.get("by") == "sat":
                    before.append(r)
            if before:
                picked[("walk", run)] = (min(before, key=lambda r: r["seconds"]), starts[run])
        if s["kind"] == "sweep":
            nones = [r for r in rows[run] if r["status"] == "none"]
            if nones:
                picked[("sweep", run)] = (min(nones, key=lambda r: r["seconds_used"]), starts[run])
    assert picked
    for (kind, run), (r, route) in list(picked.items())[:4]:
        s = summary["runs"][run]
        if kind == "walk":
            free = LS.region_of(r["cycle"], s["size"], NB, r["region_seed"])
            status, _, info = PW.resolve(route, free, 1, 0, 300, card=s["card"], loops=s["loops"],
                                         fewest=s["fewest_loops"])
        else:
            free = LS.region_of(r["cycle"], s["size"], NB, s["seed"])
            status, _, info = LW.one(route, free, s["target"], 300, s["fewest_loops"], s["loops"], s["card"])
        assert status == "none", (run, r["cycle"], info)
