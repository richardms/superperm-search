"""The stored main paths of 59 to 66 rows and their verdicts (data/long_paths, docs/long_paths.md)."""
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
NAME = "value20_59_to_66_rows"
BY_ROWS = {59: 56785, 60: 81006, 61: 82677, 62: 105570, 63: 102552, 64: 119677, 65: 108964, 66: 117386}


@pytest.fixture(scope="module")
def stored():
    head = json.loads((DATA / f"counts_{NAME}.json").read_text())
    raw = gzip.open(DATA / f"verdicts_{NAME}.jsonl.gz", "rb").read()
    assert hashlib.sha256(raw).hexdigest() == head["verdicts_sha256"]
    return head, [json.loads(x) for x in raw.decode().splitlines()]


def value(text):
    rows = parse(text)
    return sum(d - 5 for d, _ in rows) - 5 * text.count("[4321]")


def test_counts(stored):
    head, lines = stored
    assert (head["mmax"], head["vmin"], head["tests"]) == (66, 20, 7)
    assert (head["rows_from"], head["rows_to"]) == (59, 66)
    assert {b["rows"]: b["different"] for b in head["by_rows"]} == BY_ROWS
    assert len(lines) == head["main_paths"] == sum(BY_ROWS.values())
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
    assert texts == sorted(texts, key=lambda t: (len(parse(t)), t))
    for r in lines:
        t = r["route"]
        assert set(t) <= set("643[]21")
        assert t.replace("[4321]", "").isdigit() and set(t.replace("[4321]", "")) <= set("643")
        assert len(parse(t)) == r["rows"] and value(t) == r["value"] and r["value"] in (20, 25)
        assert (mirror(t) == t) == r["palindrome"]
        assert mirror(t) >= t


def test_samples_pass_the_first_test_and_are_dead(stored):
    from superperm.forest import settle
    _, lines = stored
    for r in lines[::20011]:
        laid = lay(r["route"], 7, 0)
        assert laid is not None and len(set(laid.cycles)) == len(laid.cycles)
        assert settle(r["route"], 7, 0, 100_000)[0] == "dead"


def test_the_list_is_new(stored):
    """None of these is in the list to 58 rows of docs/every_path.md (they are longer)."""
    _, lines = stored
    assert min(r["rows"] for r in lines) == 59


def test_the_parts_of_the_run(stored):
    """One line for each of the 1,024 parts: what the lister counted and what it wrote (collect.py checks, for
    every part, that the lines agree with the receipt by rows and value)."""
    head, lines = stored
    parts = [json.loads(x) for x in (DATA / "parts_value20_to_66_rows.jsonl").read_text().splitlines()]
    assert [p["part"] for p in parts] == list(range(1024)) == list(range(head["nparts"]))
    assert all(p["lines"] == p["passed"] and len(p["sha256"]) == 64 for p in parts)
    assert sum(p["steps"] for p in parts) == head["steps"] == 72818548327
    assert sum(p["window_steps"] for p in parts) == head["window_steps"]
    # the directed lines of 59 to 66 rows, counted by rows in the receipts, are the "pass" of the counts
    assert sum(b["pass"] for b in head["by_rows"]) <= sum(p["lines"] for p in parts)


def test_a_refused_pack_leaves_the_files_alone(stored, tmp_path):
    """pack.py writes nothing before every check has passed."""
    import subprocess
    head, lines = stored
    pack = [sys.executable, str(ROOT / "experiments" / "long_paths" / "pack.py"), "x", str(tmp_path)]
    mine = [r for r in lines if r["rows"] == 59]
    counts = dict(head, different=head["all_rows_different"])
    (tmp_path / "counts.json").write_text(json.dumps(counts))

    def call(rows):
        text = "".join(json.dumps(r) + "\n" for r in rows)
        (tmp_path / "kept.jsonl").write_text(text)
        (tmp_path / "decided.jsonl").write_text(text)
        files = [str(tmp_path / n) for n in ("decided.jsonl", "kept.jsonl", "counts.json")]
        return subprocess.run(pack + files + ["59", "59"], capture_output=True).returncode

    assert call(mine) == 0
    good = [(tmp_path / n).read_bytes() for n in ("verdicts_x.jsonl.gz", "counts_x.json")]
    assert len(gzip.decompress(good[0]).splitlines()) == len(mine)
    assert call(mine[: len(mine) // 2]) != 0                       # too few main paths for the counts
    assert call(mine + [r for r in lines if r["rows"] == 60][:1]) != 0   # a main path outside the range of rows
    assert [(tmp_path / n).read_bytes() for n in ("verdicts_x.jsonl.gz", "counts_x.json")] == good
    assert sorted(p.name for p in tmp_path.iterdir() if p.name.endswith(".tmp")) == []
