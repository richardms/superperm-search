"""The data of issue 233 (data/forced_hop/, docs/forced_hop.md): region re-solves around the published strings of
5,905 in which the symbol that never hops must hop."""
from __future__ import annotations

import collections
import gzip
import hashlib
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")
pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))

import forced_hop as F  # noqa: E402
import hops as H  # noqa: E402

R, LS, RL, N = F.R, F.LS, F.RL, F.N
D = ROOT / "data" / "forced_hop"


@pytest.fixture(scope="module")
def data():
    runs = collections.defaultdict(list)
    for x in gzip.open(D / "forced_hop_runs.jsonl.gz", "rt"):
        r = json.loads(x)
        runs[r.pop("run")].append(r)
    summary = json.loads((D / "forced_hop_summary.json").read_text())
    return dict(runs), summary, RL.published()


def test_every_region_once(data):
    runs, summary, pub = data
    cycles = sorted(R.neighbours(7))
    assert set(runs) == {k for k, v in summary.items() if isinstance(v, dict) and ("sweep" in v or "of" in v)}
    for run, rows in runs.items():
        s = summary[run]
        if run.startswith("retry"):
            continue
        want = {(a, c) for a in range(s["classes"]) for c in cycles[::s["every"]]}
        got = [(r["a"], r["cycle"]) for r in rows]
        assert len(got) == len(set(got)) == s["regions"] and set(got) == want and s["sweep"]
        for r in rows:
            assert (r["size"], r["target"], r["seed"], r["every"], r["card"]) == (
                s["size"], s["target"], 1, s["every"], s["card"])
            assert r["a_sha"] == RL.sha(pub[r["a"]]) and r["z"] == F.symbol_of(pub[r["a"]], 7)


def test_the_summary_counts(data):
    runs, summary, _ = data
    for run, rows in runs.items():
        s = summary[run]
        assert s["status"] == dict(sorted(collections.Counter(r["status"] for r in rows).items()))
        assert s["by"] == dict(sorted(collections.Counter(r["by"] for r in rows).items()))
        assert s["found"] == sum(r["status"] == "found" for r in rows)
        assert s["seconds"] == round(sum(r["seconds"] for r in rows), 1)
        assert [(t["a"], t["cycle"]) for t in s["time_rows"]] == [(r["a"], r["cycle"]) for r in rows
                                                                   if r["status"] == "time"]
        assert [(t["a"], t["cycle"]) for t in s["found_rows"]] == [(r["a"], r["cycle"]) for r in rows
                                                                    if r["status"] == "found"]
        for r in rows:
            if r["status"] == "none" and r["by"] == "sat":
                assert r["hop_kept"] >= 1 and r["joins"] >= r["hop_kept"]
            assert r["bound"] is None or r["bound"] <= r["budget"] or r["by"] in ("assignment", "lagrange")


def test_found_strings(data):
    """Each string found: every permutation, at most the target, the symbol hops, the hop counts and never-hopping
    symbols as stored, and every kept piece of the start still there letter for letter.  The new ones are listed."""
    runs, summary, pub = data
    nb = R.neighbours(7)
    new = (D / "new_strings.txt").read_text().split()
    listed = set()
    for run, rows in runs.items():
        for r, fr in zip([r for r in rows if r["status"] == "found"], summary[run]["found_rows"]):
            s = r["found"]
            assert len(s) <= r["target"]
            assert len({s[i:i + 7] for i in range(len(s) - 6) if len(set(s[i:i + 7])) == 7}) == 5040
            assert r["hops"] == H.hop_counts(s, 7) and r["hops"][H.SYMBOLS.index(r["z"])] > 0
            assert r["never"] == H.never_hopping(s, 7) == fr["never"]
            assert fr["sha"] == hashlib.sha256(s.encode()).hexdigest()[:16] and fr["length"] == len(s)
            assert fr["canonical"] == hashlib.sha256(N.canon(s).encode()).hexdigest()[:16]
            free = LS.region_of(r["cycle"], r["size"], nb, 1)
            for piece in R.pieces(R.route_of(pub[r["a"]], 7), free):
                if R.one_cycle(piece[0]) not in free:
                    assert R.string_of(piece) in s
            if fr["new"]:
                listed.add(N.canon(s))
    # the string of the first probe (the same model in scratch code), found again by its sha among the new ones
    by_sha = {hashlib.sha256(s.encode()).hexdigest()[:16]: s for s in new}
    for pr in summary["probe_strings"]:
        s = by_sha[pr["sha"]] if pr["new"] else None
        assert s is not None and len(s) == pr["length"] <= pr["target"]
        assert pr["canonical"] == hashlib.sha256(N.canon(s).encode()).hexdigest()[:16]
        assert len({s[i:i + 7] for i in range(len(s) - 6) if len(set(s[i:i + 7])) == 7}) == 5040
        assert pr["hops"] == H.hop_counts(s, 7) and pr["hops"][H.SYMBOLS.index(pr["z"])] > 0
        assert pr["never"] == H.never_hopping(s, 7) and pr["z"] == F.symbol_of(pub[pr["a"]], 7)
        free = LS.region_of(pr["cycle"], pr["size"], nb, 1)
        for piece in R.pieces(R.route_of(pub[pr["a"]], 7), free):
            if R.one_cycle(piece[0]) not in free:
                assert R.string_of(piece) in s
        listed.add(N.canon(s))
    assert {N.canon(s) for s in new} == listed and len(new) == len(listed) == summary["new_strings"]
    # every class found, new or stored, and those in which every symbol hops
    found = {N.canon(r["found"]): r["found"] for rows in runs.values() for r in rows if r["status"] == "found"}
    for s in new:
        found.setdefault(N.canon(s), s)
    assert len(found) == summary["found_classes"]
    assert sum(1 for s in found.values() if not H.never_hopping(s, 7)) == summary["found_classes_every_symbol_hops"]


def test_some_regions_decided_again(data):
    """The quickest region of each run that SAT answered "none" in, decided again where it took at most 30 seconds in
    the run (on a loaded machine): the same model and answer.  Up to 300 seconds each."""
    runs, _, pub = data
    nb = R.neighbours(7)
    for run, rows in runs.items():
        if run.startswith("retry"):
            continue
        quick = sorted((r for r in rows if r["status"] == "none" and r["by"] == "sat"), key=lambda r: r["seconds"])[:1]
        quick = [r for r in quick if r["seconds"] <= 30]
        for r in quick:
            again = F.one(R.route_of(pub[r["a"]], 7), LS.region_of(r["cycle"], r["size"], nb, 1), r["z"], r["target"],
                          300, r["card"])
            for k in ("nodes", "budget", "own", "hop_joins", "bound", "joins", "hop_kept", "by", "status"):
                assert again[k] == r[k], (run, r["a"], r["cycle"], k)


def test_the_regions_out_of_time_tried_again(data):
    """Each retry takes the regions of its run that ran out of time, fewest joins first, each once, with the same
    region and model and more seconds."""
    runs, summary, _ = data
    for run, rows in runs.items():
        if not run.startswith("retry"):
            continue
        s = summary[run]
        first = {(r["a"], r["cycle"]): r for r in runs[s["of"]]}
        late = sorted((r for r in first.values() if r["status"] == "time"),
                      key=lambda r: (r["joins"], r["a"], r["cycle"]))
        assert [(r["a"], r["cycle"]) for r in rows] == [(r["a"], r["cycle"]) for r in late] and s["complete"]
        for r in rows:
            x = first[(r["a"], r["cycle"])]
            assert r["seconds_limit"] == s["seconds_limit"] and r["first_seconds"] == x["seconds"]
            for k in ("a_sha", "z", "size", "target", "seed", "every", "card", "nodes", "budget", "own", "hop_joins"):
                assert r[k] == x[k]
