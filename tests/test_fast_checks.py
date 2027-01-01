"""The fast string checks give what their plain definitions give."""
from __future__ import annotations

import itertools
import math
import random
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
for sub in ("region_walk", "region_control"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402

RECORD = next(x.strip() for x in open(ROOT / "data" / "corpus" / "gathered" / "strings_5906.txt") if x.strip())


def plain_canon(t):
    out = []
    for u in (t, t[::-1]):
        m = {}
        out.append("".join(m.setdefault(c, str(len(m) + 1)) for c in u))
    return min(out)


def plain_route(s, n):
    seen, route = set(), []
    for i in range(len(s) - n + 1):
        w = s[i:i + n]
        if len(set(w)) == n and w not in seen:
            seen.add(w)
            route.append(w)
    return route


def strings():
    rng = random.Random(1)
    yield from ((t, n) for t, n in (("1", 1), ("121", 2), ("112", 2), ("123121321", 3), ("12312132", 3), ("abacba", 3)))
    for cut in range(3):
        s = "".join(rng.sample("1234567", 7)) + RECORD
        yield s[cut:], 7
        yield RECORD[:-1 - cut], 7
        yield RECORD.translate(str.maketrans("1234567", "3517264")), 7
    yield RECORD.replace("7", "8"), 7
    for _ in range(200):
        n = rng.randrange(2, 5)
        yield "".join(rng.choice("123456789"[:n]) for _ in range(rng.randrange(n, 6 * math.factorial(n)))), n


def test_the_canonical_form_the_check_and_the_route():
    valid = 0
    for s, n in strings():
        assert N.canon(s) == plain_canon(s)
        route = plain_route(s, n)
        ok = len(route) == math.factorial(n)
        assert N.is_superpermutation(s, n) == ok
        valid += ok
        if ok:
            assert R.route_of(s, n) == route
            t = route[0]
            for p, q in zip(route, route[1:]):
                t += next(q[n - k:] for k in range(1, n + 1) if p[k:] == q[:n - k])
            assert R.string_of(route) == t and R.length_of(route) == len(t)
        else:
            with pytest.raises(AssertionError):
                R.route_of(s, n)
    assert valid > 10
    assert all(N.window_numbers(4)[int(p, 8)] == i for i, p in enumerate(map("".join, itertools.permutations("1234"))))


def test_runs_are_what_the_pattern_finds():
    rng = random.Random(5)
    hits = 0
    for _ in range(20000):
        letters = rng.choice(["12 ", "1278 ", '0123"\n', "12x", "1", "1é"])
        t = "".join(rng.choice(letters) if rng.random() < .5 else "1" for _ in range(rng.randrange(40)))
        lo, n = rng.randrange(1, 8), rng.choice([1, 2, 3, 7])
        hi = lo + rng.randrange(6)
        want = re.findall("(?<![0-9])[1-%d]{%d,%d}(?![0-9])" % (n, lo, hi), t)
        assert SS.Runs(lo, hi, n).findall(t) == want, (t, lo, hi, n)
        hits += len(want)
    assert hits > 1000
    text = f'{RECORD}\n{{"a": "{RECORD}"}} x{RECORD}y {RECORD}8 {RECORD}0\n{RECORD[1:]}\n{RECORD}'
    assert SS.Runs(5906).findall(text) == [RECORD] * 4


def test_names_are_found_as_a_plain_search_finds_them():
    rng = random.Random(3)
    seen = 0
    for _ in range(3000):
        size = rng.choice([4, 6])
        letters = rng.choice(["0123456789abcdef", "12ab", "1a", "ab", "12"])
        names = {"".join(rng.choice(letters) for _ in range(size)) for _ in range(rng.randrange(6))}
        parts = [rng.choice([*names, "1", "a", '"', " ", "\n", "zz", "1234567" * 9, "x" * 40]) for _ in range(rng.randrange(30))]
        raw = "".join(parts).encode(rng.choice(["ascii", "ascii", "utf-32-le"]))
        raw = b"\0" * rng.randrange(3) + raw + b"x" * rng.choice([0, 1, 5000])
        want = {n for n in names if n.encode() in raw or n.encode("utf-32-le") in raw}
        assert SS.names_in(raw, names) == want, (raw, names)
        seen += len(want)
    assert seen > 1000
