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
