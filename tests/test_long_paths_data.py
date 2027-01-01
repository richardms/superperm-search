"""The stored main paths of 59 to 72 rows and their verdicts (data/long_paths, docs/long_paths.md)."""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pytest.importorskip("numba")

from superperm.routes import lay, mirror, parse  # noqa: E402

DATA = ROOT / "data" / "long_paths"
# name -> (rows up to, parts, steps of the run, main paths by rows)
RUNS = {
    "value20_59_to_66_rows": (66, 1024, 72818548327,
                              {59: 56785, 60: 81006, 61: 82677, 62: 105570, 63: 102552, 64: 119677, 65: 108964, 66: 117386}),
    "value20_67_to_70_rows": (70, 16384, 702182965248, {67: 99882, 68: 98927, 69: 79468, 70: 71690}),
    "value20_71_to_72_rows": (72, 32768, 2083360729885, {71: 54543, 72: 45482}),
}


@pytest.fixture(scope="module", params=sorted(RUNS))
def stored(request):
    name = request.param
    head = json.loads((DATA / f"counts_{name}.json").read_text())
    raw = gzip.open(DATA / f"verdicts_{name}.jsonl.gz", "rb").read()
    assert hashlib.sha256(raw).hexdigest() == head["verdicts_sha256"]
    head["name"] = name
    return head, [json.loads(x) for x in raw.decode().splitlines()]


def value(text, rows):
    return sum(d - 5 for d, _ in rows) - 5 * text.count("[4321]")


def test_counts(stored):
    head, lines = stored
    mmax, nparts, steps, by_rows = RUNS[head["name"]]
    assert (head["mmax"], head["vmin"], head["tests"], head["nparts"], head["steps"]) == (mmax, 20, 7, nparts, steps)
    assert (head["rows_from"], head["rows_to"]) == (min(by_rows), max(by_rows))
    assert {b["rows"]: b["different"] for b in head["by_rows"]} == by_rows
    assert len(lines) == head["main_paths"] == sum(by_rows.values())
    for b in head["by_rows"]:
        mine = [r for r in lines if r["rows"] == b["rows"]]
        assert len(mine) == b["different"] and sum(r["palindrome"] for r in mine) == b["palindromes"]
        assert sum(r["value"] == 25 for r in mine) == b["value_25"]
        # a main path that is not its own mirror image is listed in one or in both directions
        assert b["different"] <= b["pass"] <= 2 * b["different"] - b["palindromes"]


def test_every_main_path_is_dead(stored):
    head, lines = stored
    assert {r["result"] for r in lines} == {"dead"} and head["results"] == {"dead": len(lines)}
    assert {r["tool"] for r in lines} == {"settle"}
    assert max(r["steps"] for r in lines) == head["most_steps"] <= 1000


def test_lines_are_main_paths_of_the_make(stored):
    _, lines = stored
    texts = [r["route"] for r in lines]
    assert len(set(texts)) == len(texts)
    order = [(r["rows"], r["route"]) for r in lines]      # the number of rows is checked below
    assert order == sorted(order)
    for r in lines:
        t = r["route"]
        back, rows = mirror(t), parse(t)
        assert set(t) <= set("643[]21")
        assert t.replace("[4321]", "").isdigit() and set(t.replace("[4321]", "")) <= set("643")
        assert len(rows) == r["rows"] and value(t, rows) == r["value"] and r["value"] in (20, 25)
        assert (back == t) == r["palindrome"]
        assert back >= t


def test_samples_pass_the_first_test_and_are_dead(stored):
    from superperm.forest import settle
    _, lines = stored
    for r in lines[::20011]:
        laid = lay(r["route"], 7, 0)
        assert laid is not None and len(set(laid.cycles)) == len(laid.cycles)
        assert settle(r["route"], 7, 0, 100_000)[0] == "dead"


def test_the_two_lists_are_apart():
    """59 to 66, 67 to 70 and 71 to 72 rows: no main path twice, and together 1,224,609."""
    seen = set()
    for name in RUNS:
        with gzip.open(DATA / f"verdicts_{name}.jsonl.gz", "rt") as fh:
            for x in fh:
                r = json.loads(x)
                assert r["route"] not in seen and min(RUNS[name][3]) <= r["rows"] <= max(RUNS[name][3])
                seen.add(r["route"])
    assert len(seen) == 774617 + 349967 + 100025


def test_the_parts_of_the_run(stored):
    """One line for each part of the run: what the lister counted and what it wrote (collect.py checks, for
    every part, that the lines agree with the receipt by rows and value)."""
    head, lines = stored
    parts = [json.loads(x) for x in (DATA / f"parts_value20_to_{head['mmax']}_rows.jsonl").read_text().splitlines()]
    assert [p["part"] for p in parts] == list(range(head["nparts"]))
    assert all(p["lines"] == p["passed"] and len(p["sha256"]) == 64 for p in parts)
    assert sum(p["steps"] for p in parts) == head["steps"]
    assert sum(p["window_steps"] for p in parts) == head["window_steps"]
    # the directed lines of 59 to 66 rows, counted by rows in the receipts, are the "pass" of the counts
    assert sum(b["pass"] for b in head["by_rows"]) <= sum(p["lines"] for p in parts)


def test_a_refused_pack_leaves_the_files_alone(stored, tmp_path):
    """pack.py writes nothing before every check has passed."""
    import subprocess
    head, lines = stored
    pack = [sys.executable, str(ROOT / "experiments" / "long_paths" / "pack.py"), "x", str(tmp_path)]
    lo = head["rows_from"]
    mine = [r for r in lines if r["rows"] == lo]
    counts = dict(head, different=head["all_rows_different"])
    (tmp_path / "counts.json").write_text(json.dumps(counts))

    def call(rows):
        text = "".join(json.dumps(r) + "\n" for r in rows)
        (tmp_path / "kept.jsonl").write_text(text)
        (tmp_path / "decided.jsonl").write_text(text)
        files = [str(tmp_path / n) for n in ("decided.jsonl", "kept.jsonl", "counts.json")]
        return subprocess.run(pack + files + [str(lo), str(lo)], capture_output=True).returncode

    assert call(mine) == 0
    good = [(tmp_path / n).read_bytes() for n in ("verdicts_x.jsonl.gz", "counts_x.json")]
    assert len(gzip.decompress(good[0]).splitlines()) == len(mine)
    assert call(mine[: len(mine) // 2]) != 0                       # too few main paths for the counts
    assert call(mine + [r for r in lines if r["rows"] == lo + 1][:1]) != 0   # a main path outside the range of rows
    assert [(tmp_path / n).read_bytes() for n in ("verdicts_x.jsonl.gz", "counts_x.json")] == good
    assert sorted(p.name for p in tmp_path.iterdir() if p.name.endswith(".tmp")) == []


def test_the_run_to_68_rows_agrees_with_the_run_to_70_rows():
    """Two runs with different parts: the same main paths pass at every number of rows up to 68."""
    a = json.loads((DATA / "run_value20_to_68_rows.json").read_text())
    parts = [json.loads(x) for x in (DATA / "parts_value20_to_68_rows.jsonl").read_text().splitlines()]
    assert (a["mmax"], a["nparts"], a["steps"]) == (68, 4096, 229703553550)
    assert [p["part"] for p in parts] == list(range(4096)) and sum(p["steps"] for p in parts) == a["steps"]
    by = {b["rows"]: b for b in a["by_rows"]}
    for name, (_, _, _, by_rows) in RUNS.items():
        for rows, different in by_rows.items():
            if rows <= 68:
                assert by[rows]["different"] == different
    assert sum(b["different"] for b in a["by_rows"]) == a["different"] == 1137496
