"""Checks of data/region_walk (issues 194 and 197): the walks and the novelty searches agree with their summaries,
replay from the tools, and the strings in them are what they claim."""
from __future__ import annotations

import collections
import functools
import glob
import gzip
import hashlib
import io
import json
import lzma
import re
import statistics
import sys
import zipfile
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))

import region  # noqa: E402
import region_novel as novel  # noqa: E402
import region_walk as walk  # noqa: E402
import stored_strings as SS  # noqa: E402

DATA = ROOT / "data" / "region_walk"
WALKS = [json.loads(line) for line in gzip.open(DATA / "walks.jsonl.gz", "rt")]
NOVEL = [json.loads(line) for line in gzip.open(DATA / "novelty.jsonl.gz", "rt")]
RUNS = {s["run"]: s for s in json.loads((DATA / "novelty_summary.json").read_text())}
PUBLISHED = json.loads((DATA / "novelty_published.json").read_text())
SIX = {x["class_sha"]: x for x in PUBLISHED["classes"]}
SHORTEST = {5: 153, 6: 872}
STORED7 = [str(p) for p in sorted((ROOT / "data" / "known" / "5905").glob("*.txt"))] + [
    str(ROOT / "data" / "corpus" / "strings_5905.txt"), str(ROOT / "data" / "corpus" / "gathered" / "strings_5905.txt")]


def start_of(w):
    return [x.strip() for x in (ROOT / w["start_file"]).read_text().splitlines() if x.strip()][w["start_index"]]


START7 = "data/n7_5905_rebuilt_from_teodorescu_kernel.txt"


def record():
    return start_of(dict(start_file=START7, start_index=0))


def test_every_walk_starts_where_it_says_and_keeps_its_lengths():
    assert len(WALKS) >= 190
    for w in WALKS:
        s = start_of(w)
        assert len(s) == w["start_length"] and walk.is_superpermutation(s, w["n"])
        best = len(s)
        for m in w["moves"]:
            if w["kind"] == "focus" or w["up"] == 0:
                assert m["length"] <= best
            else:
                assert m["length"] <= best + w["up"]
            best = min(best, m["length"])
            if m["string"]:
                assert len(m["string"]) == m["length"] and walk.is_superpermutation(m["string"], w["n"])
        if w["complete"]:
            assert w["last"]["step"] == w["steps"] and w["last"]["best"] == best
            assert sum(m["fresh"] for m in w["moves"]) == w["last"]["distinct"] - 1
        else:
            assert w["stopped"]
        first = next((m["step"] for m in w["moves"] if m["length"] == SHORTEST.get(w["n"])), None)
        assert w["first_shortest"] == first


def test_the_five_symbol_table_comes_out_of_the_walks():
    groups = collections.defaultdict(list)
    for w in WALKS:
        if w["n"] == 5:
            assert w["complete"]
            k = "up" if w["kind"] == "up" else ("focused" if w["focus"] else "random")
            groups[(w["start_length"], k)].append(w)
    table = json.loads((DATA / "walks_summary.json").read_text())["five_symbols"]
    assert len(table) == len(groups) == 6
    for r in table:
        ws = groups[(r["start"], r["kind"])]
        hit = sorted(w["first_shortest"] for w in ws if w["first_shortest"] is not None)
        assert r["walks"] == len(ws) == 30 and r["reached"] == len(hit)
        assert r["strings_reached"] == len({w["start_index"] for w in ws if w["first_shortest"] is not None})
        assert r["median_step"] == hit[len(hit) // 2]
        assert r["mean_distinct"] == round(statistics.mean(w["last"]["distinct"] for w in ws), 1)
        assert r["timeouts"] == sum(w["last"]["time"] for w in ws) == 0


def test_the_walks_met_only_known_shortest_strings_at_five_symbols():
    known = {walk.canon(x.strip()) for x in (ROOT / "data" / "region_control" / "shortest_n5_153.txt").read_text()
             .splitlines() if x.strip()}
    met = {walk.canon(m["string"]) for w in WALKS if w["n"] == 5 for m in w["moves"]
           if m["length"] == 153 and m["string"]}
    counts = json.loads((DATA / "walks_shortest_met.json").read_text())
    assert met <= known and counts["met"] == len(met) and counts["classes"] == len(known)


def test_quick_walks_come_out_again():
    picked = [w for w in WALKS if w["n"] == 5][::37]
    assert len(picked) >= 4
    for w in picked:
        fh = io.StringIO()
        if w["kind"] == "focus":
            walk.walk(start_of(w), 5, w["size"], 60, w["limit"], w["seed"], w["focus"], fh)
        else:
            walk.walk_up(start_of(w), 5, w["size"], 60, w["limit"], w["seed"], w["up"], w["pup"], fh)
        got = [json.loads(x) for x in fh.getvalue().splitlines()]
        assert got == [m for m in w["moves"] if m["step"] <= 60]


def stored(length, paths):
    pat = re.compile("(?<![1-9])[1-7]{%d}(?![1-9])" % length)
    keys = set()
    for path in paths:
        for t in SS.texts(Path(path), DATA):  # but for the corpus's copies of this folder's strings
            keys.update(walk.canon(w) for w in pat.findall(t))
    return keys


def named_in_data(names):
    """Which of these short names any file of data/ outside this folder holds (gzip, xz and npz files unpacked)."""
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


def test_the_seven_symbol_strings_the_walks_met_are_counted_right():
    counts = json.loads((DATA / "walks_n7_strings.json").read_text())
    s5905 = stored(5905, STORED7)
    assert len(s5905) == counts["stored_5905"] == 92
    # every text file of data/ except this folder, which holds the walks' own strings
    every = [p for p in glob.glob(str(ROOT / "data" / "**" / "*"), recursive=True)
             if Path(p).is_file() and p.endswith((".txt", ".jsonl", ".json", ".gz", ".md"))
             and not Path(p).is_relative_to(DATA)]
    s5906 = stored(5906, every)
    met = {5905: set(), 5906: set()}
    for w in WALKS:
        if w["n"] == 7:
            for m in w["moves"]:
                if m["string"] and m["length"] in met:
                    met[m["length"]].add(walk.canon(m["string"]))
    assert counts["met_5905"] == len(met[5905]) and counts["new_5905"] == len(met[5905] - s5905)
    assert counts["met_5906"] == len(met[5906]) and counts["new_5906"] == len(met[5906] - s5906)
    new = [x for x in (DATA / "new_strings_n7.txt").read_text().splitlines() if x]
    assert len(new) == counts["new_5905"] + counts["new_5906"] == len({walk.canon(x) for x in new})
    assert all(walk.is_superpermutation(x, 7) for x in new)
    assert {walk.canon(x) for x in new} == (met[5905] - s5905) | (met[5906] - s5906)
    # nor does any file name them (the 98 published strings of 5,905, for one, are stored by name)
    assert not named_in_data({sha(walk.canon(x)) for x in new})
    assert named_in_data(set(SIX)) == set(SIX)
    if new:
        sys.path.insert(0, str(ROOT / "experiments" / "structure_census"))
        from nearest import nearest

        assert [r["apart"] for r in nearest(new)] == counts["new_apart"]


def test_the_novelty_runs_agree_with_their_summary():
    by_run = collections.defaultdict(list)
    for r in NOVEL:
        by_run[r["run"]].append(r)
    assert set(by_run) <= set(RUNS)
    for name, s in RUNS.items():
        rs = by_run.get(name, [])
        assert len(rs) == s["regions"] == s["expected"], name
        assert len({(r["index"], r["cycle"]) for r in rs}) == len(rs)
        assert dict(collections.Counter(r["status"] for r in rs)) == s["status"]
        # every region decided, but for the controls with the strings of pull request 57, which may run out of time
        assert set(s["status"]) == {"none"} or (name.startswith("n7_pr57_") and set(s["status"]) <= {"none", "time"})
        assert s["found"] == sum(len(r["found"]) for r in rs) and s["again"] == sum(r["again"] for r in rs)
        assert s["found_hidden"] == sum(f["hidden"] for r in rs for f in r["found"])
        if name.startswith("n7_pr57_"):                    # the region covers that class, so it comes back
            assert s["hidden"]["class_sha"] in {sha(f["key"]) for r in rs for f in r["found"]}
        for r in rs:
            assert r["n"] == s["n"] and r["size"] == s["size"] and len(r["region"]) <= s["size"]
            for f in r["found"]:
                assert walk.is_superpermutation(f["string"], r["n"]) and walk.canon(f["string"]) == f["key"]
                if name.startswith("n7_pr57_") or name == "n7_others_k40":
                    # only published classes that were not forbidden come back
                    assert not f["hidden"] and sha(f["key"]) in SIX
                else:
                    assert f["hidden"] and f["key"] == hidden_key(s)
    assert RUNS["n7_record_k40"]["regions"] == 720 and RUNS["n7_record_k40"]["found"] == 0


def sha(key):
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def classes7():
    """The stored classes of 5,905 by their short names."""
    return {sha(k): k for k in {novel.canon(w) for w in novel.words(STORED7, 5905, 7)}}


def test_each_stored_string_is_spelled_by_its_own_order():
    # the clauses forbid each stored string's order of first occurrences; that order spells the string itself
    five = [str(ROOT / "data" / "region_control" / "shortest_n5_153.txt")]
    for paths, length, n in ((five, 153, 5), (STORED7, 5905, 7)):
        for w in novel.words(paths, length, n):
            for u in (w, w[::-1]):
                assert region.string_of(region.route_of(u, n)) == u


def published():
    """The 98 published classes of 5,905 by short name, each rebuilt from its main path and finish (issue 73)."""
    sys.path.insert(0, str(ROOT))
    from superperm.routes import build_string

    out = {}
    for line in (ROOT / "data" / "cross_finish" / "every_finish_5905.jsonl").read_text().splitlines():
        r = json.loads(line)
        fins = json.loads(r["finishes"]) if isinstance(r["finishes"], str) else r["finishes"]
        for loops, fp in zip(fins, r["strings"]):
            out.setdefault(fp, build_string(r["route"], sorted(loops)))
    return out


def greedy_cover(steps):
    left, cover = set(range(len(steps))), []
    while left:
        count = collections.Counter(region.one_cycle(p) for i in left for p in steps[i])
        c = count.most_common(1)[0][0]
        cover.append(c)
        left = {i for i in left if c not in (region.one_cycle(steps[i][0]), region.one_cycle(steps[i][1]))}
    return cover


def test_the_published_classes_the_search_did_not_forbid():
    pub = published()
    named = set((ROOT / "data" / "cross_finish" / "strings_5905_reached.txt").read_text().split())
    assert set(pub) == named and len(pub) == PUBLISHED["published_classes"] == 98
    assert all(sha(novel.canon(w)) == h for h, w in pub.items())
    ours = set(classes7())
    assert ours <= set(pub) and len(ours) == PUBLISHED["forbidden_classes"] == 92
    assert set(SIX) == set(pub) - ours
    assert all(walk.is_superpermutation(pub[h], 7) for h in SIX)
    # every string found at seven symbols is published; those of the six are listed with the regions that found them
    found = collections.defaultdict(list)
    for r in NOVEL:
        for f in r["found"] if r["n"] == 7 else []:
            assert sha(f["key"]) in pub
            if sha(f["key"]) in SIX:
                found[sha(f["key"])].append(dict(run=r["run"], index=r["index"], cycle=r["cycle"]))
    assert all(found[h] == x["found_by"] for h, x in SIX.items())
    p57 = {h for h, x in SIX.items() if x["pull_request_57"]}
    assert p57 == {RUNS[f"n7_pr57_{j}"]["hidden"]["class_sha"] for j in range(3)}
    # how near the record: every renaming within 560 broken steps, and the regions of the sweep that cover one
    route = region.route_of(record(), 7)
    words = [pub[h] for h in sorted(SIX)]
    cand = novel.near(route, words, novel.Perms(7), 560)
    sweep = [r["region"] for r in NOVEL if r["run"] == "n7_record_k40"]
    assert len(sweep) == PUBLISHED["regions_checked"] == 720
    for h, x in SIX.items():
        mine = [idx for idx, lab in cand if sha(novel.canon(lab)) == h]
        assert len(mine) == x["renamings_within_560"] and min(map(len, mine)) == x["fewest_broken"]
        covers = [greedy_cover([(route[i], route[i + 1]) for i in idx]) for idx in mine]
        assert min(map(len, covers)) == x["greedy_cover"]
        covering = sum(any(all(region.one_cycle(route[i]) in free or region.one_cycle(route[i + 1]) in free
                               for i in idx) for idx in mine) for free in map(set, sweep))
        assert covering == x["covering_regions"]
    folder = ROOT / "data" / "known" / "5905_pr57"
    if folder.exists():                                    # comes with PR #170
        theirs = {sha(novel.canon(w)) for w in novel.words(sorted(str(p) for p in folder.glob("*.txt")), 5905, 7)}
        assert len(theirs) == PUBLISHED["pull_request_57"]["classes_in_files"]
        assert theirs - ours == p57 and len(p57) == PUBLISHED["pull_request_57"]["not_forbidden"]


def test_the_other_classes_start_from_their_canonical_forms():
    rs = [r for r in NOVEL if r["run"] == "n7_others_k40"]
    keys = sorted(classes7().values(), key=lambda k: hashlib.sha256(k.encode()).hexdigest())
    rec = sha(novel.canon(record()))
    for r in rs:
        assert sha(keys[r["index"]]) == r["class_sha"] != rec
    per = collections.Counter(r["index"] for r in rs)
    assert set(per.values()) == {8} and len(per) == 91


def hidden_key(s):
    if s["hidden"] is None:
        return None
    if "class_sha" in s["hidden"]:
        return classes7()[s["hidden"]["class_sha"]]
    xs = [x.strip() for x in (ROOT / s["start_file"]).read_text().splitlines() if x.strip()]
    return novel.canon(xs[s["hidden"]["start_file_index"]])


def test_the_novelty_runs_name_their_stored_strings():
    stored = json.loads((DATA / "novelty_stored.json").read_text())
    # the classes the runs forbade are still in the files they came from (other files may hold more)
    five = {sha(novel.canon(w)) for w in novel.words([str(ROOT / stored["5"]["files"][0])], 153, 5)}
    assert set(stored["5"]["classes"]) <= five and len(set(stored["5"]["classes"])) == 6
    assert set(stored["7"]["classes"]) <= set(classes7()) and len(set(stored["7"]["classes"])) == 92
    assert sha(novel.canon(record())) in stored["7"]["classes"]
    for s in RUNS.values():
        if s["n"] == 6:
            start = (ROOT / s["start_file"]).read_text().split()[s["start_index"]]
            assert len(start) == 872 and walk.is_superpermutation(start, 6)
            assert s["stored_classes"] == stored["6"]["classes"] == 22560
        else:
            assert s["stored_classes"] == len(stored[str(s["n"])]["classes"])
            if s["n"] == 7 and s["run"] != "n7_others_k40":
                assert s["start_file"] == START7 and s["start_index"] == 0


def test_the_stored_strings_near_the_record():
    near = json.load(gzip.open(DATA / "novelty_near_record.json.gz", "rt"))
    keys = classes7()
    rec = record()
    route = region.route_of(rec, 7)
    # every other stored class has a renaming within 560 broken steps of the record
    assert {x["class_sha"] for x in near} == set(keys) - {sha(novel.canon(rec))} and len(keys) == 92
    for x in near[::23]:
        key = keys[x["class_sha"]]
        u = key[::-1] if x["reversed"] else key
        lab = "".join(x["renaming"][int(c) - 1] for c in u)
        rb = region.route_of(lab, 7)
        succ = dict(zip(rb, rb[1:]))
        broken = [(route[i], route[i + 1]) for i in range(len(route) - 1) if succ.get(route[i]) != route[i + 1]]
        assert len(broken) == x["broken"] <= 560
        cover = set(x["cover"])
        assert all(region.one_cycle(p) in cover or region.one_cycle(q) in cover for p, q in broken)


def test_five_symbol_controls_come_out_again():
    src = ROOT / "data" / "region_control" / "shortest_n5_153.txt"
    xs = [x.strip() for x in src.read_text().splitlines() if x.strip()]
    P = novel.Perms(5)
    route = region.route_of(xs[0], 5)
    for j in (1, 3):
        name = f"n5_hide{j}"
        kept = [x for i, x in enumerate(xs) if i != j]
        cand = novel.near(route, kept, P, 2 * 6 * 5)
        known = {novel.canon(x) for x in kept}
        for r in [r for r in NOVEL if r["run"] == name][::5]:
            free = set(r["region"])
            inside = {p for p in route if region.one_cycle(p) in free}
            forbid = [lab for idx, lab in cand if all(route[i] in inside or route[i + 1] in inside for i in idx)]
            status, found, nodes, expressible, again = novel.novel(route, free, forbid, known, 5, 60, most=200)
            assert (status, nodes, len(forbid), again) == ("none", r["nodes"], r["forbidden"], r["again"])
            assert sorted(region.string_of(f) for f in found) == sorted(f["string"] for f in r["found"])


@functools.lru_cache(maxsize=None)
def near_the_record():
    """The record's route and every renaming and direction of a stored class within 560 broken steps of it."""
    route = region.route_of(record(), 7)
    return route, novel.near(route, novel.words(STORED7, 5905, 7), novel.Perms(7), 560)


def replay7(r, known):
    route, cand = near_the_record()
    free = set(r["region"])
    inside = {p for p in route if region.one_cycle(p) in free}
    forbid = [lab for idx, lab in cand if novel.canon(lab) in known
              and all(route[i] in inside or route[i + 1] in inside for i in idx)]
    status, found, nodes, _, again = novel.novel(route, free, forbid, known, 4, 120, most=50)
    assert (status, nodes, len(forbid), again) == ("none", r["nodes"], r["forbidden"], r["again"])
    return found


def test_a_seven_symbol_control_comes_out_again():
    s = RUNS["n7_control_hide0"]
    r = next(r for r in NOVEL if r["run"] == "n7_control_hide0")
    hidden = hidden_key(s)
    found = replay7(r, set(classes7().values()) - {hidden})
    assert [novel.canon(region.string_of(f)) for f in found] == [hidden] * len(r["found"])


def test_a_region_of_the_record_sweep_comes_out_again():
    # the quickest region that met a route spelling a stored string another way
    r = min((r for r in NOVEL if r["run"] == "n7_record_k40" and r["again"]), key=lambda r: r["seconds"])
    assert replay7(r, set(classes7().values())) == []
