"""Tests of experiments/region_control/region_cover.py (issue 191): the fewest 1-cycles from one string to another."""
from __future__ import annotations

import itertools
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))

# region_cover, not cover: experiments/never_hop/cover.py has that name, and one test run imports both
import region_cover as cover  # noqa: E402
import region  # noqa: E402


def brute(sa: dict, sb: dict) -> int:
    edges = {tuple(sorted((cover.one_cycle(p), cover.one_cycle(q)))) for p, q in sa.items() if sb.get(p) != q}
    nodes = sorted({c for e in edges for c in e})
    for k in range(len(nodes) + 1):
        for sub in itertools.combinations(nodes, k):
            chosen = set(sub)
            if all(a in chosen or b in chosen for a, b in edges):
                return k
    raise AssertionError


def pairs(n: int, count: int, seed: int):
    rng = random.Random(seed)
    strings = [region.greedy(n, rng) for _ in range(count)]
    sym = "123456789"[:n]
    for a, b in itertools.combinations(strings, 2):
        perm = "".join(rng.sample(sym, n))
        oa = cover.relabel(cover.order(a, n), dict(zip(sym, perm)))
        yield "".join(perm[sym.index(c)] for c in a), b, cover.steps(oa), cover.steps(cover.order(b, n))


def test_fewest_agrees_with_trying_every_set():
    checked = 0
    for n, count, seed in ((4, 8, 1), (4, 8, 2), (5, 4, 3)):
        for _, _, sa, sb in pairs(n, count, seed):
            if len({cover.one_cycle(p) for p, q in sa.items() if sb.get(p) != q}) > 14:
                continue
            k = brute(sa, sb)
            assert cover.fewest(sa, sb) == k
            assert cover.fewest(sa, sb, cap=k) == k
            if k:
                assert cover.fewest(sa, sb, cap=k - 1) is None
            got, chosen = cover.fewest(sa, sb, with_set=True)
            assert got == k == len(chosen)
            checked += 1
    assert checked >= 40


def test_a_string_needs_no_region_to_become_itself():
    s = region.greedy(5, random.Random(7))
    st = cover.steps(cover.order(s, 5))
    assert cover.fewest(st, st) == 0


def test_the_cover_frees_enough_for_the_re_solve():
    # freeing the 1-cycles of a smallest cover lets the exact re-solve reach the other string's length
    tried = 0
    for a, b, _, _ in pairs(4, 10, 5):
        for s, t in ((a, b), (b, a)):
            if len(t) >= len(s):
                continue
            k, chosen = cover.fewest(cover.steps(cover.order(s, 4)), cover.steps(cover.order(t, 4)), with_set=True)
            status, new, _ = region.resolve(region.route_of(s, 4), chosen, maxw=4, seconds=60, target=len(t))
            assert status == "improved" and region.length_of(new) <= len(t)
            tried += 1
    assert tried >= 5


def test_near_finds_a_relabelled_reversed_copy():
    rng = random.Random(11)
    t = region.greedy(5, rng)
    sym = "12345"
    m = dict(zip(sym, "31524"))
    q = "".join(m[c] for c in t[::-1])
    got = cover.near(5, [region.greedy(5, rng), t], q)
    assert got["fewest"] == 0 and got["shared"] == got["most_shared"] == got["steps"] == 119
    assert got["target"] == 1 and got["reversed"]


@pytest.mark.skipif(shutil.which("g++") is None, reason="needs g++")
def test_nearest_cpp_agrees_with_near(tmp_path):
    exe = tmp_path / "nearest"
    subprocess.run(["g++", "-O2", "-o", str(exe), str(ROOT / "experiments" / "region_control" / "nearest.cpp")],
                   check=True)
    rng = random.Random(3)
    targets = [region.greedy(4, rng) for _ in range(3)]
    queries = [region.greedy(4, rng) for _ in range(4)]
    (tmp_path / "list.txt").write_text("\n".join(x for t in targets for x in (t, t[::-1])) + "\n")
    (tmp_path / "q.txt").write_text("\n".join(queries) + "\n")
    out = subprocess.run([str(exe), "4", str(tmp_path / "list.txt"), str(tmp_path / "q.txt"), "0"], check=True,
                         capture_output=True, text=True).stdout.split("\n")
    best = [line.split() for line in out if line.startswith("best")]
    assert len(best) == len(queries)
    for qi, q in enumerate(queries):
        assert int(best[qi][3]) == cover.near(4, targets, q)["most_shared"]
    # every pair is listed with threshold 0, and the pair counts agree with a direct count
    listed = [line.split() for line in out if line.startswith("pair") and line.split()[1] == "0"]
    assert len(listed) == 2 * len(targets) * 24
    perms = list(itertools.permutations("1234"))
    lines = [x for t in targets for x in (t, t[::-1])]
    oq = cover.order(queries[0], 4)
    for _, _, li, r, shared in listed[::7]:
        sa = cover.steps(cover.relabel(oq, dict(zip("1234", perms[int(r)]))))
        sb = cover.steps(cover.order(lines[int(li)], 4))
        assert int(shared) == sum(1 for p, q in sa.items() if sb.get(p) == q)


@pytest.mark.skipif(shutil.which("g++") is None, reason="needs g++")
def test_nearest_cpp_refuses_unreadable_or_empty_input(tmp_path):
    exe = tmp_path / "nearest"
    subprocess.run(["g++", "-O2", "-o", str(exe), str(ROOT / "experiments" / "region_control" / "nearest.cpp")],
                   check=True)
    good = tmp_path / "list.txt"
    good.write_text(region.greedy(4, random.Random(1)) + "\n")
    empty = tmp_path / "empty.txt"
    empty.write_text("")
    missing = tmp_path / "missing.txt"
    for args in ((missing, good), (good, missing), (empty, good)):
        run = subprocess.run([str(exe), "4", str(args[0]), str(args[1])], capture_output=True, text=True)
        assert run.returncode == 1 and run.stdout == "" and run.stderr
