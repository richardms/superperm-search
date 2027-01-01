"""Data of issue 261 (docs/record_range.md): is there a string of 5,905 letters whose main path holds M 1-cycles
outside the published strings' 350 to 410, or at the 365 that none of them has?

The rows are in `data/record_range/record_range_runs.jsonl.gz` (one line a region of a `loop_wall.py sweep`, with
field `run`), the counts in `record_range_summary.json`.  A start is a published string of 5,905 letters
(`start`: {"published": I}) or a stored string of 5,906, given by the line of a data file that holds its class
(`start`: {"data": FILE, "line": I}; a `.jsonl.gz` line holds it in its field `string`).
"""
from __future__ import annotations

import collections
import gzip
import json
import lzma
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")
pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
for sub in ("price_walk", "region_walk", "region_control", "never_hop", "gather_corpus", "between_ends", "sym_chains"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import extend  # noqa: E402
import gather as G  # noqa: E402
import lagrange_sweep as LS  # noqa: E402
import loop_wall as LW  # noqa: E402
import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import region_relink as RL  # noqa: E402
import stored_strings as SS  # noqa: E402
from chains import join_codes  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import lay, mirror, parse  # noqa: E402

DATA = ROOT / "data" / "record_range"
NB = R.neighbours(7)
CYCLES = sorted(NB)
WINDOWS = {"below": (75, 200), "hole": (71, 71), "above": (None, 61)}
TOKEN = re.compile(r"\d|\[\d+\]")


def m_of(k):
    """M as the string reads (first occurrences)."""
    return 720 - 5 * PW.counts(R.route_of(k, 7))["X"]


def cycles(ts):
    return sum(int(x) for x in ts if not x.startswith("["))


def start_string(ref):
    if "published" in ref:
        s = RL.published()[ref["published"]]
        return s[::-1] if ref.get("reversed") else s
    p = ROOT / ref["data"]
    x = (gzip.open(p, "rt") if p.suffix == ".gz" else open(p)).read().split("\n")[ref["line"]]
    return N.canon(json.loads(x)["string"] if p.name.endswith(".jsonl.gz") else x)


def inside(x, lo, hi):
    return (lo is None or x >= lo) and (hi is None or x <= hi)


@pytest.fixture(scope="module")
def data():
    rows = collections.defaultdict(list)
    for line in gzip.open(DATA / "record_range_runs.jsonl.gz", "rt"):
        r = json.loads(line)
        rows[r["run"]].append(r)
    return rows, json.loads((DATA / "record_range_summary.json").read_text())


def test_the_published_strings_by_m(data):
    """The 98 published strings of 5,905 have M from 350 to 410, none at 365, and read the same either way."""
    summary = data[1]["published"]
    pub = RL.published()
    assert len(pub) == 98 and {len(s) for s in pub} == {5905}
    forwards = collections.Counter(m_of(s) for s in pub)
    assert all(m_of(s[::-1]) == m_of(s) for s in pub) and summary["read_otherwise_backwards"] == []
    assert {str(m): n for m, n in sorted(forwards.items())} == summary["by_M"]
    assert (min(forwards), max(forwards), summary["missing_between"]) == (350, 410, [365])
    for m, idx in summary["edges"].items():
        assert sorted(i for i, s in enumerate(pub) if m_of(s) == int(m)) == idx


def test_one_middle_and_two_ends(data):
    """Every published main path is the same middle with one of a few ends on each side, and the sizes of the ends
    allow exactly the values of M that the published strings have: 365 is not among them."""
    ends = data[1]["ends"]
    pub = RL.published()
    paths = collections.defaultdict(list)
    for i, s in enumerate(pub):
        text, loops = G.main_path_of(s)
        assert cycles(TOKEN.findall(text)) == m_of(s)
        paths[text].append(i)
    assert len(paths) == ends["main_paths"]
    mid = TOKEN.findall(ends["middle"]["text"])
    assert (len(mid), cycles(mid)) == (ends["middle"]["tokens"], ends["middle"]["M"])
    left, right, pairs = collections.Counter(), collections.Counter(), collections.Counter()
    for text, idx in paths.items():
        ts = TOKEN.findall(text)
        ks = [k for k in range(len(ts) - len(mid) + 1) if ts[k:k + len(mid)] == mid]
        assert len(ks) == 1
        a, b = ts[:ks[0]], ts[ks[0] + len(mid):]
        left["".join(a)] += len(idx)
        right["".join(b)] += len(idx)
        pairs[(cycles(a), cycles(b))] += len(idx)
    assert left == {e["end"]: e["strings"] for e in ends["left"]}
    assert right == {e["end"]: e["strings"] for e in ends["right"]}
    assert [[a, b, n] for (a, b), n in sorted(pairs.items())] == ends["pairs"]
    lsz = {cycles(TOKEN.findall(e)) for e in left}
    rsz = {cycles(TOKEN.findall(e)) for e in right}
    possible = sorted({cycles(mid) + a + b for a in lsz for b in rsz})
    assert possible == ends["possible_M"] == sorted({m_of(s) for s in pub})
    assert 365 not in possible


def test_every_sweep_asks_its_regions_once(data):
    rows, summary = data
    assert set(rows) == set(summary["runs"])
    totals = collections.defaultdict(collections.Counter)
    for run, v in summary["runs"].items():
        rs = rows[run]
        chosen = CYCLES[:: v["every"]]
        assert sorted(r["cycle"] for r in rs) == sorted(chosen) and len(rs) == v["regions"] == v["regions_wanted"]
        assert dict(collections.Counter(r["status"] for r in rs)) == v["status"]
        assert dict(collections.Counter(r["by"] for r in rs)) == v["by"]
        for r in rs:
            assert r["start"] == v["start"] and (r["target"], r["size"], r["seed"]) == (5905, v["size"], v["seed"])
            assert (r["fewest_loops"], r["loops"]) == WINDOWS[v["window"]]
            assert (r["L"], r["X"]) == (v["start_L"], v["start_X"])
        key = ("published_t900" if run.endswith("_t900") else v["kind"] + "_" + v["window"]
               + ("" if v["size"] == 80 else f"_k{v['size']}"))
        totals[key].update(v["status"])
    assert {k: dict(c) for k, c in totals.items()} == summary["totals"]
    assert summary["found"] == sum(c["found"] for c in totals.values()) == 0


def test_every_start(data):
    """A published start (read backwards where it says so) is a 5,905 whose loops lie outside the window (a string
    found would have another M); a stored start is a 5,906 whose loops lie inside it (a string found would be
    shorter, with the M asked)."""
    rows, summary = data
    for run, v in summary["runs"].items():
        s = start_string(v["start"])
        c = PW.counts(PW.settle(s))
        assert (c["L"], c["X"], 720 - 5 * c["X"]) == (v["start_L"], v["start_X"], v["start_M"]) == (
            c["L"], c["X"], m_of(s))
        lo, hi = WINDOWS[v["window"]]
        assert v["M_asked"] == [720 - 5 * x for x in (hi, lo) if x is not None]
        if v["kind"] == "published":
            assert c["L"] == 5905 and not inside(c["X"], lo, hi)
        else:
            assert v["kind"] == "stored" and c["L"] == 5906 and inside(c["X"], lo, hi)
            got = G.main_path_of(s)
            mp = v["main_path"]
            assert (got is None) == (mp["reads"] == "no")
            if got:
                ts, mid = TOKEN.findall(got[0]), TOKEN.findall(summary["ends"]["middle"]["text"])
                ks = [k for k in range(len(ts) - len(mid) + 1) if ts[k:k + len(mid)] == mid]
                assert (len(ks) == 1) == (mp["reads"] == "record middle")
                if ks:
                    assert (cycles(ts[:ks[0]]), cycles(ts[ks[0] + len(mid):])) == (mp["left"], mp["right"])
                else:
                    k = mp["kept"]
                    assert 0 < k < len(mid)
                    held = [any(ts[j:j + len(sub)] == sub for j in range(len(ts) - len(sub) + 1))
                            for sub in (mid[:k], mid[len(mid) - k:], mid[:k + 1], mid[len(mid) - k - 1:])]
                    assert (held[0] or held[1]) and not (held[2] or held[3])


def test_the_windows_ask_for_the_m_outside_the_range():
    """X loops leave M = 720 - 5X 1-cycles on the main path: X >= 75 is M <= 345, X = 71 is M = 365 and X <= 61 is
    M >= 415."""
    assert 720 - 5 * WINDOWS["below"][0] == 345
    assert 720 - 5 * WINDOWS["hole"][0] == 720 - 5 * WINDOWS["hole"][1] == 365
    assert 720 - 5 * WINDOWS["above"][1] == 415


@pytest.mark.parametrize("kind,window", [("published", "below"), ("published", "hole"), ("published", "above"),
                                         ("stored", "hole")])
def test_the_quickest_none_again(data, kind, window):
    """Solve again the region that the sweeps of a kind and window decided quickest, and find again that it holds no
    such string; from a 5,906, where the bound settles it without looking at the loops, not with any M either."""
    rows, summary = data
    best = min((r for run, v in summary["runs"].items() if (v["kind"], v["window"]) == (kind, window)
                for r in rows[run] if r["status"] == "none"), key=lambda r: r["seconds_used"])
    route = PW.settle(start_string(best["start"]))
    free = LS.region_of(best["cycle"], best["size"], NB, best["seed"])
    status, new, info = LW.one(route, free, 5905, 60.0, best["fewest_loops"], best["loops"], best["card"])
    assert (status, new, info["by"]) == ("none", None, best["by"])
    if kind == "stored" and best["by"] == "lagrange":
        assert LW.one(route, free, 5905, 60.0, None, None, best["card"])[:2] == ("none", None)


@pytest.mark.parametrize("run", ["s3l3", "s5l6"])
def test_the_smallest_end_replacements_again(data, run):
    """Cut STRIP rows off either end of every known main path of 5,905 and lay back up to L rows of the same value
    (`extend.py` of issue 50): the stored totals come out again, and every main path that works is a known one."""
    v = data[1]["end_replacements"][run]
    routes = extend.known_routes(5905)
    known = {extend.ident(r) for r in routes}
    count = {"extensions": 0}
    res, works = collections.Counter(), set()
    for e in extend.candidates(routes, v["L"], 0, join_codes(v["joins"]), v["strip"], count):
        r, loops, nodes = settle(e, 7, 0, v["cap"])
        res[r] += 1
        if r == "works":
            works.add(extend.ident(e))
    assert (len(routes), count["extensions"]) == (v["main_paths"], v["extensions"])
    for name, w in data[1]["end_replacements"].items():
        assert w["cuts_passing_a_four_letter_join"] == sum(
            any(len(j) == 4 for d, j in parse(x)[-w["strip"] - 1:-1]) for r in routes for x in (r, mirror(r)))
    assert {k: res[k] for k in ("works", "dead", "open")} == v["status"]
    assert works <= known and len(works) == v["distinct_works"]


def test_every_end_replacement_that_stayed_open_is_dead(data):
    """The main paths that `settle` left open at its node cap of 100,000 are dead with a bigger cap, and none of
    them is a known one."""
    summary = data[1]
    opens = summary["end_replacements_open"]
    assert len(opens) == sum(v["status"]["open"] for v in summary["end_replacements"].values())
    known = {extend.ident(r) for r in extend.known_routes(5905)}
    paths = {}
    for x in opens:
        assert paths.setdefault(extend.ident(x["route"]), x["path"]) == x["path"]
    assert sorted(paths.values()) == list(range(len(paths)))
    for route in {x["route"] for x in opens}:
        assert extend.ident(route) not in known
        r, loops, nodes = settle(route, 7, 0, 10 ** 6)
        assert r == "dead" and all(x["result"] == "dead" and x["nodes"] == nodes for x in opens if x["route"] == route)


def stored_routes():
    return [json.loads(x) for x in lzma.open(DATA / "stored_5906_main_paths.jsonl.xz", "rt") if x.strip()]


def test_the_main_paths_of_the_stored_strings_of_5906(data):
    """`stored_5906_main_paths.jsonl.xz` holds the main paths (`main_path_of`) of stored classes of 5,906, as many
    as the summary counts, each laying with the M it gives.  Data added later may add classes, not take them away."""
    rows, s = stored_routes(), data[1]["stored_5906"]
    assert len(rows) == s["main_paths"] and s["main_paths"] + s["not_main_paths"] == s["classes"]
    assert collections.Counter(r["M"] for r in rows) == {int(m): c for m, c in s["by_M"].items()}
    for r in rows:
        k = lay(r["route"], 7)
        assert k is not None and len(k.cycles) == r["M"] == cycles(TOKEN.findall(r["route"]))
    held, now, left = [], set(), {r["route"] for r in rows}
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file():
            held.append({N.canon(w) for t in SS.texts(p) for w in SS.Runs(5906).findall(t) if len(set(w)) == 7})
    held.extend(SS.packed(5906, 7, ROOT))
    for words in sorted(held, key=len):  # the big files are later ones: stop when every main path has been read
        if not left and len(now) >= s["classes"]:
            break
        for k in sorted(words - now):
            if N.is_superpermutation(k, 7):
                now.add(k)
                got = G.main_path_of(k)
                left.discard(got and got[0])
    assert not left and len(now) >= s["classes"]


def test_the_smallest_shorter_end_replacements_again(data):
    """Cut 3 rows off either end of the main path of every stored class of 5,906 and lay back up to 3 rows worth 5
    more (one letter shorter): the stored totals come out again, and every main path that works is a known one of
    5,905."""
    v = data[1]["end_replacements_shorter"]["s3l3"]
    routes = [r["route"] for r in stored_routes()]
    known = {extend.ident(r) for r in extend.known_routes(5905)}
    count = {"extensions": 0}
    res, works = collections.Counter(), set()
    for e in extend.candidates(routes, v["L"], v["delta"], join_codes(v["joins"]), v["strip"], count):
        r, loops, nodes = settle(e, 7, 0, v["cap"])
        res[r] += 1
        if r == "works":
            works.add(extend.ident(e))
    assert (v["delta"], len(routes), count["extensions"]) == (5, v["main_paths"], v["extensions"])
    for name, w in data[1]["end_replacements_shorter"].items():
        assert w["cuts_passing_a_four_letter_join"] == sum(
            any(len(j) == 4 for d, j in parse(x)[-w["strip"] - 1:-1]) for r in routes for x in (r, mirror(r)))
    assert {k: res[k] for k in ("works", "dead", "open")} == v["status"]
    assert works <= known and len(works) == v["distinct_works"]


def test_every_shorter_end_replacement_that_stayed_open_is_dead(data):
    """The main paths of 5,905 laid on the stored 5,906s that `settle` left open at 100,000 nodes are dead with a
    bigger cap, and none of them is a known one."""
    summary = data[1]
    opens = summary["end_replacements_shorter_open"]
    assert len(opens) == sum(v["status"]["open"] for v in summary["end_replacements_shorter"].values())
    known = {extend.ident(r) for r in extend.known_routes(5905)}
    for route in {x["route"] for x in opens}:
        assert extend.ident(route) not in known
        r, loops, nodes = settle(route, 7, 0, 10 ** 6)
        assert r == "dead" and all(x["result"] == "dead" and x["nodes"] == nodes for x in opens if x["route"] == route)
