"""Tests of the data of issue 238 (data/every_hop/): the classes of 5,908 in which every symbol hops that the descent
starts from, the stored classes the runs block (by fingerprint, and from their source files where these are here),
every region once, the summary's counts, the new strings found, and a few regions decided again with
experiments/region_walk/lagrange_sweep.py."""
from __future__ import annotations

import collections
import gzip
import hashlib
import inspect
import json
import lzma
import re
import statistics
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
for sub in ("region_walk", "price_walk", "never_hop", "structure_census"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import family_relink as FR  # noqa: E402
import hops as H  # noqa: E402
import lagrange_sweep as sweep  # noqa: E402
import price_walk as PW  # noqa: E402
import region_novel as N  # noqa: E402
import region_relink as RL  # noqa: E402
import stored_strings as SS  # noqa: E402
import structure  # noqa: E402

R = N.R
DATA = ROOT / "data" / "every_hop"
KNOWN = "9aaf9d1f7dd3b68e"
SALT = "every_hop known "  # fingerprints of the blocked classes: not their names, which other files keep to one home
BOUND_ALONE = ("joins", "assignment", "lagrange")
RECORD_SIDE = ["155364614d16f321", "77e55627412bffa8", "b51d01faa0c68c23"]  # issue 233's strings of 5,908
SETTINGS = ("size", "target", "every", "known", "card")


def fp(k: str) -> str:
    """The fingerprint of a class in `known_5905_5907_fingerprints.txt.xz`."""
    return hashlib.sha256((SALT + k).encode()).hexdigest()[:16]


def numbered(words) -> list:
    """Classes in the order family_relink.family numbers the strings of a file."""
    return sorted({N.canon(w) for w in words}, key=lambda k: hashlib.sha256(k.encode()).hexdigest())


def xz_lines(path: Path) -> list:
    return lzma.decompress(path.read_bytes()).decode().split()


def m_count(k: str) -> int:
    """Issue 50's M = 720 - 5 X: below 250 on Egan's side, 300 and more on the record's."""
    return 720 - 5 * PW.counts(R.route_of(k, 7))["X"]


def tight(k: str) -> bool:
    return R.string_of(R.route_of(k, 7)) == k


@pytest.fixture(scope="module")
def summary():
    return json.loads((DATA / "every_hop_summary.json").read_text())


@pytest.fixture(scope="module")
def runs():
    rows = collections.defaultdict(list)
    for x in gzip.open(DATA / "every_hop_runs.jsonl.gz", "rt"):
        r = json.loads(x)
        rows[r["run"]].append(r)
    return dict(rows)


@pytest.fixture(scope="module")
def starts():
    return xz_lines(DATA / "starts_5908.txt.xz")


@pytest.fixture(scope="module")
def fingerprints():
    """Fingerprint: length, for each blocked class."""
    words = xz_lines(DATA / "known_5905_5907_fingerprints.txt.xz")
    return {f: int(L) for L, f in zip(words[::2], words[1::2])}


@pytest.fixture(scope="module")
def scan():
    """The strings of 5,905 to 5,908 letters in each of the repository's other data files (as `stored_strings`
    reads them), but for the corpus's copies of this folder's strings."""
    pat = re.compile("(?<![0-9])[1-7]{5905,5908}(?![0-9])")
    return {p: {w for t in SS.texts(p, DATA) for w in pat.findall(t)}
            for p in sorted((ROOT / "data").rglob("*")) if p.is_file() and not p.is_relative_to(DATA)}


def _classes(words) -> set:
    return {N.canon(w) for w in words if len(set(w)) == 7 and N.is_superpermutation(w, 7)}


@pytest.fixture(scope="module")
def known(summary, scan):
    """The blocked classes that their source files give, where those files are here as the runs read them, and whether
    that is all of them (only once pull request 229's data is in)."""
    got, complete = set(), True
    for s in summary["known"]["sources"]:
        p = ROOT / s["path"]
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != s["sha256"]:
            complete = False
            continue
        c = _classes(w for w in scan[p] if len(w) <= 5907)
        assert len(c) == s["classes"], s["path"]
        got |= c
    return got, complete


@pytest.fixture(scope="module")
def new():
    return xz_lines(DATA / "new_strings.txt.xz")


@pytest.fixture(scope="module")
def lists(summary, starts, new):
    """Each list of start strings, in the order the runs number them."""
    by = {RL.sha(k): k for k in starts + new}
    out = {name: [by[s] for s in names] for name, names in summary["lists"].items()}
    out["all"] = starts
    return out


@pytest.fixture(scope="module")
def elsewhere(scan):
    """The classes of 5,906 to 5,908 that the repository's other data files hold (`stored_strings`' reading), and
    for those of 5,908 the folders of the files that hold them."""
    in_file = {p: {w for w in ws if len(w) >= 5906} for p, ws in scan.items()}
    good = {w: N.canon(w) for w in set().union(*in_file.values()) if len(set(w)) == 7 and N.is_superpermutation(w, 7)}
    out, folders = collections.defaultdict(set), collections.defaultdict(set)
    for p, ws in in_file.items():
        for w in ws & good.keys():
            out[len(w)].add(good[w])
            if len(w) == 5908:
                folders[good[w]].add(p.parent.relative_to(ROOT).as_posix())
    return out, folders


def test_the_start_strings(starts, lists, summary, fingerprints):
    assert len(starts) == summary["starts"]["classes"] == 118 and starts == numbered(starts)
    for k in starts:
        assert len(k) == 5908 and N.is_superpermutation(k, 7) and H.never_hopping(k, 7) == []
    loose = [k for k in starts if not tight(k)]
    assert lists["tight"] == [k for k in starts if tight(k)] and len(lists["tight"]) == 100
    assert [e["name"] for e in summary["starts"]["loose"]] == [RL.sha(k) for k in loose] and len(loose) == 18
    for e, k in zip(summary["starts"]["loose"], loose):
        s = R.string_of(R.route_of(k, 7))  # spelled tightly, each is a stored string of 5,906 or 5,907
        assert len(s) == e["spelled"] in (5906, 5907) and RL.sha(N.canon(s)) == e["spelled_name"]
        assert fp(N.canon(s)) in fingerprints and e["spelled_known"]
    m = {k: m_count(k) for k in lists["tight"]}
    assert lists["record_side"] == [k for k in lists["tight"] if m[k] >= 250]
    assert sorted(RL.sha(k) for k in lists["record_side"]) == RECORD_SIDE
    assert sorted(m[k] for k in lists["record_side"]) == [395, 400, 400]
    assert max(v for k, v in m.items() if v < 250) <= 180 and summary["starts"]["egan_side"] == 97
    # the symbol that never hops in the published strings hops once in each record-side start
    assert all(sorted(H.hop_counts(k, 7))[0] == 1 for k in lists["record_side"])
    assert lists["probe"] == [k for k in starts if RL.sha(k) == "66cdfa1dd06d8d71"]


def test_the_starts_other_than_issue_233s_are_stored_here(starts, lists, summary, elsewhere):
    stored, folders = elsewhere
    assert set(starts) - set(lists["record_side"]) <= stored[5908]
    # 63 with the annealer's harvest, 24 with the chains of issue 48, 28 only in the gathered corpus
    groups = summary["starts"]["stored_in"]
    assert sum(n for _, n in groups) == summary["starts"]["stored"] == 115
    for where, n in groups:
        assert sum(set(where) <= folders.get(k, set()) for k in starts) >= n, where


def test_the_blocked_classes(fingerprints, known, runs, summary):
    """The classes of 5,905 to 5,907 stored on main (ba2c848) and in pull request 229's data: by fingerprint here
    (`--known` read them as strings), and as strings from their source files where those files are here unchanged."""
    K = summary["known"]
    assert len(fingerprints) == K["classes"] == 4475 and K["fingerprints"]["salt"] == SALT
    assert K["by_length"] == {str(L): sum(v == L for v in fingerprints.values()) for L in (5905, 5906, 5907)}
    assert K["by_length"] == {"5905": 98, "5906": 902, "5907": 3475}
    assert {fp(k): 5905 for k in RL.published()}.items() <= fingerprints.items()  # so all of 5,905 are published
    assert {fp(k) for k in FR.family(ROOT / "data" / "known" / "egan_7_5906_all83.txt")} <= fingerprints.keys()
    assert sum(s["classes"] for s in K["sources"]) >= K["classes"]
    got, complete = known
    assert {fp(k): len(k) for k in got}.items() <= fingerprints.items()
    if complete:
        assert len(got) == 4475 and RL.sha("\n".join(sorted(got))) == KNOWN == K["name"]  # the name `--known` gives
    assert all(r["known"] == KNOWN for rows in runs.values() for r in rows)


def test_every_stored_string_in_which_every_symbol_hops_is_on_egans_side(known, summary):
    """Among the blocked classes, those spelled by their own route: M below 250 (Egan's side) or 300 and more (the
    record's), and every one in which every symbol hops on Egan's side.  The counts are checked exactly once all the
    source files are here, and as bounds before."""
    got, complete = known
    for L in (5905, 5906, 5907):
        info = []
        for k in got:
            if len(k) == L:
                info.append((tight(k), m_count(k) if tight(k) else None, not H.never_hopping(k, 7)))
        eg = [m for t, m, _ in info if t and m < 250]
        rc = [m for t, m, _ in info if t and m >= 250]
        s = summary["known"]["sides"][str(L)]
        mine = dict(classes=len(info), every_hop=sum(e for _, _, e in info), tight=sum(t for t, _, _ in info),
                    egan=len(eg), record=len(rc), every_hop_egan=sum(1 for t, m, e in info if e and t and m < 250),
                    every_hop_record=sum(1 for t, m, e in info if e and t and m >= 250),
                    every_hop_loose=sum(1 for t, _, e in info if e and not t))
        assert mine["every_hop_record"] == s["every_hop_record"] == 0
        assert (not eg or max(eg) <= 180) and (not rc or min(rc) >= 300)
        if complete:
            assert mine == {k: s[k] for k in mine}
            assert s["M_egan"] == ([min(eg), max(eg)] if eg else None) and s["M_record"] == [min(rc), max(rc)]
        else:
            assert all(mine[k] <= s[k] for k in mine)
            assert all(s["M_egan"][0] <= m <= s["M_egan"][1] for m in eg)
            assert all(s["M_record"][0] <= m <= s["M_record"][1] for m in rc)


def test_every_region_once(runs, summary, lists):
    cycles = sorted(R.neighbours(7))
    assert set(runs) == set(summary["runs"])
    for run, rows in runs.items():
        s = summary["runs"][run]
        fam = lists[s["starts"]]
        assert s["strings"] == len(fam) and s["seeds"] == len(cycles[::s["every"]])
        assert {tuple(r[k] for k in SETTINGS) + (r["seed"], r["novel"]) for r in rows} == {
            tuple(s[k] for k in SETTINGS) + (1, 3)}
        assert all(r["a_sha"] == RL.sha(fam[r["a"]]) for r in rows)
        grid = [(a, c) for a in range(len(fam)) for c in cycles[::s["every"]]]
        got = [(r["a"], r["cycle"]) for r in rows]
        assert got == grid[:len(got)]  # one process, in order
        assert s["sweep"] == (got == grid)
        if run == "first_try_k60_e90":
            # it stopped at the first start that its own route does not spell
            last = got[-1][0]
            assert not tight(fam[last + 1]) and all(tight(fam[a]) for a in range(last + 1))
            assert got == grid[:8 * (last + 1)]
        else:
            assert s["sweep"], run


def test_the_summary_counts_the_rows(runs, summary):
    for run, rows in runs.items():
        s = summary["runs"][run]
        assert s["regions"] == len(rows)
        assert s["by"] == dict(sorted(collections.Counter(r["by"] for r in rows).items()))
        assert s["status"] == dict(sorted(collections.Counter(r["status"] for r in rows).items()))
        assert s["again"] == sum(r["again"] for r in rows) and s["regions_again"] == sum(r["again"] > 0 for r in rows)
        assert s["found"] == sum(len(r["found"] or []) for r in rows)
        assert s["found_classes"] == len({N.canon(w) for r in rows for w in r["found"] or []})
        assert s["seconds"] == pytest.approx(sum(r["seconds"] for r in rows), abs=0.1)
        assert s["median_seconds"] == pytest.approx(statistics.median(r["seconds"] for r in rows), abs=0.01)
        assert s["max_seconds"] == max(r["seconds"] for r in rows)
        sat = [r for r in rows if r["by"] == "sat"]
        assert s["sat_joins"] == ([min(r["joins"] for r in sat), max(r["joins"] for r in sat)] if sat else None)
        assert s["time_rows"] == [{k: r[k] for k in ("a", "a_sha", "cycle", "nodes", "budget", "bound", "joins",
                                                     "seconds")} for r in rows if r["status"] == "time"]
        assert s["found_rows"] == [{k: r[k] for k in ("a", "a_sha", "cycle", "budget", "bound", "joins", "seconds")}
                                   for r in rows if r["status"] == "found"]


def test_each_answer_agrees_with_its_bound(runs, summary):
    for run, rows in runs.items():
        limit = summary["runs"][run]["seconds_limit"]
        for r in rows:
            if r["by"] in BOUND_ALONE:
                assert r["proved"] and r["status"] == "none" and r["bound"] > r["budget"] and r["again"] == 0
            else:
                assert r["by"] == "sat" and not r["proved"] and r["bound"] <= r["budget"] and r["joins"] > 0
            assert r["status"] in ("none", "time", "found") and (r["status"] == "found") == bool(r["found"])
            assert r["status"] != "time" or r["seconds"] >= limit
            assert r["forbidden"] == 0 and r["expressible"] == 0


def test_the_later_lists_are_the_new_strings_of_earlier_runs(runs, summary, lists):
    earlier = set(lists["all"])
    assert list(summary["derived"]) == ["egan_5907_a", "egan_5907_b", "egan_5907_c", "record_5907", "record_5906_a",
                                        "record_5906_b"]
    for name in summary["derived"]:  # in the order they were made
        got = set()
        for run, a, c in summary["derived"][name]:
            got |= {N.canon(w) for r in runs[run] if a is None or (r["a"], r["cycle"]) == (a, c)
                    for w in r["found"] or []}
        # the new classes of its regions, less those of earlier lists, and only those their own route spells
        assert lists[name] == numbered(k for k in got - earlier if tight(k)) and lists[name], name
        earlier |= set(lists[name])


def test_the_new_strings(runs, summary, lists, new, fingerprints):
    found = {}
    for run, rows in runs.items():
        s = summary["runs"][run]
        fam = lists[s["starts"]]
        nb = R.neighbours(7)
        for r in rows:
            if not r["found"]:
                continue
            free = sweep.region_of(r["cycle"], s["size"], nb)
            kept = [nd for nd in R.pieces(R.route_of(fam[r["a"]], 7), free) if R.one_cycle(nd[0]) not in free]
            for w in r["found"]:
                assert len(w) <= s["target"] and N.is_superpermutation(w, 7)
                # it differs from its start only inside the region: every run of kept permutations is walked whole
                where = {p: i for i, p in enumerate(R.route_of(w, 7))}
                for nd in kept:
                    assert [where[p] for p in nd] == list(range(where[nd[0]], where[nd[0]] + len(nd)))
                found.setdefault(N.canon(w), (run, r["a"], r["a_sha"], r["cycle"]))
    assert new == numbered(found) and not {fp(k) for k in new} & fingerprints.keys()
    assert [e["name"] for e in summary["new"]] == [RL.sha(k) for k in new]
    for e, k in zip(summary["new"], new):
        c = PW.counts(R.route_of(k, 7))
        m = 720 - 5 * c["X"]
        assert (e["length"], e["tight"], e["hops"], e["never"], e["X"], e["Y"], e["M"]) == (
            len(k), tight(k), H.hop_counts(k, 7), H.never_hopping(k, 7), c["X"], c["Y"], m)
        assert e["side"] == ("record" if m >= 250 else "egan") and [e["run"], e["a"], e["a_sha"], e["cycle"]] == list(
            found[k])
        own = R.string_of(R.route_of(k, 7))
        if own != k:  # loosely spelled: its own order of first occurrences spells a stored string
            assert e["spelled"] == dict(length=len(own), name=RL.sha(N.canon(own)), known=True)
            assert fp(N.canon(own)) in fingerprints
        else:
            assert e["spelled"] is None
        # on Egan's side every symbol still hops; on the record's side one symbol never hops again
        assert len(e["never"]) == (0 if e["side"] == "egan" else 1)
    assert collections.Counter((e["length"], e["side"]) for e in summary["new"])[(5905, "record")] == 0


def test_how_far_the_new_strings_are_from_the_stored_ones(summary, new, known):
    """The census distance (issue 77: walked 2-cycles not shared) to the nearest published string of 5,905, of
    Egan's 83 of 5,906 and of the blocked strings of 5,906 and 5,907 (exactly once all their source files are here;
    before, the nearest of those here is no nearer)."""
    X = np.array([structure.walked(k) for k in new])

    def apart(keys):
        Y = np.array([structure.walked(k) for k in keys])
        S = structure.shared(X, Y)
        return (np.maximum(X.sum(1)[:, None], Y.sum(1)[None, :]) - S).min(1).tolist()

    egan = FR.family(ROOT / "data" / "known" / "egan_7_5906_all83.txt")
    got, complete = known
    for field, keys in (("apart_5905", RL.published()), ("apart_egan", egan)):
        assert apart(keys) == [e[field] for e in summary["new"]], field
    for field, L in (("apart_5906", 5906), ("apart_5907", 5907)):
        mine, theirs = apart(sorted(k for k in got if len(k) == L)), [e[field] for e in summary["new"]]
        assert mine == theirs if complete else all(a >= b for a, b in zip(mine, theirs)), field
    assert max(min(e["apart_5905"], e["apart_egan"]) for e in summary["new"]) <= 1  # nothing new in substance


def test_the_new_strings_are_in_no_other_data_file(new, elsewhere):
    stored, _ = elsewhere
    assert not set(new) & (stored[5906] | stored[5907] | stored[5908])


def _again(r, lists, summary, known, **kw):
    """The region again, blocking the blocked classes that are here: all the published ones (all those of 5,905), so
    a region at 5,905 runs as it did; elsewhere the test takes only regions that met no stored string (`again` 0)."""
    s = summary["runs"][r["run"]]
    route = R.route_of(lists[s["starts"]][r["a"]], 7)
    if "card" in inspect.signature(sweep.one).parameters:  # the smaller encoding of issue 230, as the runs used
        kw["card"] = s["card"]
    return sweep.one(route, sweep.region_of(r["cycle"], s["size"], R.neighbours(7)), s["target"],
                     s["seconds_limit"], known=set(known[0]), most=3, **kw)


def test_regions_settled_by_the_bound_decided_again(runs, lists, summary, known):
    rows = [r for r in runs["tight_k60_e90"] if r["by"] == "lagrange"]
    # the region the bound settled in the fewest steps, and the one with the most steps below 100
    picks = [min(rows, key=lambda r: r["steps"]), max((r for r in rows if r["steps"] < 100), key=lambda r: r["steps"])]
    for r in picks:
        back = _again(r, lists, summary, known)
        for k in ("status", "by", "bound", "steps", "budget", "nodes", "proved"):
            assert back[k] == r[k], (r["a"], r["cycle"], k)


def test_the_record_side_region_with_new_strings_of_5907_decided_again(runs, lists, summary, known, fingerprints):
    """With the compiled bound: seconds (minutes without)."""
    pytest.importorskip("numba")
    (r,) = [r for r in runs["record_k100_e30"] if r["status"] == "found"]
    assert r["again"] == 0  # it met no stored string, so the blocked classes do not change its answer
    back = _again(r, lists, summary, known)
    for k in ("budget", "bound", "steps", "nodes", "by", "status"):
        assert back[k] == r[k], k
    for w in back["found"]:  # new strings of 5,907 (with the encoding of the runs the very same ones)
        assert len(w) <= 5907 and N.is_superpermutation(w, 7) and fp(N.canon(w)) not in fingerprints
    if "card" in inspect.signature(sweep.one).parameters:
        assert back["found"] == r["found"] and back["again"] == r["again"]


def test_a_region_at_5905_settled_by_sat_decided_again(runs, lists, summary, known):
    """The SAT region at 5,905 with the fewest joins: SAT goes through every route of 5,905 letters or less there, and
    each spells a published string (as in every region at 5,905 that SAT decided), whatever the encoding."""
    pytest.importorskip("numba")
    r = min((r for r in runs["record_5906_a_k60_e30"] if r["by"] == "sat"), key=lambda r: r["joins"])
    assert r["again"] > 0
    back = _again(r, lists, summary, known)
    for k in ("status", "by", "bound", "steps", "budget", "nodes", "joins", "found", "again"):
        assert back[k] == r[k], k
