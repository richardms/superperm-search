"""The data of issue 281 (data/segments): whole segments of the record's main path added, dropped and swapped."""
import collections
import json
import lzma
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
D = DATA / "segments"
sys.path.insert(0, str(ROOT))
for d in ("glue", "region_walk", "never_hop", "gather_corpus", "price_walk", "region_control"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import region_novel as N  # noqa: E402
import stack  # noqa: E402
import stored_strings as SS  # noqa: E402
from superperm.routes import build_string, lay, mirror, parse  # noqa: E402

# experiments/between_ends last: it has a walk.py of its own (tests/test_symbol_reinsert.py imports another by name)
BETWEEN = str(ROOT / "experiments" / "between_ends")
while BETWEEN in sys.path:
    sys.path.remove(BETWEEN)
sys.path.append(BETWEEN)
import extend  # noqa: E402
import other_middles  # noqa: E402

SUMMARY = json.loads((D / "segments_summary.json").read_text())
PIECES = json.loads((D / "pieces.json").read_text())
OTHERS = json.loads((D / "other_middles.json").read_text())["directed"]
BACK = json.loads((D / "other_middles.json").read_text())["backwards"]
GLUED = [json.loads(x) for x in lzma.open(D / "glue_record.jsonl.xz", "rt")]
PATHS = [json.loads(x) for x in lzma.open(D / "main_paths.jsonl.xz", "rt")]
NEW = lzma.open(D / "new_strings.txt.xz", "rt").read().split()
LENGTH = {20: 5904, 15: 5905, 10: 5906, 5: 5907}


def M_of(route):
    return sum(d for d, _ in parse(route))


def test_the_record_has_four_middle_segments_of_three_kinds():
    rec = PIECES["record"]
    A, B, C = rec["pieces"]["A"], rec["pieces"]["B"], rec["pieces"]["C"]
    routes = extend.known_routes(5905)
    assert all(r.count("[4321]") == 5 and r.split("[4321]")[1:-1] in ([A, B, B, C], [C, B, B, A]) for r in routes)
    runs = stack.runs([A, B, C], 6)
    name = {A: "A", B: "B", C: "C"}
    assert {str(k): len(v) for k, v in runs.items()} == rec["runs"]
    assert sorted("".join(name[p] for p in r) for r in runs[4]) == rec["runs_of_four"]
    assert rec["runs"]["5"] == 0


def test_no_five_pieces_of_stored_main_paths_lay():
    st = PIECES["stored_main_paths"]
    routes = [json.loads(x)["route"] for f in st["sources"] for x in lzma.open(ROOT / f, "rt")]
    assert len(routes) == st["main_paths"]
    P = stack.pieces(routes)
    assert P == st["pieces"]
    runs = stack.runs(P, 6)
    assert {str(k): len(v) for k, v in runs.items()} == st["runs"] and st["runs"]["5"] == 0
    assert runs[4] == st["runs_of_four"]


def test_pieces_read_backwards_too():
    mc = PIECES["mirror_closed"]
    P = PIECES["stored_main_paths"]["pieces"]
    Q = sorted(set(P) | {mirror(p) for p in P})
    assert len(Q) == mc["pieces"]
    runs = stack.runs(Q, 6)
    assert {str(k): len(v) for k, v in runs.items()} == mc["runs"] and mc["runs"]["5"] == 0
    assert [r for r in runs[4] if not all(p in P for p in r)] == mc["runs_of_four_not_directed"]


def test_glued_main_paths():
    keys = [(r["value"], extend.ident(r["route"])) for r in GLUED]
    assert len(set(keys)) == len(keys) == SUMMARY["glue"]["keys"]
    known = {extend.ident(r) for r in extend.known_routes(5905)}
    by = collections.defaultdict(collections.Counter)
    for r in GLUED:
        assert lay(r["route"], 7).score == r["value"] and r["length"] == LENGTH[r["value"]]
        assert r["rows"] == len(parse(r["route"])) and r["M"] == M_of(r["route"])
        assert r["known"] == (extend.ident(r["route"]) in known)
        assert (r["sat"] is not None) == (r["result"] == "open" and r["rows"] >= 36)
        k = r["result"] if r["result"] != "open" else ("open, SAT " + r["sat"] if r["sat"] else "open, under 36 rows")
        by[str(r["length"])][k + (" (known)" if r["known"] else "")] += 1
    assert {L: dict(c) for L, c in by.items()} == SUMMARY["glue"]["by_length"]
    assert not any(r["value"] == 20 for r in GLUED)
    assert all(r["result"] == "works" and r["known"] for r in GLUED if r["result"] == "works")


def test_a_sample_of_the_glue_verdicts_again():
    for r in GLUED[::45]:
        got, loops, nodes = extend.settle(r["route"], 7, 0, 100000)
        assert got == r["result"] and int(nodes) == r["nodes"], r["route"]


def test_other_middles():
    fours = PIECES["stored_main_paths"]["runs_of_four"]
    rec = PIECES["record"]["pieces"]
    abbc = [rec["A"], rec["B"], rec["B"], rec["C"]]
    assert sorted([e["mid"] for e in OTHERS] + [abbc]) == sorted(fours)
    for e in OTHERS:
        k = lay(other_middles.core_of(e["mid"]), 7)
        assert (k is not None) == e["lays_in_frame"]
        if k is not None:
            assert k.score == e["core_value"] and len(k.cycles) == e["M_core"]
            assert e["at_5905"]["works"] == 0
    s = SUMMARY["other_middles"]
    assert s["lay_in_frame"] == sum(e["lays_in_frame"] for e in OTHERS) and s["works_5905"] == 0
    fit = [r for r in PIECES["mirror_closed"]["runs_of_four_not_directed"]
           if lay(other_middles.core_of(r), 7) is not None]
    assert sorted(e["mid"] for e in BACK) == sorted(fit)
    for e in BACK:
        k = lay(other_middles.core_of(e["mid"]), 7)
        assert k.score == e["core_value"] and len(k.cycles) == e["M_core"] and e["at_5905"]["works"] == 0
        routes = e["at_5906"].get("working_routes", [])
        assert len(routes) == e["at_5906"]["works"]
        mid = "[4321]".join(e["mid"])
        assert all(lay(r, 7).score == 10 and (mid in r or mid in mirror(r)) for r in routes)


def test_main_paths_finishes_and_new_strings():
    got = set()
    for p in PATHS:
        assert lay(p["route"], 7).score == 15 - 5 * (p["L"] - 5905) and p["M"] == M_of(p["route"])
        for m in p["middles"]:
            mid = "[4321]".join(m)
            assert mid in p["route"] or mid in mirror(p["route"])
        for f in p["finishes"]:
            c = N.canon(build_string(p["route"], f["loops"]))
            assert len(c) == p["L"] and N.is_superpermutation(c, 7)
            if "new" in f:
                assert NEW[f["new"]] == c
                got.add(c)
    assert got == set(NEW) and len(NEW) == SUMMARY["new_strings"]


def test_new_strings_are_in_no_other_data_file():
    mine = set(NEW)
    for p in sorted(DATA.rglob("*")):
        if not p.is_file() or D in p.parents:
            continue
        for t in SS.texts(p, DATA):
            for L in {len(c) for c in mine}:
                for w in set(re.findall("(?<![0-9])[1-7]{%d}(?![0-9])" % L, t)):
                    if len(set(w)) == 7:
                        assert N.canon(w) not in mine, p
