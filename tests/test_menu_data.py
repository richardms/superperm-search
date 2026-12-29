"""Data of issue 267 (data/menu/): the record's ends one and two letters longer, the strings, the menu."""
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

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for d in ("between_ends", "sym_chains", "cross_finish", "region_walk", "region_control", "price_walk"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

sys.path.insert(0, str(ROOT / "experiments" / "structure_census"))

import every as EV  # noqa: E402
import nearest as NE  # noqa: E402
import extend  # noqa: E402
import record_middle as RM  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
import two_ends  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import build_string, lay  # noqa: E402
from chains import join_codes  # noqa: E402

DATA = ROOT / "data" / "menu"
SUMMARY = json.loads((DATA / "menu_summary.json").read_text())
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
PATHS = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
RUNS = [json.loads(x) for x in gzip.open(DATA / "menu_runs.jsonl.gz", "rt")]


def sha(k):
    return hashlib.sha256(k.encode()).hexdigest()


def first_letters(s):
    m = {}
    for c in s:
        m.setdefault(c, str(len(m) + 1))
    return "".join(m[c] for c in s)


def own(r):   # the finishes that give a string of their own, not another finish's read backwards
    return [f for f in r["finishes"] if "same_string_as" not in f]


def test_the_new_strings_are_superpermutations_in_canonical_form():
    assert len(NEW) == SUMMARY["new_strings"] == len(set(NEW))
    assert NEW == sorted(NEW, key=lambda k: (len(k), sha(k)))
    assert {len(k) for k in NEW} <= {5906, 5907}
    assert all(N.canon(k) == k and N.is_superpermutation(k, 7) for k in NEW)


def test_the_new_strings_are_in_no_other_data_file():
    new = set(NEW)
    pats = [re.compile("(?<![0-9])[1-7]{%d}(?![0-9])" % L) for L in sorted({len(k) for k in NEW})]
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and DATA not in p.parents:
            for t in SS.texts(p, DATA):   # lines of data/corpus gathered from here later do not count
                for pat in pats:
                    hits = {N.canon(w) for w in set(pat.findall(t)) if len(set(w)) == 7} & new
                    assert not hits, (p, len(hits))


def test_every_finish_builds_its_string_and_every_new_string_has_its_finish():
    used = collections.Counter()
    held = collections.defaultdict(set)
    twins = 0
    for r in PATHS:
        built = []
        for f in r["finishes"]:
            s = build_string(r["route"], f["loops"])
            k = N.canon(s)
            assert len(k) == r["L"]
            if "same_string_as" in f:   # two finishes of one main path: one string is the other read backwards
                j = f["same_string_as"]
                assert j < len(built) and "same_string_as" not in r["finishes"][j]
                assert first_letters(s[::-1]) == first_letters(built[j]) and f["loops"] != r["finishes"][j]["loops"]
                twins += 1
            built.append(s)
            if "new" in f:
                assert NEW[f["new"]] == k
                used[f["new"]] += "same_string_as" not in f
            else:
                held[f["stored_in"]].add(k)
        assert len({N.canon(s) for s in built}) == len(own(r))
    assert sorted(used) == list(range(len(NEW))) and set(used.values()) == {1}
    assert twins == SUMMARY["twin_classes"] == sum(s["twin_finishes"] for s in SUMMARY["lengths"].values())
    for name, ks in held.items():   # the file named holds the class (in some labelling and direction)
        there = set()
        for L in {len(k) for k in ks}:
            pat = re.compile("(?<![0-9])[1-7]{%d}(?![0-9])" % L)
            there |= {N.canon(w) for t in SS.texts(ROOT / name) for w in set(pat.findall(t)) if len(set(w)) == 7}
        assert ks <= there, name


def test_every_main_path_reads_as_the_record_middle_with_two_ends():
    assert RM.cycles(RM.MID) == SUMMARY["middle_M"] == 334 and RM.MIDDLE == SUMMARY["middle"]
    ids = set()
    for r in PATHS:
        m = RM.read(r["route"])
        assert m == r["reading"] and r["M"] == RM.cycles(RM.tokens(r["route"]))
        assert lay(r["route"], 7).score == 15 - 5 * (r["L"] - 5905)   # value 10 for 5,906, 5 for 5,907
        if m["whole"]:
            assert r["M"] == 334 + m["left_M"] + m["right_M"]
        ids.add((r["L"], extend.ident(r["route"])))   # a 5,906 and a 5,907 can walk the same 1-cycles in one order
    assert len(ids) == len(PATHS)
    order = collections.defaultdict(dict)
    for r in PATHS:
        order[extend.ident(r["route"])][r["L"]] = r
    both = [v for v in order.values() if len(v) == 2]
    assert len(both) == SUMMARY["same_order_as_5906"]
    for v in both:   # the same 1-cycles in the same order, split into one more row
        assert v[5907]["rows"] == v[5906]["rows"] + 1 and v[5907]["M"] == v[5906]["M"]
    for L, s in SUMMARY["lengths"].items():
        ps = [r for r in PATHS if r["L"] == int(L)]
        assert s["main_paths"] == len(ps) and s["whole_middle"] == sum(r["reading"]["whole"] for r in ps)
        assert s["finishes"] == sum(len(r["finishes"]) for r in ps)
        assert s["strings"] == sum(len(own(r)) for r in ps)
        assert s["new"] == sum("new" in f for r in ps for f in own(r))
        by_m = collections.Counter()
        for r in ps:
            by_m[str(r["M"])] += len(own(r))
        assert s["strings_by_M"] == dict(by_m)


def test_every_finish_of_some_main_paths_again():
    rng = random.Random(267)
    for r in rng.sample(PATHS, 6):
        e = EV.every(r["route"], cap=50_000_000, most=100_000)
        assert e["result"] == "complete"
        assert sorted(sorted(int(q) for q in f) for f in e["finishes"]) == sorted(f["loops"] for f in r["finishes"])


def test_the_runs_agree_with_their_rows():
    rows = collections.defaultdict(list)
    for r in RUNS:
        rows[r["run"]].append(r)
    known = {extend.ident(t) for t in extend.known_routes(5905)}
    working = collections.defaultdict(set)
    for name, s in SUMMARY["runs"].items():
        rs = rows[name]
        ids = {extend.ident(r["route"]) for r in rs}
        assert len(ids) == s["distinct"] and len(ids - known) == s["not_known"]
        assert all(r["known"] == (extend.ident(r["route"]) in known) for r in rs)
        assert sum(r["result"] == "works" for r in rs) <= s["status"]["works"]
        dec = collections.Counter(r["decided"]["result"] for r in rs if r["result"] == "open")
        assert dict(dec) == s["open_decided"] and sum(dec.values()) == sum(r["result"] == "open" for r in rs)
        good = {extend.ident(r["route"]) for r in rs if r["result"] == "works" or r.get("decided", {}).get("result")
                == "works"}
        assert len(good) == s["working_main_paths"] and len(good - known) == s["working_not_known"]
        if s["delta"] == 0:
            assert good <= known   # at 5,905 only the known main paths work
        working[s["length"]] |= good
    for L, ids in working.items():
        if L != 5905:
            assert ids == {extend.ident(r["route"]) for r in PATHS if r["L"] == L}


@pytest.mark.parametrize("name", ["m5_s3l3", "m10_s3l3"])
def test_the_smallest_runs_again(name, tmp_path):
    s = SUMMARY["runs"][name]
    routes = extend.known_routes(5905)
    count = {"extensions": 0}
    texts = list(extend.candidates(routes, s["L"], s["delta"], join_codes(s["joins"]), s["strip"], count))
    assert count["extensions"] == len(texts) == s["laid"]
    known = {extend.ident(r) for r in routes}
    res, distinct, new, sec = two_ends.search(texts, s["cap"], 1, tmp_path / "run.jsonl", known)
    assert res == s["status"] and distinct == s["distinct"] and new == s["not_known"]
    mine = {extend.ident(json.loads(x)["route"]) for x in open(tmp_path / "run.jsonl")}
    assert mine == {extend.ident(r["route"]) for r in RUNS if r["run"] == name}


def test_the_open_main_paths_decided_dead_are_dead():
    for r in RUNS:
        if r["result"] == "open" and r["decided"]["result"] == "dead":
            res, loops, nodes = settle(r["route"], 7, 0, r["decided"]["cap"])
            assert res == "dead" and int(nodes) == r["decided"]["nodes"], r["route"]


def test_how_far_some_new_strings_are_from_the_structure_census():
    apart = {}
    for r in PATHS:
        for f in r["finishes"]:
            if "new" in f:
                apart[f["new"]] = f["apart"]
    assert collections.Counter(apart.values()) == {int(k): v for k, v in SUMMARY["apart"].items()}
    some = random.Random(267).sample(sorted(apart), 12)
    got = NE.nearest([NEW[i] for i in some])
    assert [g["apart"] for g in got] == [apart[i] for i in some]
