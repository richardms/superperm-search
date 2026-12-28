"""The lister with tests on partial main paths (experiments/long_paths, docs/long_paths.md) against the plain lister."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "every_path"))
sys.path.insert(0, str(ROOT / "experiments" / "long_paths"))

pytest.importorskip("numba")
if shutil.which("g++") is None:
    pytest.skip("needs g++", allow_module_level=True)

import allpaths  # noqa: E402
import tables  # noqa: E402
from superperm.routes import mirror  # noqa: E402

PURE = ("321,4321", "643")
WIDE = ("all3,4321", "6543")


@pytest.fixture(scope="module")
def tool(tmp_path_factory):
    d = tmp_path_factory.mktemp("long_paths")
    exe = d / "longpaths"
    subprocess.run(["g++", "-O2", "-std=c++17", "-o", str(exe), str(ROOT / "experiments" / "long_paths" / "longpaths.cpp")],
                   check=True)
    made = {}

    def run(make, mmax, vmin, name, part=None, env=None):
        if make not in made:
            from powers import join_codes
            t = d / ("t" + str(len(made)))
            tables.write(join_codes(make[0]), [int(c) for c in make[1]], 48, str(t))
            made[make] = t
        t = made[make]
        out = d / name
        cmd = [str(exe), str(t), str(t) + ".inv", str(mmax), str(vmin), str(out)] + ([str(a) for a in part] if part else [])
        subprocess.run(cmd, check=True, env={**os.environ, **(env or {})}, capture_output=True)
        found = {}
        for line in out.read_text().split("\n"):
            if line:
                text, rows, value = line.split()
                assert text not in found
                found[text] = (int(rows), int(value))
        return found, json.loads(Path(str(out) + ".json").read_text())

    return run


def reference(make, mmax, vmin):
    from powers import join_codes
    found, _, nodes = allpaths.grow(mmax, vmin, join_codes(make[0]), [int(c) for c in make[1]])
    return {text: (rows, value) for text, value, rows, good in found if good}, nodes


def reduced(found):
    return {min(t, mirror(t)): v for t, v in found.items()}


def test_plain_mode_is_the_old_lister(tool):
    ref, nodes = reference(PURE, 44, 20)
    got, info = tool(PURE, 44, 20, "plain.txt", env={"TESTS": "0"})
    assert got == ref and len(ref) == 106
    assert info["steps"] == nodes == 158164


@pytest.mark.parametrize("tests", ["1", "2", "4", "3", "7"])
def test_every_test_keeps_the_list(tool, tests):
    ref, nodes = reference(PURE, 46, 20)
    got, info = tool(PURE, 46, 20, f"t{tests}.txt", env={"TESTS": tests})
    assert reduced(got) == reduced(ref)
    assert info["steps"] < nodes
    if not int(tests) & 4:
        assert got == ref                                  # both reading directions unless the direction test is on


def test_direction_keeps_one_of_each_pair(tool):
    ref, _ = reference(PURE, 46, 20)
    got, _ = tool(PURE, 46, 20, "dir.txt")
    assert set(got) <= set(ref)
    for text in ref:
        assert text in got or mirror(text) in got
    assert len(got) < len(ref)


def test_value_15(tool):
    ref, nodes = reference(PURE, 34, 15)
    got, info = tool(PURE, 34, 15, "v15.txt")
    assert reduced(got) == reduced(ref) and len(ref) > 1000
    assert info["steps"] < nodes


def test_wider_make(tool):
    ref, nodes = reference(WIDE, 32, 15)
    assert len(ref) == 677                                 # docs/every_path.md, section 3.4
    got, info = tool(WIDE, 32, 15, "wide.txt")
    assert reduced(got) == reduced(ref)
    assert info["steps"] < nodes


def test_parts_make_the_whole(tool):
    whole, info = tool(PURE, 46, 20, "whole.txt")
    union, steps = {}, 0
    for p in range(3):
        got, i = tool(PURE, 46, 20, f"part{p}.txt", part=(p, 3, 6))
        assert not set(got) & set(union)
        union.update(got)
        steps += i["steps"]
    assert union == whole and steps == info["steps"]


def test_shared_tables_change_nothing(tool, tmp_path):
    whole, info = tool(PURE, 46, 20, "whole2.txt")
    env = {"REACH": str(tmp_path / "reach.bin")}
    first, a = tool(PURE, 46, 20, "shared1.txt", env=env)
    again, b = tool(PURE, 46, 20, "shared2.txt", env=env)
    assert (tmp_path / "reach.bin").exists() and (tmp_path / "reach.bin.window").exists()
    assert first == again == whole
    assert a["steps"] == b["steps"] == info["steps"]
    assert b["window_steps"] < a["window_steps"]            # the second run finds the bounds in the file



def test_reach_cache_is_bound_to_the_make(tool, tmp_path):
    cache = tmp_path / "reach.bin"
    env = {"TESTS": "1", "REACH": str(cache)}
    tool(PURE, 32, 15, "reach_pure.txt", env=env)
    old = cache.read_bytes()
    clean, a = tool(WIDE, 32, 15, "reach_clean.txt", env={"TESTS": "1"})
    got, b = tool(WIDE, 32, 15, "reach_changed.txt", env=env)
    assert got == clean and len(clean) == 677
    assert b["table_steps"] == a["table_steps"] > 0
    assert b["counts"] == a["counts"] and b["listed"] == a["listed"] == 739
    assert cache.read_bytes() != old
    again, c = tool(WIDE, 32, 15, "reach_again.txt", env=env)
    assert again == clean and c["table_steps"] == 0
    # Matching key but incomplete payload is also a cache miss.
    cache.write_bytes(cache.read_bytes()[:-1])
    got, d = tool(WIDE, 32, 15, "reach_truncated.txt", env=env)
    assert got == clean and d["table_steps"] == a["table_steps"]
    # Old unkeyed format: the settings agree, but the make is not authenticated.
    cache.write_bytes(cache.read_bytes()[:12] + bytes(33 * 720))
    got, d = tool(WIDE, 32, 15, "reach_legacy.txt", env=env)
    assert got == clean and d["table_steps"] == a["table_steps"]


def test_window_cache_is_bound_to_join_order(tool, tmp_path):
    cache = tmp_path / "window.bin"
    env = {"TESTS": "2", "WINDOW": str(cache)}
    tool(PURE, 46, 20, "window_pure.txt", env=env)
    swapped = ("4321,321", "643")  # same dimensions, different meaning of the memo indices
    clean, a = tool(swapped, 46, 20, "window_clean.txt", env={"TESTS": "2"})
    got, b = tool(swapped, 46, 20, "window_changed.txt", env=env)
    assert got == clean and b["counts"] == a["counts"]
    assert b["window_steps"] == a["window_steps"] > 0
    again, c = tool(swapped, 46, 20, "window_again.txt", env=env)
    assert again == clean and c["window_steps"] < a["window_steps"]


def test_a_damaged_part_is_refused_and_run_again(tmp_path):
    """The runner and the collector go by the receipt of every part: a part file that is cut short is run again,
    and the collector takes no run in which a file and its receipt disagree."""
    from powers import join_codes
    here = ROOT / "experiments" / "long_paths"
    exe, t, out = tmp_path / "longpaths", tmp_path / "t", tmp_path / "out"
    subprocess.run(["g++", "-O2", "-std=c++17", "-o", str(exe), str(here / "longpaths.cpp")], check=True)
    tables.write(join_codes(PURE[0]), [int(c) for c in PURE[1]], 46, str(t))
    run = [sys.executable, str(here / "run_parts.py"), str(exe), str(t), "46", "20", "3", "8", str(out), "2"]
    collect = [sys.executable, str(here / "collect.py"), str(tmp_path / "kept.jsonl"), str(tmp_path / "counts.json"), "0"]
    parts = [str(out / f"p{n}.txt") for n in range(3)]
    subprocess.run(run, check=True)
    subprocess.run(collect + parts, check=True)
    whole = (tmp_path / "kept.jsonl").read_text()
    counts = json.loads((tmp_path / "counts.json").read_text())
    assert whole.count("\n") == counts["different"] == len(reduced(reference(PURE, 46, 20)[0]))
    full = Path(parts[2]).read_bytes()
    for damaged in (b"", full[:len(full) // 2], full + full.splitlines(True)[0]):
        Path(parts[2]).write_bytes(damaged)
        assert subprocess.run(collect + parts, capture_output=True).returncode != 0
    assert subprocess.run(collect + parts[:2], capture_output=True).returncode != 0        # a part is missing
    Path(parts[2]).write_bytes(full[:len(full) // 2])
    subprocess.run(run, check=True)                                                         # runs part 2 again
    assert Path(parts[2]).read_bytes() == full
    subprocess.run(collect + parts, check=True)
    assert (tmp_path / "kept.jsonl").read_text() == whole
    listed = [json.loads(x) for x in (tmp_path / "counts.json.parts.jsonl").read_text().splitlines()]
    assert [p["part"] for p in listed] == [0, 1, 2] and all(p["lines"] == p["passed"] for p in listed)
