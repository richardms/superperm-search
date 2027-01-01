"""The second family's gap test: the exact check on known cases, and the stored results against the note."""
import gzip
import importlib.util
import json
from pathlib import Path

import pytest

pytest.importorskip("pysat")
pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/route_net_second"


def load(name):
    spec = importlib.util.spec_from_file_location("second_" + name, ROOT / f"experiments/route_net_second/{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def share(name, method, level=None):
    with gzip.open(DATA / f"{name}.jsonl.gz", "rt") as f:
        r = [x for x in map(json.loads, f) if (x["level"] < 5 if level is None else x["level"] == level)]
    return len(r), round(100 * sum("works" in x["methods"][method]["verdicts"] for x in r) / len(r))


def test_note():
    assert [share("second", m) for m in ("random", "habit", "net0", "net1", "habit_8192")] == [(200, 40), (200, 68), (200, 88), (200, 84), (200, 98)]
    assert [share("second_long", m, 5) for m in ("habit", "net0", "net1", "habit_4096")] == [(80, 2), (80, 39), (80, 40), (80, 15)]
    assert [share("old", m) for m in ("habit", "net0", "net1", "habit_8192")] == [(73, 58), (73, 89), (73, 89), (73, 78)]
    assert [share("old_long", m, 5) for m in ("habit", "net0", "net1", "habit_4096")] == [(40, 0), (40, 22), (40, 38), (40, 5)]


def test_finish_and_reading():
    finish, family = load("finish"), load("family")
    paths = [x["route"] for x in json.load(open(DATA / "main_paths.json"))]
    assert len(paths) == 250
    r = finish.finish(paths[0], 2, 1, 60, every=True)
    assert r["result"] == "works" and len(r["answers"]) == 20
    assert all(len(a["string"]) == 5905 for a in r["answers"])
    for a in r["answers"]:
        assert paths[0] in {min(t, family.R.mirror(t)) for t in family.readings(a["string"])}
    assert finish.finish(paths[0], 3, 0, 60)["result"] == "dead"


def test_dead_fill():
    finish = load("finish")
    with gzip.open(DATA / "second.jsonl.gz", "rt") as f:
        dead = next(t for x in map(json.loads, f) for m in x["methods"].values() for t, v in zip(m["fills"], m["verdicts"]) if v == "dead")
    assert finish.finish(dead, 2, 1, 60)["result"] == "dead"


def test_refill():
    with gzip.open(DATA / "refill.jsonl.gz", "rt") as f:
        rows = [x for x in map(json.loads, f) if x["goal"] == 20]
    assert len(rows) == 104
    got = {m: [x["methods"][m] for x in rows] for m in ("net", "habit_4096")}
    assert {m: (sum(x["passed"] for x in q), sum(x["passed"] > 0 for x in q), sum(len(x["checked"]) for x in q)) for m, q in got.items()} == {"net": (42, 10, 42), "habit_4096": (232, 21, 192)}
    assert {c["verdict"] for q in got.values() for x in q for c in x["checked"].values()} == {"dead"}
