"""Plans of Pantone's construction at 7, 8 and 9 symbols (experiments/nine_symbols, docs/nine_symbols.md).

The programs are built, run on small tasks, and what they write is checked here again with other code."""
from __future__ import annotations

import itertools
import math
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

if shutil.which("g++") is None:
    pytest.skip("needs g++", allow_module_level=True)

CODE = Path(__file__).resolve().parents[1] / "experiments" / "nine_symbols"
PLANS = CODE / "plans9.txt"
FOUR = "102543,014523"  # generators of the group of the eight-symbol record's plan
NINE = "0423651,3125406"  # and of the simple plans at nine symbols
MIRROR = "3420156r"  # these renamings with the string read backwards leave both plans of the record as they are
BUILT = [("cool", 7), ("cool", 8), ("join", 7), ("join", 8), ("join", 9), ("check", 7), ("check", 8), ("check", 9),
         ("cool", 9), ("sample", 9), ("flood", 9)]


@pytest.fixture(scope="module")
def tool(tmp_path_factory):
    folder = tmp_path_factory.mktemp("nine_symbols")

    def make(job):
        name, n = job
        subprocess.run(["g++", "-O2", "-std=c++17", f"-DSYMBOLS={n}", "-o", str(folder / f"{name}{n}"),
                        str(CODE / f"{name}.cpp")], check=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(make, BUILT))

    def run(name, n, *args, fails=False):
        done = subprocess.run([str(folder / f"{name}{n}"), *map(str, args)], capture_output=True, text=True)
        assert done.returncode == (2 if fails else 0), done.stdout + done.stderr
        return done.stderr if fails else done.stdout
    return run


def whole(s, n):
    return len({w for i in range(len(s) - n + 1) if len(set(w := s[i:i + n])) == n}) == math.factorial(n)


class Plan:
    """A plan read again: for every cyclic order of the letters the order read from the way in, and the cost."""

    def __init__(self, text, n):
        k = n - 2
        loops = [(0, *p) for p in itertools.permutations(range(1, k))]
        assert len(text) == 2 * len(loops)
        self.rows, self.cost, leads_to = {}, 0, {}
        for i, x in enumerate(loops):
            if text[2 * i] == "-":
                continue
            a, b = int(text[2 * i]), int(text[2 * i + 1])
            self.rows[x] = (x[a:] + x[:a], (a + 1 - b) % k)
            self.cost += (a + 1 - b) % k
            y = x[b:] + x[:b]                                       # out of door b: the last two letters change places
            y = (*y[:-2], y[-1], y[-2])
            at = y.index(0)
            leads_to[y[at:] + y[:at]] = y
        self.closed = leads_to == {x: y for x, (y, _) in self.rows.items()}
        self.rings = len(loops) - len(self.rows)
        self.k = k

    def same_under(self, word):
        """Is the plan the same when letter i is called word[i], and read backwards if the word ends with an r?"""
        for y, cost in self.rows.values():
            if word.endswith("r"):                                   # the way out becomes the way in
                out = (1 - cost) % self.k
                y = y[out:] + y[:out]
                y = y[-3::-1] + y[:-3:-1]
            z = tuple(int(word[c]) for c in y)
            at = z.index(0)
            if self.rows.get(z[at:] + z[:at]) != (z, cost):
                return False
        return True

    def closed_walks(self):
        """The rows of every closed walk."""
        left, out = dict(self.rows), []
        while left:
            x, rows = next(iter(left)), set()
            while x in left:
                y, cost = left.pop(x)
                rows.add((y, cost))
                b = (1 - cost) % self.k
                z = y[b:] + y[:b]
                z = (*z[:-2], z[-1], z[-2])
                at = z.index(0)
                x = z[at:] + z[:at]
            out.append(frozenset(rows))
        return out

    def walks(self):
        """Number of rows of every closed walk, longest first."""
        return sorted(map(len, self.closed_walks()), reverse=True)


def lines(file):
    return [line.split() for line in open(file)]


def test_seven_symbols_from_nothing(tool, tmp_path):
    """The best string of this kind at seven symbols, 5,907 letters, comes out of a few seconds from random plans."""
    tool("cool", 7, tmp_path / "plans.txt", "--cycles", 6, "--steps", 1000000, "--hot", 3)
    found = lines(tmp_path / "plans.txt")
    assert len(found) == 6
    for _, q, _, rings, start, text in found:
        p = Plan(text, 7)
        assert p.closed and p.cost == int(q) and p.rings == int(rings) and start == "nothing"
    out = tool("join", 7, tmp_path / "plans.txt", "--save", 23, "--strings", tmp_path / "s")
    totals = [int(x.split()[0]) for x in out.splitlines()]
    assert min(totals) == 23 and "cannot" not in out
    s = (tmp_path / f"s{totals.index(23)}.txt").read_text().strip()
    assert len(s) == 5907 == 5884 + 23 and whole(s, 7)


def test_eight_symbols_from_nothing_with_a_group(tool, tmp_path):
    """The record's plan (Q 64, 4 pieces of walks, 12 rings) from random plans with its own group of four renamings."""
    tool("cool", 8, tmp_path / "plans.txt", "--group", FOUR, "--cycles", 3, "--steps", 60000)
    found = lines(tmp_path / "plans.txt")
    best = [f for f in found if f[1:4] == ["64", "4", "12"]]
    assert best
    for f in found:
        p = Plan(f[5], 8)
        assert p.closed and p.cost == int(f[1]) and all(p.same_under(w) for w in FOUR.split(","))
    assert Plan(best[0][5], 8).walks() == [27] * 4 and not Plan(best[0][5], 8).same_under("123450")
    (tmp_path / "best.txt").write_text(" ".join(best[0]) + "\n")
    out = tool("join", 8, tmp_path / "best.txt", "--save", 88, "--strings", tmp_path / "s")
    assert out.split() == ["88", "64", "24", "16", "0"]
    s = (tmp_path / "s0.txt").read_text().strip()
    assert len(s) == 46173 == 46085 + 88 and whole(s, 8)


def test_nine_symbols_from_nothing(tool, tmp_path):
    """Both plans of the record (Q 386) in two steps: a plan with eighteen symmetries, then only one of them is kept."""
    tool("cool", 9, tmp_path / "simple.txt", "--group", NINE + "," + MIRROR, "--cycles", 6, "--steps", 40000)
    simple = min(lines(tmp_path / "simple.txt"), key=lambda f: float(f[0]))
    assert simple[1:4] == ["396", "72", "0"]
    assert all(Plan(simple[5], 9).same_under(w) for w in (*NINE.split(","), MIRROR))
    (tmp_path / "start.txt").write_text(" ".join(simple) + "\n")
    tool("cool", 9, tmp_path / "plans.txt", "--plans", tmp_path / "start.txt", "--group", MIRROR, "--cycles", 10,
         "--steps", 40000, "--hot", 1.2, "--cold", .45)
    found = lines(tmp_path / "plans.txt")
    assert any(f[1:4] in (["386", "28", "16"], ["386", "22", "22"]) for f in found)
    for f in found:
        p = Plan(f[5], 9)
        assert p.closed and (p.cost, p.rings) == (int(f[1]), int(f[3])) and p.same_under(MIRROR)


@pytest.mark.parametrize("n, args", [
    (7, ["--steps", 50000, "--hot", 6]), (7, ["--steps", 50000, "--hot", 3, "--group", "10324"]),
    (8, ["--steps", 10000, "--hot", 2]), (8, ["--steps", 10000, "--hot", 4, "--group", FOUR]),
    (8, ["--steps", 10000, "--hot", 2, "--group", "123450"]),        # turns two loops round: they stay rings
    (7, ["--steps", 30000, "--hot", 2, "--group", "10234r"]),        # walks that come back along themselves
    (8, ["--steps", 10000, "--hot", 2, "--group", "123450,054321r"]),  # rows that are their own mirror image
    (9, ["--steps", 2000, "--every", 40, "--hot", 2, "--group", NINE + "," + MIRROR]),
    (9, ["--steps", 3000, "--hot", 2, "--joins", 1, "--plans", PLANS])])
def test_two_ways_of_counting_agree(tool, n, args):
    words = tool("check", n, *args).split()
    assert int(words[0]) > 20 and int(words[2]) >= 50                 # exchanges made, plans compared
    if "--joins" in args:
        assert int(words[-7]) >= 4                                   # strings built, each with all permutations


def test_open_strings_are_nearly_always_the_shortest(tool):
    """Against a search that tries all letters, from places that are read from the slices themselves. Without strings in
    which a letter comes back soon six of these would be longer."""
    words = tool("check", 7, "--steps", 4000, "--every", 2000, "--hot", 1, "--joins", 150, "--moves", 300,
                 "--seed", 3).split()
    assert int(words[-7]) == 150 and int(words[-2]) <= 1


def test_cycles_do_not_keep_walks_of_others(tool, tmp_path):
    """Every cycle from nothing freezes the walks of its own random plan only."""
    tool("cool", 7, tmp_path / "plans.txt", "--freeze", 4, "--cycles", 8, "--steps", 1, "--below", 1000000)
    plans = [Plan(f[5], 7) for f in lines(tmp_path / "plans.txt")]
    frozen = [{w for w in p.closed_walks() if len(w) == 4} for p in plans]
    assert len(plans) == 8 and sum(map(bool, frozen)) > 3
    assert not any(a and a <= b for a, b in zip(frozen, frozen[1:]))


def test_plans_without_a_way_on_are_not_lost(tool, tmp_path):
    """In a plan without rings --fill 1 freezes everything: cool writes the plan itself. join has a line for every plan
    with more than 64 pieces too."""
    stored = lines(PLANS)
    line = next(i for i, f in enumerate(stored) if f[0] == "simple396")
    tool("cool", 9, tmp_path / "plans.txt", "--plans", PLANS, "--line", line, "--fill", 1, "--steps", 1000)
    (found,) = lines(tmp_path / "plans.txt")
    assert found[1:] == ["396", "72", "0", str(line), stored[line][5]]
    rows = [x.split() for x in tool("join", 9, PLANS, "--times", 0).splitlines()]
    assert rows == [["-", q, "-", str(n) if (n := int(walks) + int(rings)) <= 64 else ">64", str(i)]
                    for i, (_, q, walks, rings, *_) in enumerate(stored)]


@pytest.mark.parametrize("name, n, args", [
    ("cool", 7, ["OUT"]), ("sample", 9, [PLANS, "OUT"]), ("flood", 9, [PLANS, "OUT"]),
    ("join", 9, [PLANS, "--part", 2, "--of", 8, "--times", 1, "--moves", 1000, "--save", 1000, "--strings", "OUT"])])
def test_results_that_cannot_be_written_stop_the_program(tool, tmp_path, name, n, args):
    out = tmp_path / "missing" / "out"
    assert "cannot write" in tool(name, n, *[out if x == "OUT" else x for x in args], fails=True)


def test_sevenfold_symmetry_gives_the_cheapest_cover(tool, tmp_path):
    """672 loops for 336 letters. The other 48 are the seven-cycles of one group of order 168, no two of them
    neighbours."""
    tool("cool", 9, tmp_path / "plans.txt", "--group", "1234560", "--cycles", 8, "--steps", 100000,
         "--seed", 3)
    found = min(lines(tmp_path / "plans.txt"), key=lambda f: float(f[0]))
    assert found[1:4] == ["336", "4", "48"]
    p = Plan(found[5], 9)
    assert p.closed and (p.cost, p.rings) == (336, 48) and p.same_under("1234560")
    rings = {x for q in itertools.permutations(range(1, 7)) if (x := (0, *q)) not in p.rows}
    for x in rings:
        for i in range(7):                                           # two letters side by side change places
            y = list(x)
            y[i], y[i - 1] = y[i - 1], y[i]
            assert (*y[y.index(0):], *y[:y.index(0)]) not in rings
    cycles = {tuple(x[(x.index(c) + 1) % 7] for c in range(7)) for x in rings}
    some, group = list(cycles)[:4], set(cycles)
    while len(group) < 1000:                                         # products until nothing new comes
        more = {tuple(a[b[c]] for c in range(7)) for a in group for b in some} - group
        if not more:
            break
        group |= more
    assert len(cycles) == 48 and len(group) == 168


def test_a_tie_of_the_nine_symbol_record(tool, tmp_path):
    """The stored plans are what their lines say, and the best one gives 408,689 letters."""
    stored = lines(PLANS)
    for name, q, _, rings, _, text in stored:
        p = Plan(text, 9)
        assert p.closed and (p.cost, p.rings) == (int(q), int(rings)), name
        assert p.walks().count(32) == 9, name                        # the core that they all share
    simple = {f[0]: Plan(f[5], 9) for f in stored if f[0].startswith("simple")}
    assert {name: p.walks() for name, p in simple.items()} == {
        "simple360": [66] * 6 + [32] * 9, "simple396": [66] * 6 + [32] * 9 + [12] * 3}
    for p in simple.values():
        group = [w for w in map("".join, itertools.permutations("0123456")) if p.same_under(w)]
        assert len(group) == 9
    (tmp_path / "best.txt").write_text(" ".join(next(f for f in stored if f[4] == "443")) + "\n")
    out = tool("join", 9, tmp_path / "best.txt", "--times", 12, "--moves", 1000000, "--save", 443,
               "--strings", tmp_path / "s")
    assert out.split()[:4] == ["443", "386", "57", "44"]
    s = (tmp_path / "s0.txt").read_text().strip()
    assert len(s) == 408689 == 408246 + 443 and whole(s, 9)


@pytest.mark.parametrize("name, start, more", [
    ("sample", "other400", ["--hot", 1, "--freeze", 32]),
    ("flood", "other400", ["--sweeps", 1, "--steps", 9, "--cost", 6, "--freeze", 32]),
    ("sample", "best28+16", ["--hot", 1, "--group", MIRROR]),
    ("flood", "best28+16", ["--rise", 16, "--group", MIRROR])])
def test_searches_write_what_they_found(tool, tmp_path, name, start, more):
    line = next(i for i, f in enumerate(lines(PLANS)) if f[0] == start)
    tool(name, 9, PLANS, tmp_path / "out.txt", "--line", line, "--seconds", 6, "--below", 455, "--join-moves", 100000,
         *more)
    found = lines(tmp_path / "out.txt")
    assert found
    for total, _, _, q, _, rings, text in found:
        p = Plan(text, 9)
        assert p.closed and (p.cost, p.rings) == (int(q), int(rings)) and int(total) > int(q)
        assert p.walks().count(32) >= 9 or "--freeze" not in more    # the walks that are frozen stay
        assert p.same_under(MIRROR) or "--group" not in more
