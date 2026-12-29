"""The data of issue 274 (data/pantone_menu): the Pantone side's ends laid anew at 5,906 and 5,907."""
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
DATA = ROOT / "data" / "pantone_menu"
sys.path.insert(0, str(ROOT))
for d in ("between_ends", "sym_chains", "region_walk"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import extend  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from chains import join_codes  # noqa: E402
from superperm.routes import build_string, lay, parse  # noqa: E402

SUMMARY = json.loads((DATA / "pantone_menu_summary.json").read_text())
PATHS = [json.loads(x) for x in lzma.open(DATA / "main_paths.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
STORED6 = [json.loads(x) for x in lzma.open(ROOT / "data/record_range/stored_5906_main_paths.jsonl.xz", "rt")]
GLUE = [json.loads(x) for x in lzma.open(ROOT / "data/glue/main_paths.jsonl.xz", "rt")]
STARTS = [r["route"] for r in STORED6 if r["M"] >= 600] + [r["route"] for r in GLUE if r["M"] >= 600]
VALUE = {5905: 15, 5906: 10, 5907: 5}


def test_the_starts_are_the_stored_and_glued_pantone_side():
    s = SUMMARY["starts"]
    assert len(STARTS) == s["count"] == s["stored"] + s["glue"] == 415 and (s["stored"], s["glue"]) == (35, 380)
    assert len({extend.ident(t) for t in STARTS}) == 415 and all(lay(t, 7).score == 10 for t in STARTS)


def test_the_runs_add_up():
    runs = SUMMARY["runs"]
    assert set(runs) == set(SUMMARY["run_order"])
    for name, r in runs.items():
        st = r["status"]
        assert st["works"] + st["dead"] + st["open"] == r["laid"] and r["working_main_paths"] <= r["distinct"], name
        assert r["length"] == r["start_length"] - r["delta"] // 5, name
        assert not r["open_decided"] or sum(r["open_decided"].values()) == st["open"], name
    # one letter shorter (to 5,905) from every Pantone-side main path of 5,906 and two from those of 5,907:
    # not one main path is laid
    down = [r for r in runs.values() if r["length"] == 5905]
    assert down and all(r["laid"] == 0 for r in down)
    assert SUMMARY["working_5905"] == {"main_paths": 0, "known": 0}
    # the 5,907 ones laid one letter shorter give back the 1,455 of 5,906 and no other
    n6 = SUMMARY["lengths"]["5906"]["working_main_paths"]
    back = [r for r in runs.values() if r["start_length"] == 5907 and r["length"] == 5906]
    assert back and n6 == 1455 and all(r["working_main_paths"] == n6 for r in back)


def test_no_pantone_side_end_lays_one_letter_shorter():
    routes = STARTS + [r["route"] for r in PATHS if r["L"] == 5906]
    assert len(routes) == 1455
    codes = join_codes("all3")
    for L, strip in ((6, 5), (10, 8)):
        count = {"extensions": 0}
        assert not list(extend.candidates(routes, L, 5, codes, strip, count)) and count["extensions"] == 0


@functools.lru_cache(maxsize=None)
def held(name, L):
    """The classes of strings of length L that a data file holds."""
    pat = re.compile("(?<![0-9])[1-7]{%d}(?![0-9])" % L)
    return {N.canon(w) for t in SS.texts(ROOT / name) for w in set(pat.findall(t)) if len(set(w)) == 7}


def test_every_main_path_lays_and_every_finish_is_its_string():
    starts = {extend.ident(t) for t in STARTS}
    stored = {extend.ident(r["route"]) for r in STORED6}
    lengths = {name: r["length"] for name, r in SUMMARY["runs"].items()}
    used = []
    for r in PATHS:
        k = extend.ident(r["route"])
        assert lay(r["route"], 7).score == VALUE[r["L"]] and r["L"] in (5906, 5907)
        assert r["rows"] == len(parse(r["route"])) and r["M"] == sum(d for d, _ in parse(r["route"]))
        assert r["runs"] and all(lengths[x] == r["L"] for x in r["runs"])
        assert r["L"] == 5907 or (k not in starts and k not in stored)
        for f in r["finishes"]:
            s = N.canon(build_string(r["route"], f["loops"]))
            assert len(s) == r["L"]
            if "new" in f:
                assert NEW[f["new"]] == s
                used.append(f["new"])
            else:
                assert s in held(f["stored_in"], r["L"]), f["stored_in"]
    assert sorted(used) == list(range(len(NEW))) == list(range(SUMMARY["new_strings"]))
    assert all(N.is_superpermutation(s, 7) for s in NEW)
    assert len({extend.ident(r["route"]) for r in PATHS if r["L"] == 5906}) == len([r for r in PATHS if r["L"] == 5906])


def test_the_counts_by_length_agree_with_the_summary():
    for L in (5906, 5907):
        s = SUMMARY["lengths"][str(L)]
        ps = [r for r in PATHS if r["L"] == L]
        fs = [f for r in ps for f in r["finishes"] if "new" in f]
        assert (s["new_main_paths"], s["finishes"], s["new_strings"]) == (
            len(ps), sum(len(r["finishes"]) for r in ps), len(fs))
        assert s["working_main_paths"] == s["among_starts"] + len(ps)
        assert dict(collections.Counter(str(len(r["finishes"])) for r in ps)) == s["finishes_per_main_path"]
        assert dict(collections.Counter(str(r["M"]) for r in ps)) == s["main_paths_by_M"]
        assert dict(collections.Counter(str(f["apart"]) for f in fs)) == s["apart"]
        assert dict(collections.Counter(str(f["apart_pantone"]) for f in fs)) == s["apart_pantone"]
        assert sum(s["new_by_M"].values()) == len(fs)
    assert SUMMARY["lengths"]["5906"]["among_starts"] == 415
    assert sum(len(NEW[i]) == 5906 for i in range(len(NEW))) == SUMMARY["lengths"]["5906"]["new_strings"]


def test_the_new_strings_are_in_no_other_data_file():
    mine = set(NEW)
    for L in (5906, 5907):
        pat = re.compile("(?<![0-9])[1-7]{%d}(?![0-9])" % L)
        for p in sorted((ROOT / "data").rglob("*")):
            if p.is_file() and DATA not in p.parents:
                for t in SS.texts(p, DATA):
                    for w in set(pat.findall(t)):
                        if len(set(w)) == 7:
                            assert N.canon(w) not in mine, p
