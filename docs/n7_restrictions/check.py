"""Check the tables, including the 23 December 2026 group-37 completion, and reproduce the small local searches.

Use Python 3.10+ with assertions enabled. Optional C++ replays are
documented in README.md. These tests do not establish the global minimum.
"""
import argparse
import csv
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations, permutations
from pathlib import Path

if __package__:
    from .check_peak_jobs import check_peak_jobs
else:
    from check_peak_jobs import check_peak_jobs

HERE = Path(__file__).resolve().parent
START = "1234567"
LETTERS = ["".join(p) for p in permutations(START)]
if not __debug__:
    raise RuntimeError("Run with assertions enabled")


def table(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def check_tables():
    profiles = table("mixed_profiles.csv")
    options = table("mixed_options.csv")
    fields = ("stage", "r", "x", "J", "G", "required_t_plus_g")

    def key(row):
        return tuple(int(row[name]) for name in fields)

    assert len(profiles) == len(set(map(key, profiles))) == 601
    assert len(options) == len({tuple(o.values()) for o in options}) == 755
    counts = Counter(map(key, options))
    assert len(counts) == 173 and set(counts) <= set(map(key, profiles))
    checkpoints = [601, 363, 227, 217, 207, 199, 191, 185, 179, 173]
    losses = Counter()
    for row in profiles:
        stage, r, x, J, G, T = p = key(row)
        assert stage in (6, 7, 8) and x == 8 - stage
        assert 8 * G == 3 * J + r - 21 * x and T == 99 - r - G
        assert G >= x  # derive g <= 2 with replay_rings.cpp
        assert int(row["open_options"]) == counts[p]
        lost = row["first_absent_at_profile_count"]
        if counts[p]:
            assert row["status"] == "open" and not lost
        else:
            assert row["status"] == "excluded" and int(lost) in checkpoints[1:]
            losses[int(lost)] += 1
    for old, new in zip(checkpoints, checkpoints[1:]):
        assert losses[new] == old - new

    by_profile = defaultdict(set)
    split = Counter()
    for row in options:
        stage, r, x, _, G, T = p = key(row)
        t, y, B, g, h = (int(row[k]) for k in (
            "companion_rows", "companion_excess", "pure_loops",
            "companion_score", "companion_holes"))
        assert stage in (7, 8) and y in (0, 1) and B >= 0
        assert r + t + B + x + y == 97 and t + g == T
        assert 0 <= h <= 5 * t and 2 * t - 3 * h - 15 * y == g
        assert ((t, h, y, g) == (10, 6, 0, 2) or
                (g <= 0 and 5 * t - 8 * h - 33 * y <= -1))
        marks, rem = divmod(G + 16 * r + 15 * x, 3)
        assert rem == 0 and r <= marks <= 6 * r
        assert marks + 6 * t - h + 210 + 6 * B == 720 + 8 + B
        if stage == 7:
            assert r >= 74 and G <= 4 and y == 0
        if y:
            assert (r <= 34 or r >= 80) and (t in {4, 5, 13, 15, 16} or t >= 62)
            assert G != 8
        by_profile[p].add(y)
        split[stage, y] += 1
    assert split == {(7, 0): 9, (8, 0): 653, (8, 1): 93}
    kinds = Counter(tuple(sorted(v)) for k, v in by_profile.items() if k[0] == 8)
    assert kinds == {(0,): 129, (0, 1): 34, (1,): 3}
    forced = {(int(o["r"]), int(o["G"]), int(o["companion_rows"]),
               int(o["pure_loops"])) for o in options if by_profile[key(o)] == {1}}
    assert forced == {(82, 11, 13, 1), (83, 10, 13, 0), (92, 10, 4, 0)}
    stage8 = [key(p) for p in profiles if p["stage"] == "8" and p["G"] == "8"]
    assert len(stage8) == 12 and sum(counts[k] for k in stage8) == 40
    assert {k[1] for k in stage8 if not counts[k]} == {85, 88, 94}
    for stage, r, x, J, G, T in counts:
        if stage == 7:
            positions = [a for a in range(1, r) if ceiling(a) + ceiling(r - a) >= G + 15]
            assert min(positions) == (3 if G >= 3 else 2)
    assert {r for stage, r, _, _, G, _ in counts if stage == 7 and G == 4} == {74, 83, 95}
    print("Mixed (21 December): 173 profiles, 755 options, 3 profiles requiring a four on the companion")

    rows = table("all_complete.csv")
    opened, groups, seen = set(), set(), set()
    for row in rows:
        L, u, X, B, r, J = (int(row[k]) for k in
                            ("length", "complete_pieces", "X", "B", "r", "J"))
        d = 5904 - L
        assert d in (0, 1) and u == 8 - d
        assert r == 140 - d - 6 * u - X - B
        assert J == -260 + 43 * d + 26 * u + 10 * X + 3 * B
        case = L, X, B
        assert case not in seen
        seen.add(case)
        if row["status"] == "open":
            assert not row["completed_group"] and not row["leads"]
            assert row["open_exceptional_shifts"] == (
                "none" if X == 0 else "4" if X == 1 else "4+4" if B >= 2 else "5 or 4+4")
            opened.add(case)
        else:
            assert row["status"] == "excluded" and row["leads"] == "0"
            assert row["completed_group"] and int(row["exact_endings"]) >= 0
            assert row["exclusion_basis"] in ("score", "completed search")
            groups.add(row["completed_group"])
    # Reconstruct the historical queue. The frontier replay separately
    # checks cases outside it without assuming either score bound.
    scheduled = set()
    for d, budget in ((0, 35), (1, 38)):
        for X in range(budget // 6 + 1):
            for B in range(budget - 6 * X + 1):
                r = 92 + 5 * d - X - B
                m = 488 + 29 * d - 5 * B
                J = 8 * m - 43 * r - 33 * X
                G = 3 * m - 16 * r - 15 * X
                if J <= 43 and (X == 0 or G <= 20):
                    scheduled.add((5904 - d, X, B))
    assert seen == scheduled
    assert opened == ({(5903, X, B) for X in (0, 1) for B in range(3)} |
                      {(5904, X, B) for X, n in enumerate((9, 6, 4)) for B in range(n)})
    assert len(groups) == 48
    receipts = table("group_results.csv")
    assert len(receipts) == 48 and {s["completed_group"] for s in receipts} == groups
    passing = Counter()
    for s in receipts:
        cases = [a for a in rows if a["completed_group"] == s["completed_group"]]
        u = int(cases[0]["complete_pieces"])
        assert len(cases) == int(s["triples"])
        assert {a["group_max_union"] for a in cases} == {s["group_max_union"]}
        endings = sum(int(a["exact_endings"]) for a in cases)
        assert endings == int(s["exact_endings"]) <= int(s["retained_prefixes"])
        passes = int(s["union_passes"])
        assert (int(s["group_max_union"]) >= 29 * u) == (passes > 0)
        assert 0 == int(s["leads"]) <= passes <= endings
        if passes:
            assert u == 8
            passing.update(groups=1, triples=len(cases), endings=passes)
    assert passing == {"groups": 12, "triples": 54, "endings": 6254}

    extra = table("boundary_cases.csv")
    boundary = {(int(a["length"]), int(a["X"]), int(a["B"])) for a in extra}
    assert len(extra) == len(boundary) == 7 and seen.isdisjoint(boundary)
    assert {b for L, x, b in seen | boundary if L == 5904 and x == 6} == {0, 1, 2}
    for x, top in enumerate((31, 27, 24, 18, 12, 6, 2)):
        assert {b for L, y, b in seen | boundary if L == 5904 and y == x} == set(range(top + 1))
    assert all(int(a["paths"]) > 0 and 0 <= int(a["max_union"]) < 232 for a in extra)
    assert sum(int(a["paths"]) for a in extra) == 48
    print("All complete: 205 excluded in the queue, 7 outside it, 25 open across both lengths")


def check_replay(executable):
    """Check both boundaries and replay two whole groups including the supplier test."""
    import subprocess
    exe = str(Path(executable).resolve())
    header, *lines, done = subprocess.check_output([exe, "--frontier"], text=True).splitlines()
    assert header == "length X B paths max_union" and done == "Both schedule boundaries verified."
    assert [line.split() for line in lines] == [list(r.values()) for r in table("boundary_cases.csv")]
    print(done)
    for x, lo, hi, raw_counts in [(1, 25, 27, [60, 14, 2]), (2, 21, 23, [30, 18, 2])]:
        group = f"5904-u8-X{x}-B{lo}-{hi}"
        cases = {int(r["B"]): int(r["exact_endings"]) for r in table("all_complete.csv")
                 if r["completed_group"] == group}
        receipt, = (r for r in table("group_results.csv") if r["completed_group"] == group)
        for raw in (False, True):
            cmd = [exe, "5904", str(x), str(lo), str(hi)] + (["--raw"] if raw else [])
            *counts, tail = subprocess.check_output(cmd, text=True).splitlines()
            result = {int(b[2:]): int(n) for b, _, n in map(str.split, counts)}
            parts = tail.split()
            assert parts[0] == ("raw" if raw else "retained")
            summary = dict(zip(parts[1::2], map(int, parts[2::2])))
            assert result == (dict(enumerate(raw_counts, lo)) if raw else cases)
            assert summary["endings"] == sum(result.values())
            assert summary["max_union"] == int(receipt["group_max_union"])
            assert summary["leads"] == 0
            if raw:
                assert summary["union_passes"] == (8 if x == 1 else 0)
            else:
                assert summary["union_passes"] == int(receipt["union_passes"])
                assert summary["prefixes"] == int(receipt["retained_prefixes"])
                assert summary["checksum"] == int(receipt["endpoint_checksum"])
            print(group, tail)


def canon(p):
    i = p.index(min(p))
    return p[i:] + p[:i]


@lru_cache(None)
def row_from(p):
    out = []
    for _ in range(6):
        out.append((p, canon(p)))
        p = p[0] + p[2:] + p[1]
    return tuple(out)


def jump(p, code):
    s = p[len(code):] + "".join(p[int(i) - 1] for i in code)
    return s[-1] + s[:-1]


CODES = {w: ["".join(q) for q in permutations(START[:w])
             if "".join(q) != START[:w]] for w in (3, 4)}


@lru_cache(None)
def moves(p, w):
    return [(c, jump(p, c)) for c in CODES[w]]


def closed(t):
    # Both target companions have uncharged score 8. Rotate at a
    # minimum of t * (running score) - 8 * (number of rows read).
    found = set()

    def extend(p, i, score, seen, word, codes, used_four):
        for k, (last, cls) in enumerate(row_from(p), 1):
            if cls in seen:
                break
            seen = seen | {cls}
            u = score + 3 * k - 16
            if t * u < 8 * i or u + 2 * (t - i) < 8:
                continue
            if i == t and u != 8:
                continue
            for width in ((3,) if used_four else (3, 4)):
                has_four = used_four or width == 4
                for code, nxt in moves(last, width):
                    if i == t:
                        if has_four and nxt == START:
                            w, c = word + str(k), codes + (code,)
                            j = next(j for j, a in enumerate(c, 1) if len(a) == 4)
                            found.add((w[j:] + w[:j], c[j:] + c[:j]))
                    elif canon(nxt) not in seen:
                        extend(nxt, i + 1, u, seen, word + str(k), codes + (code,), has_four)

    extend(START, 1, 0, set(), "", (), False)
    return found


def supports(size):
    out = defaultdict(set)
    for p in LETTERS:
        if p[0] == "1":
            for subset in combinations(p, size):
                out[canon("".join(subset))].add(p)
    return out


def check_gaps():
    word, codes = "6646664666466", ("321",) * 12 + ("4231",)
    assert closed(13) == {(word, codes)}
    assert closed(4) == {("6666", ("321",) * 3 + ("3421",))}
    C, gaps, p = set(), set(), START
    for n, code in zip(map(int, word), codes):
        row = row_from(p)
        C.update(c for _, c in row[:n])
        gaps.update(c for _, c in row[n:])
        p = jump(row[n - 1][0], code)
    assert p == START and len(C) == 72 and len(gaps) == 6 and C.isdisjoint(gaps)
    full, loops = supports(5), supports(6)
    assert len(full) == 504 and len(loops) == 840
    eligible = {k: s for k, s in full.items() if len(s & C) <= 1}
    assert len(eligible) == 250
    assert {x: sorted(k for k, s in eligible.items() if x in s) for x in gaps} == {
        "1263745": [], "1526374": [], "1347526": ["13476"],
        "1374562": ["13762"], "1475263": ["14763"], "1745623": ["17623"]}
    for a, b in [("13476", "13762"), ("14763", "17623")]:
        assert len(full[a] & full[b]) == 6
    assert max(len(s & gaps) for s in loops.values() if len(s & C) <= 1) == 1
    print("Unique companion words and six-gap restrictions verified")
    return C, gaps


def check_witnesses():
    # Isolated ordinary readings. Closure alone says nothing about placement.
    for word, score, ring in [
        ("4666466646664666", 8, True),
        ("266646664666466466646664666", 6, True),
        ("466466646664664666466646646664666", 12, True),
        ("66664666466646646666", 16, False),  # issue #5
        ("66664666466646646664666466466626664664666466646666", 22, False),
    ]:
        p, seen = START, set()
        for k in map(int, word):
            row = row_from(p)
            for last, cls in row[:k]:
                assert cls not in seen
                seen.add(cls)
            p = jump(last, "321")
        assert 3 * len(seen) - 16 * len(word) == score
        if ring:
            assert p == START


def check_stage7_peaks():
    """Audit the historical jobs and apply their conclusion only to G=4."""
    # The short chain in #5 is allowed by the ordinary ceilings alone.
    target = 4 + 15
    assert ceiling(20) == 16 and target - 16 <= ceiling(54)
    for r in (74, 83, 95):
        short = {a for a in range(1, r) if ceiling(a) > 14
                 and ceiling(a) + ceiling(r - a) >= target}
        assert short == set(range(20, 46)) - {22}
    check_peak_jobs()
    # The separate peak exclusion applies to *every* outward prefix,
    # including each final score. Both sides together must score 19.
    ends = {(a, target - a) for a in range(target - 14, 15)}
    assert {a for a, _ in ends} == set(range(5, 15))
    assert min(max(a, b) for a, b in ends) == 10
    print("Stage 7 G=4 (21 December): side scores 5..14, larger peak 10..14 (recorded search)")


def check_mixed_replay(executable, *, peaks=False, sample=False):
    """Require a complete verdict, never accepting a sample as a full run."""
    import subprocess
    command = [str(Path(executable).resolve())]
    if not peaks:
        command.append(str(HERE / "ring_prices.txt"))
    elif sample:
        command.append("--sample")
    output = subprocess.check_output(command, text=True)
    print(output, end="")
    if peaks:
        assert "seeds 3954 " in output
        assert "survivors 0" in output
        assert output.splitlines()[-1] == (
            "SAMPLE ONLY: five jobs checked" if sample else "All peak jobs checked")
    else:
        assert "max_union 175 required_union 203" in output
        assert "1466 positive types" in output
        assert output.splitlines()[-1].startswith("PASS: excluding complete pieces")


def check_splits():
    # H[k] is the exact maximum score of an ordinary interval of k rows.
    H = [0]

    def extend(p, n, target, seen, word):
        for k, (last, cls) in enumerate(row_from(p), 1):
            if cls in seen:
                break
            seen = seen | {cls}
            need = target - (3 * k - 16)
            if need > H[n - 1]:
                continue
            if n == 1:
                if need == 0:
                    yield last, seen, word + str(k)
            else:
                for code, nxt in moves(last, 3):
                    suffix = "" if code == "321" else f"[{code}]"
                    yield from extend(nxt, n - 1, need, seen, word + str(k) + suffix)

    def chains(n, target):
        return extend(START, n, target, set(), "")

    # Every cut bounds the score by the sum of two shorter maxima.
    # Try successive values in the residue class -n mod 3 until attained.
    for n in range(1, 32):
        upper = min((H[i] + H[n - i] for i in range(1, n)), default=2)
        while next(chains(n, upper), None) is None:
            upper -= 3
            assert upper >= -13 * n
        H.append(upper)

    splits = [a for a in range(1, 17) if H[a] + H[32 - a] >= 28]
    assert splits == [5, 8, 9, 12, 13, 16]
    found = []
    for a in splits:
        b = 32 - a
        assert H[a] + H[b] == 28  # both intervals have to attain their maxima
        longer = list(chains(b, H[b]))
        for end, occ, w in chains(a, H[a]):
            for code, start2 in moves(end, 4):
                # The first four fixes the relabelling of the second interval.
                relabel = str.maketrans(START, start2)
                for last, other, v in longer:
                    for close, nxt in moves(last.translate(relabel), 4):
                        if nxt == START and occ.isdisjoint(canon(c.translate(relabel)) for c in other):
                            found.append(f"{w}[{code}]{v}[{close}]")
    assert sorted(found) == ["666466646666[4321]66664666466646646666[4321]",
                             "666646664666[4321]66664664666466646666[4321]"]
    print("Six possible splits by score, only 12+20 closes (two readings)")


def ceiling(k):
    # Earlier ordinary-block bounds, assumed here for positive total excess.
    cap = 5 * k
    for start, value in [(6, 25), (9, 29), (13, 33), (20, 36), (24, 40), (31, 43)]:
        if k >= start:
            cap = value
    assert 0 <= k <= 95
    upper = 13 if 70 <= k <= 88 else 14 if k >= 46 else 20
    return max(3 * m - 16 * k for m in range(k, 6 * k + 1)
               if 8 * m - 43 * k <= cap and 3 * m - 16 * k <= upper)


def check_neighbours(C, gaps):
    readings = defaultdict(set)
    for start in LETTERS:
        left = set()
        for a, (mark, cls) in enumerate(row_from(start), 1):
            if cls in left:
                break
            left.add(cls)
            if len(left & C) > 1:
                break
            for code, nxt in moves(mark, 3):
                seen = left.copy()
                for b, (_, c) in enumerate(row_from(nxt), 1):
                    if c in seen:
                        break
                    seen.add(c)
                    if len(seen & C) > 1:
                        break
                    if len(seen & gaps) >= 4:
                        readings[a, b, code].add(start)
    assert readings == {
        (2, 2, "321"): {"1347526", "1526374"},
        (2, 3, "321"): {"1347526", "1526374"},
        (3, 2, "321"): {"1452637", "1634752"}}
    H = [ceiling(k) for k in range(82)]
    for a, b, code in sorted(readings):
        starts = {i for i in range(1, 83)
                  if H[i - 1] + 3 * (a + b) - 32 + H[82 - i] >= 10}
        if a + b == 4:
            assert starts == set(range(21, 63)) - {22, 23, 60, 61}
        else:
            assert starts == set(range(14, 70)) - {16, 19, 64, 67}
        print(f"Rows {a},{b} with join {code}: {len(starts)} possible starts before further tests")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", type=Path, help="path to the compiled replay executable")
    parser.add_argument("--rings", type=Path, help="compiled replay_rings.cpp for issue #3")
    parser.add_argument("--peaks", type=Path, help="compiled peaks.cpp for issue #5")
    parser.add_argument("--sample", action="store_true", help="run only five jobs of --peaks")
    args = parser.parse_args()
    if args.sample and not args.peaks:
        parser.error("--sample requires --peaks")
    if args.replay:
        check_replay(args.replay)
    if args.rings:
        check_mixed_replay(args.rings)
    if args.peaks:
        check_mixed_replay(args.peaks, peaks=True, sample=args.sample)
    check_tables()
    check_witnesses()
    check_stage7_peaks()
    check_splits()
    check_neighbours(*check_gaps())
