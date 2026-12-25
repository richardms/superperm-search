"""Pieces cut out of the known 5,905 main paths (issue 79)."""
import collections
import hashlib
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("ortools")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "path_pieces"))
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))

import pieces as pp  # noqa: E402
from superperm.corpus import canonical  # noqa: E402
from superperm.routes import build_string, lay, mirror  # noqa: E402

DATA = ROOT / "data" / "path_pieces"
MIDDLE = "666466636666[4321]666646646666[4321]666646646666[4321]666636664666"


def rows():
    return [json.loads(x) for x in open(DATA / "pieces.jsonl")]


def test_pieces_of_one_main_path():
    text = pp.known_routes()[0]
    found = pp.pieces([text])
    assert found and all(v in (10, 15) for v, _ in found.values())
    for piece, (value, n) in list(found.items())[:40]:
        k = lay(piece, 7)
        assert k.score == value and len(k.rows) == n and piece <= mirror(piece)


def test_stored_list():
    rs = rows()
    assert len(rs) == 791 and len({r["route"] for r in rs}) == 791
    tally = collections.Counter((r["value"], r["result"]) for r in rs)
    assert tally == {(15, "dead"): 441, (15, "works"): 36, (15, "open"): 2, (10, "dead"): 61, (10, "open"): 251}
    assert min(r["rows"] for r in rs if r["value"] == 15) == 48
    ten = [r for r in rs if r["value"] == 10]
    assert all(r["route"] != mirror(r["route"]) for r in ten)
    middle = [r["result"] for r in ten if 25 <= len(pp.parse(r["route"])) <= 50]
    assert collections.Counter(middle) == {"dead": 21, "open": 223}
    lengths = [len(pp.parse(r["route"])) for r in ten if r["result"] == "open"]
    assert (min(lengths), max(lengths), lengths.count(54)) == (23, 54, 5)


def test_working_pieces_are_the_known_main_paths():
    known = {x.split()[0] for x in open(ROOT / "data" / "cross_finish" / "strings_5905_reached.txt") if x.strip()}
    for r in rows():
        if r["result"] == "works":
            w = build_string(r["route"], r["loops"], 7, 0)
            assert len(w) == 5905
            assert hashlib.sha256(canonical(w).encode()).hexdigest()[:16] in known


def test_the_two_undecided_pieces_of_value_15_are_dead():
    later = [json.loads(x) for x in open(DATA / "value15_any_finish.jsonl")]
    undecided = {r["route"] for r in rows() if r["value"] == 15 and r["result"] == "open"}
    assert {r["route"] for r in later} == undecided and MIDDLE in undecided
    assert all(r["result"] == "dead" and r["never_hop"] == [] for r in later)


def test_the_middle_has_no_mirror_pair_finish():
    from finish import finish
    assert MIDDLE == mirror(MIDDLE) and lay(MIDDLE, 7).score == 15
    recs = finish(MIDDLE, 200_000, 0, [()])
    assert [r["result"] for r in recs] == ["dead"]


def test_barred_searches_on_the_pieces_of_value_10():
    import gzip
    recs = [json.loads(x) for x in gzip.open(DATA / "value10_barred.jsonl.gz", "rt")]
    undecided = {r["route"] for r in rows() if r["value"] == 10 and r["result"] == "open"}
    by = collections.defaultdict(dict)
    for r in recs:
        symbol, = r["never_hop"]
        assert symbol not in by[r["route"]]
        assert (r["steps"] > 3_000_000) == (r["result"] == "open")
        by[r["route"]][symbol] = r["result"]
    assert set(by) == undecided and all(set(v) == set(range(1, 8)) for v in by.values())
    assert collections.Counter(r["result"] for r in recs) == {"dead": 1036, "open": 721}
    assert sum(set(v.values()) == {"dead"} for v in by.values()) == 45
    # one quick case again: a bar that dies at once
    from whole import whole
    route = "66646646666[4321]6666366646666"
    assert by[route][1] == "dead" and whole(route, (0,), 1000, 0)["result"] == "dead"
