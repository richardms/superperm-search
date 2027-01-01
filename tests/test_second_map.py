"""Cheap independent checks on the second-family evidence. No native build or cloud."""
from itertools import permutations
from pathlib import Path
import hashlib
import importlib.util
import json
import re

import pytest


ROOT = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_second_controls_and_bound():
    seeds = (ROOT / "second_seeds.txt").read_text().splitlines()
    assert len(seeds) == len(set(seeds)) == 250
    counts = []
    for route in seeds:
        rows = re.findall(r"([1-6])(?:\[([1-4]+)\])?", route)
        assert "".join(d + ("[" + j + "]" if j else "") for d, j in rows) == route
        count = sum(int(d) for d, _ in rows)
        assert count - 5 * (len(rows) + sum(len(j) == 4 for _, j in rows)) == 23
        counts.append(count)
    assert min(counts) == 503 and (721 - min(counts) - 3) // 5 == 43
    v = load("second_check")
    v.verify("".join(map("".join, permutations("1234567"))), 35280)
    with pytest.raises(ValueError):
        v.verify("1234567" * 800, 5904)


def test_second_chain_receipts():
    data = json.loads((ROOT / "second_chains43.json").read_bytes())
    lines = data["lines"]
    assert (data["first"], data["size"], data["rows"], len(lines)) == (0, 250, 43, 250)
    assert hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest() == data["sha256"]
    for row in lines:
        visits, capped, threes, others, nodes, peak, long_sites, *hist = row.split()
        assert int(visits) <= data["cap"] and int(nodes) > 0
        assert (capped, threes, others, long_sites) == ("0", "14", "142", "0")
        assert hist == ["3,68,2", "3,73,4", "3,78,86", "3,88,4", "4,54,40", "4,64,6", "5,30,14"]


def test_second_paired_trials():
    data = json.loads((ROOT / "second_results.json").read_bytes())
    evidence = load("second_evidence")
    assert evidence.summarize(data["trials"]) == data["summary"]
    assert len(data["trials"]) == 150
    assert sum(r["edits"] for r in data["summary"].values()) == 70000000
    assert not any(r["caps"] for r in data["summary"].values())
    for i in range(0, len(data["trials"]), 2):
        a, b = data["trials"][i:i+2]
        assert a["plan"][0] + 1 == b["plan"][0]
        assert a["plan"][1:] == b["plan"][1:]
        assert len(bytes.fromhex(a["sha256"])) == len(bytes.fromhex(b["sha256"])) == 32


def test_reserved_pairs_and_chain_rechecks():
    data = json.loads((ROOT / "second_reserved.json").read_bytes())
    next_path = 0
    for first, size, sha in data["blocks"]:
        assert first == next_path and len(bytes.fromhex(sha)) == 32
        next_path += size
    rows = data["rows"]
    assert next_path == 250 and len(rows) == 1000
    for k, row in enumerate(rows):
        i, t, guard, seed, draws, choices, visits, fit, offered, checked, deep = row[:11]
        assert (i, t, guard) == (k // 4, 1 if k % 4 < 2 else 3, k % 2)
        assert seed == 171000 + 10*i + t and draws == 30000
        assert choices == (14 if t == 1 else 24)
        assert draws >= visits >= fit >= checked >= deep >= 0
        assert visits >= offered >= checked > 0
        assert len(set(row[14:])) == len(row[14:]) == t
        if guard:
            assert row[14:] == rows[k-1][14:]
    for k, expected in enumerate(((78131,2357,15), (120262,5383,15),
                                  (93031,8584,25), (116824,10522,25))):
        group = rows[k::4]
        assert (sum(x[9] for x in group), sum(x[10] for x in group),
                min(x[11] for x in group)) == expected
    extra = data["extra"]
    lines = [x[2] for x in extra["checks"]]
    assert len(lines) == 562
    assert hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest() == extra["lines_sha256"]
    for i, (t, residual, line) in enumerate(extra["checks"]):
        visits, capped, whole, others, nodes, peak, longer, *hist = line.split()
        assert capped == longer == "0" and 0 < int(visits) <= 30000000
        assert int(nodes) > 0 and residual > 0
        if i < 309:
            assert t == 1 and others == "0" and hist == ["5,30," + whole]
        else:
            assert t == 3 and whole == "14" and others == "142"
            assert hist == ["3,68,2", "3,73,4", "3,78,86", "3,88,4", "4,54,40", "4,64,6", "5,30,14"]
