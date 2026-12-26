"""The stored samples of issue 143 (data/record_lengths, docs/record_lengths.md): value-20 main paths at the
record's own lengths, record make 59 to 70 rows and wider make 55 to 62 rows; files, counts, verdicts found again."""
from __future__ import annotations

import collections
import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "every_path"))

from superperm.forest import settle  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402
from wider_new import record_make  # noqa: E402

DATA = ROOT / "data" / "record_lengths"
COUNTS = json.loads((DATA / "counts.json").read_text())


def read(make):
    with gzip.open(DATA / COUNTS[make]["file"], "rt") as fh:
        return [json.loads(x) for x in fh]


@pytest.mark.parametrize("make,lo,hi,nparts,size", [("record", 59, 70, 10_000, 4157), ("wider", 55, 62, 100_000, 3132)])
def test_every_main_path_that_passes_in_the_parts_is_stored(make, lo, hi, nparts, size):
    L, c = read(make), COUNTS[make]
    assert len(L) == c["main_paths"] == c["passing"] == size
    assert c["steps"] == sum(p["nodes"] for p in c["parts"])
    passing = {p["part"]: p["passing"] for p in c["parts"]}
    drawn = collections.Counter((d["part"], d["rows"]) for d in L)
    for (part, rows), n in drawn.items():
        assert passing[part][str(rows)] == n
    assert sum(sum(p.values()) for p in passing.values()) == len(L)
    assert all(d["value"] == 20 and d["nparts"] == nparts and lo <= d["rows"] <= hi for d in L)
    assert not any(d["route"] == mirror(d["route"]) for d in L)
    for d in L[::150]:
        assert int(lay(d["route"], 7, 0).score) == 20
        assert record_make(d["route"]) == d["record_make"]


def test_the_two_samples():
    rec, wid = read("record"), read("wider")
    assert len({min(d["route"], mirror(d["route"])) for d in rec}) == 4155
    assert len({min(d["route"], mirror(d["route"])) for d in wid}) == 3132
    assert all(d["record_make"] for d in rec) and sum(d["record_make"] for d in wid) == 200
    assert len(COUNTS["record"]["parts"]) == 20 and len(COUNTS["wider"]["parts"]) == 40


@pytest.mark.parametrize("make", ["record", "wider"])
def test_all_dead_and_found_again(make):
    L = read(make)
    assert {(d["tool"], d["result"]) for d in L} == {("settle", "dead")}
    assert max(d["steps"] for d in L) <= 36
    for d in L[::300]:
        assert settle(d["route"], 7, 0, 1000)[0] == "dead"
