"""Gluing in parts and settling the parts (issue 305): experiments/glue/glue_parts.py and settle_parts.py."""
import json
import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for d in ("glue", "between_ends", "sym_chains"):
    sys.path.insert(0, str(ROOT / "experiments" / d))

import extend  # noqa: E402
import glue as G  # noqa: E402
import glue_parts as GP  # noqa: E402
import settle_parts as SP  # noqa: E402
from superperm.routes import mirror  # noqa: E402

WORDS = extend.known_routes(5905)[:3]


def rows_of(outdir):
    out = []
    for p in GP.part_files(outdir):
        out += [json.loads(x) for x in open(p)]
    return out


def test_parts_keep_each_glued_main_path_once_and_miss_none(tmp_path):
    """One line for each profile (value, 1-cycles in order, allowed pure loops) of the glued main paths, in the first
    part that meets it; every main path of glue.glue is there."""
    GP.run(WORDS, WORDS, 10, 15, 8, 1, str(tmp_path / "p"))
    rows = rows_of(tmp_path / "p")
    summ = [r for r in rows if "summary" in r]
    paths = [r for r in rows if "route" in r]
    assert [s["part"] for s in summ] == list(range(len(WORDS)))
    keys = [GP.profile(r["route"]) for r in paths]
    assert len(keys) == len(set(keys))
    whole = list(G.glue(WORDS, WORDS, "all3", 10, 8, 15))
    assert set(keys) == {GP.profile(r["route"]) for r in whole}
    assert {k[:2] for k in keys} == {(r["value"], extend.ident(r["route"])) for r in whole}
    assert sum(s["new_paths"] for s in summ) == len(paths)
    assert sum(s["new_orders"] for s in summ) == len({k[:2] for k in keys})
    assert sum(s["glued"] for s in summ) == len(whole)
    for r in paths:
        assert WORDS[r["a"]] and r["value"] in (10, 15) and GP.profile(r["route"])[0] == r["value"]
    # each line is the first spelling of its profile met: the part of word a, and no earlier gluing has the profile
    first = {}
    for P in range(len(WORDS)):
        for r in G.glue(WORDS[P:P + 1], WORDS, "all3", 10, 8, 15):
            first.setdefault(GP.profile(r["route"]), r["route"])
    assert {GP.profile(r["route"]): r["route"] for r in paths} == first


def test_the_profile_is_the_same_for_the_mirror_image():
    for r in list(G.glue(WORDS, WORDS, "all3", 10, 8, 15))[:200:7]:
        assert GP.profile(r["route"]) == GP.profile(mirror(r["route"]))
    # the 91 spellings of the 28 known main paths of 5,905: one profile for each main path
    k = {GP.profile(t) for t in extend.known_routes(5905)}
    assert len(k) == len({o for _, o, _ in k}) == 28 and {v for v, _, _ in k} == {15}


def test_a_stopped_run_goes_on_to_the_same_parts(tmp_path):
    GP.run(WORDS, WORDS, 10, 15, 8, 1, str(tmp_path / "p"))
    before = {p: open(p).read() for p in GP.part_files(tmp_path / "p")}
    last = GP.part_files(tmp_path / "p")[-1]
    os.remove(last)
    open(last + ".tmp", "w").write("torn")   # a part cut while it was written is not a part
    GP.run(WORDS, WORDS, 10, 15, 8, 1, str(tmp_path / "p"))
    after = {p: open(p).read() for p in GP.part_files(tmp_path / "p")}
    norm = {p: [json.dumps({k: v for k, v in json.loads(x).items() if k != "seconds"}) for x in t.splitlines()]
            for p, t in before.items()}
    assert norm == {p: [json.dumps({k: v for k, v in json.loads(x).items() if k != "seconds"}) for x in t.splitlines()]
                    for p, t in after.items()}


def test_settle_takes_each_main_path_once_and_goes_on(tmp_path):
    GP.run(WORDS, WORDS, 15, 15, 8, 2, str(tmp_path / "p"))
    out = tmp_path / "settled.jsonl"
    first = SP.run(str(tmp_path / "p"), 100_000, 1, str(out))
    rows = [json.loads(x) for x in open(out)]
    paths = [r for r in rows_of(tmp_path / "p") if "route" in r]
    assert first["settled"] == len(paths) == len(rows)
    assert {r["route"] for r in rows} == {r["route"] for r in paths}
    known = {extend.ident(r) for r in extend.known_routes(5905)}
    for r in rows:
        assert r["result"] in ("works", "dead", "open")
        if r["result"] == "works":
            assert len(r["loops"]) > 0
    assert any(r["result"] == "works" and extend.ident(r["route"]) in known for r in rows)
    again = SP.run(str(tmp_path / "p"), 100_000, 1, str(out))
    assert again["settled"] == 0 and len(open(out).read().splitlines()) == len(rows)
