"""The data of issue 273 (data/glue): main paths glued as words of rows, their verdicts, the new strings of 5,906."""
import collections
import functools
import json
import lzma
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "glue"
sys.path.insert(0, str(ROOT))
for d in ("glue", "between_ends", "sym_chains", "region_walk"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import extend  # noqa: E402
import glue as G  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from superperm.routes import build_string, lay, mirror, parse  # noqa: E402

SUMMARY = json.loads((DATA / "glue_summary.json").read_text())
GLUED = [json.loads(x) for x in lzma.open(DATA / "glued.jsonl.xz", "rt")]
PATHS = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
STORED6 = [json.loads(x) for x in lzma.open(ROOT / "data/record_range/stored_5906_main_paths.jsonl.xz", "rt")]
KNOWN = {extend.ident(r) for r in extend.known_routes(5905)}
LENGTH = {20: 5904, 15: 5905, 10: 5906, 5: 5907, 0: 5908}
BANDS = {"pantone": (600, 10**9), "egan": (0, 200), "rec6": (300, 450)}


@functools.lru_cache(maxsize=None)
def words(name):
    """The words of the runs, built again: the record's 91 spellings, or the stored main paths of 5,906 in a band."""
    if name == "record":
        return tuple(extend.known_routes(5905))
    lo, hi = BANDS[name]
    return tuple(r["route"] for r in STORED6 if lo <= r["M"] < hi)


def test_low_m_hill_distinguishes_settle_open_from_sat_dead():
    """The 30 December follow-up's hill subtotal is open after settle, not after SAT."""
    counts = collections.Counter(
        (g["length"], g["sat_result"]) for g in GLUED
        if g["result"] == "open" and 165 <= sum(d for d, _ in parse(g["route"])) <= 205
    )
    assert counts == {
        (5905, "dead"): 8, (5905, "open"): 3, (5905, None): 20,
        (5906, "dead"): 101, (5906, "open"): 141, (5906, None): 508,
        (5907, None): 1875, (5908, None): 1,
    }
    assert sum(counts.values()) == 2657
    assert sum(n for (_, verdict), n in counts.items() if verdict != "dead") == 2548


def test_the_words_are_built_again_from_the_data():
    assert {k: len(words(k)) for k in SUMMARY["words"]} == {k: v["count"] for k, v in SUMMARY["words"].items()}
    assert {k: v["count"] for k, v in SUMMARY["words"].items()} == {"record": 91, "pantone": 35, "egan": 272,
                                                                    "rec6": 465}


def test_every_glued_main_path_lays_with_its_value_and_its_cut():
    runs = SUMMARY["runs"]
    assert {g["run"] for g in GLUED} == set(SUMMARY["run_order"]) == set(runs)
    for g in GLUED:
        r = runs[g["run"]]
        a, b = words(r["words_a"])[g["a"]], words(r["words_b"])[g["b"]]
        rows_b = parse(mirror(b) if g["rb"] else b)
        assert lay(g["route"], 7).score == g["value"] and LENGTH[g["value"]] == g["length"]
        assert g["value"] >= r["least_value"] and (r["most_value"] is None or g["value"] <= r["most_value"])
        assert g["rows"] == len(parse(g["route"])) == g["i"] + len(rows_b) - g["j"]
        assert g["i"] >= SUMMARY["least_rows"] and len(rows_b) - g["j"] >= SUMMARY["least_rows"]
        assert g["i"] < len(parse(a)) or g["j"] > 0
        assert g["known"] == (extend.ident(g["route"]) in KNOWN) and g["result"] in ("works", "open")
    for name in runs:   # each main path once in a run
        ids = [extend.ident(g["route"]) for g in GLUED if g["run"] == name]
        assert len(ids) == len(set(ids)), name


def test_glued_main_paths_come_from_their_two_words():
    for g in GLUED[::97]:
        r = SUMMARY["runs"][g["run"]]
        a, b = words(r["words_a"])[g["a"]], words(r["words_b"])[g["b"]]
        got = {(x["ra"], x["rb"], x["i"], x["j"], x["join"], x["route"])
               for x in G.glue([a], [b], r["joins"], g["value"], r["least_rows"], g["value"])}
        assert (g["ra"], g["rb"], g["i"], g["j"], g["join"], g["route"]) in got, g["route"]


def test_the_counts_agree_with_the_summary():
    for name, r in SUMMARY["runs"].items():
        mine = [g for g in GLUED if g["run"] == name]
        c = collections.Counter()
        for g in mine:
            c[(str(g["length"]), g["result"] + (" (known)" if g["known"] else ""))] += 1
        listed = {(L, k): n for L, v in r["by_length"].items() for k, n in v.items() if not k.startswith("dead")}
        assert dict(c) == listed, name
        assert sum(n for v in r["by_length"].values() for n in v.values()) == r["distinct"] <= r["glued"], name
        s = collections.Counter()
        for g in mine:
            if g["result"] == "open":
                s[(str(g["length"]), ("36 rows or more: " if g["rows"] >= 36 else "under 36 rows: ")
                   + (g["sat_result"] or "not tried"))] += 1
        assert dict(s) == {(L, k): n for L, v in r["open_by_sat"].items() for k, n in v.items()}, name
    # at 5,905 only the known main paths work; nothing works below 5,905 or at 5,907 and 5,908
    for g in GLUED:
        if g["result"] == "works":
            assert g["length"] in (5905, 5906) and (g["length"] == 5906 or g["known"])


def test_every_sat_verdict_is_read_the_same_way():
    names = set(SUMMARY["sat_runs"])
    for g in GLUED:
        res = {x[1] for x in g["sat"]}
        assert {x[0] for x in g["sat"]} <= names and res <= {"dead", "open"}
        assert g["sat_result"] == ("dead" if "dead" in res else "open" if res else None)
        assert not g["sat"] or g["result"] == "open"
    for name, s in SUMMARY["sat_runs"].items():
        assert sum(s["result"].values()) == s["cases"], name


def test_the_working_main_paths_of_5906_are_stored_or_new():
    stored = {extend.ident(r["route"]) for r in STORED6}
    works = {extend.ident(g["route"]) for g in GLUED if g["result"] == "works" and g["length"] == 5906}
    new = {extend.ident(r["route"]) for r in PATHS}
    assert works == (works & stored) | new and not new & stored
    w = SUMMARY["works_5906"]
    assert (w["main_paths"], w["stored"], w["new"]) == (len(works), len(works & stored), len(new))
    assert len(PATHS) == SUMMARY["new_main_paths"]


def test_every_finish_of_the_new_main_paths_is_a_new_string_of_5906():
    used = []
    for r in PATHS:
        assert r["L"] == 5906 and lay(r["route"], 7).score == 10
        assert r["rows"] == len(parse(r["route"])) and r["M"] == sum(d for d, _ in parse(r["route"]))
        for f in r["finishes"]:
            s = N.canon(build_string(r["route"], f["loops"]))
            assert len(s) == 5906 and N.is_superpermutation(s, 7)
            assert "new" in f, "a finish stored elsewhere"
            assert NEW[f["new"]] == s
            used.append(f["new"])
    assert sorted(used) == list(range(len(NEW))) and len(NEW) == SUMMARY["new_strings"] == SUMMARY["finishes"]
    assert sum(SUMMARY["new_by_M"].values()) == len(NEW)
    c = collections.Counter(str(f["apart"]) for r in PATHS for f in r["finishes"])
    assert dict(c) == SUMMARY["apart"]
    c = collections.Counter(str(f["apart_pantone"]) for r in PATHS for f in r["finishes"])
    assert dict(c) == SUMMARY["apart_pantone"]


def test_the_new_strings_are_in_no_other_data_file():
    pat = re.compile("(?<![0-9])[1-7]{5906}(?![0-9])")
    mine = set(NEW)
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and DATA not in p.parents:
            for t in SS.texts(p, DATA):
                for w in set(pat.findall(t)):
                    if len(set(w)) == 7:
                        assert N.canon(w) not in mine, p
