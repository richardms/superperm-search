"""Can ANY split prices reject these Stage 8 mains? See prefix_price_pilot.md.

A valid fractional cover proves that the bound cannot reject, even with
optimal prices. It says nothing about existence of an actual completion.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

import prefix_price_pilot as pilot

DEN = 10**8
DIGEST = "f9dda7fc7d4d622a2167ab2f19d764eca5200ba7f0e04950cde024ba8bd2e3dd"


def read_mains(path):
    with (gzip.open(path, "rt") if path.suffix == ".gz" else path.open()) as src:
        lines = sorted(src.read().splitlines())
    assert len(lines) == len(set(lines)) == 3206
    assert hashlib.sha256("".join(s + "\n" for s in lines).encode()).hexdigest() == DIGEST
    groups = {}
    for n, line in enumerate(lines):
        pair, word = line.split()
        rows, joins = pilot.sc.walk(word)
        assert pair == "36:196" and len(rows) == 36 and set(joins) <= set(pilot.CODES)
        a = frozenset(pilot.CID[c] for c in pilot.sc.classes_of(rows))
        assert sum(map(len, rows)) == len(a) == 196
        groups.setdefault(a, []).append(n)
    return {ids[0]: (a, len(ids)) for a, ids in groups.items()}


def pools(a, flexible):
    supports, _, runs, loops = pilot.catalogue(a)
    if flexible:
        # Restrict to loops with a fixed parent, but allow short runs too.
        return supports, runs, tuple(u for u in loops if a.intersection(u))
    return supports, tuple(u for u in runs if len(u) >= 4), loops


def unpack(pairs, size):
    values = [0] * size
    for j, amount in pairs:
        assert type(j) is int and 0 <= j < size and values[j] == 0
        assert type(amount) is int and amount > 0
        values[j] = amount
    return values


def verify(a, record):
    """Exact replay. All coefficients use DEN, coverage uses 30 * DEN."""
    mode, entries = record
    assert type(mode) is int and mode in (0, 1)
    s, runs, loops = pools(a, mode)
    n = len(s) + len(runs) + len(loops)
    # In mode 1 there is extra parent mass for each class of a free support.
    extra = 30 * sum(not a.intersection(u) for u in s) if mode else 0
    weights = unpack(entries, n + extra)
    parents = iter(weights[n:])
    credit = [0] * 720
    j = 0
    for kind, (pool, limit) in enumerate(((s, 7), (runs, 59), (loops, 2))):
        assert sum(weights[j:j + len(pool)]) <= limit * DEN
        for piece in pool:
            w = weights[j]
            j += 1
            if kind == 0:
                assert w <= DEN
            if kind == 1 or a.intersection(piece):
                # Runs pay every class off A. A touched class is the parent
                # of a loop or support and has zero price.
                for x in piece:
                    credit[x] += 30 * w
            elif mode:
                assert kind == 0
                loss = [next(parents) for _ in piece]
                assert sum(loss) == w
                for x, removed in zip(piece, loss):
                    credit[x] += 30 * (w - removed)
            else:
                # Uniformly average over all possible parents.
                for x in piece:
                    credit[x] += (30 - 30 // len(piece)) * w
    assert j == n and next(parents, None) is None
    assert min(credit[x] for x in pilot.ALL - a) >= 30 * DEN


def propose(a, mode):
    """Maximise the least coverage. Only verify() establishes a result."""
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix

    s, runs, loops = pools(a, mode)
    n = len(s) + len(runs) + len(loops)
    rhs = [0] * 720 + [7, 59, 2]
    rr, cc, vv = [], [], []
    free = []

    def term(row, col, v):
        rr.append(row)
        cc.append(col)
        vv.append(v)

    j = 0
    for k, pool in enumerate((s, runs, loops)):
        for piece in pool:
            hit = bool(a.intersection(piece))
            unit = 1 if mode or hit or k == 1 else (len(piece) - 1) / len(piece)
            for x in piece:
                if x not in a:
                    term(x, j, -unit)
            term(720 + k, j, 1)
            if mode and k == 0 and not hit:
                # Remove at least as much parent mass as selected support
                # mass. Excess can be discarded without reducing coverage.
                row = len(rhs)
                rhs.append(0)
                term(row, j, 1)
                free.append((j, n))
                for x in piece:
                    term(x, n, 1)
                    term(row, n, -1)
                    n += 1
            j += 1
    for x in pilot.ALL - a:
        term(x, n, 1)
    matrix = coo_matrix((vv, (rr, cc)), shape=(len(rhs), n + 1)).tocsr()
    result = linprog([0] * n + [-1], A_ub=matrix, b_ub=rhs,
                     bounds=[(0, 1)] * len(s) + [(0, None)] * (n + 1 - len(s)),
                     method="highs-ipm")
    if not result.success:
        return None
    for scale in (DEN - 1, DEN - 1000):
        z = [max(0, int(x * scale)) for x in result.x[:-1]]
        for j, start in free:
            left = z[j]
            for h in range(start, start + 29):
                z[h] = min(left, z[h])
                left -= z[h]
            z[start + 29] = left
        record = [mode, [[j, x] for j, x in enumerate(z) if x]]
        try:
            verify(a, record)
        except AssertionError:
            continue
        return record
    return None


def main():
    if not __debug__:
        raise RuntimeError("enable assertions for certificate replay")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mains", type=Path)
    ap.add_argument("archive", type=Path, help="gzip JSON lines, one per distinct class set")
    ap.add_argument("--generate", action="store_true", help="create a fresh archive with SciPy")
    args = ap.parse_args()
    assert "36:196 7 -" in Path(__file__).with_name("options.txt").read_text().splitlines()
    groups = read_mains(args.mains)
    assert len(groups) == 2620
    if args.generate:
        with gzip.open(args.archive, "xt") as out:
            for i, (a, _) in groups.items():
                record = propose(a, 0) or propose(a, 1)
                if record is not None:
                    print(json.dumps([i, *record], separators=(",", ":")), file=out)
    seen = set()
    count = 0
    with gzip.open(args.archive, "rt") as inp:
        for line in inp:
            key, mode, items = json.loads(line)
            assert type(key) is int and key in groups and key not in seen
            a, multiplicity = groups[key]
            verify(a, (mode, items))
            seen.add(key)
            count += multiplicity
    print(f"verified covers for {len(seen)}/{len(groups)} class sets, {count}/3206 mains")
    if seen != groups.keys():
        raise SystemExit("incomplete coverage, remaining cases undecided")
    print("No split price cut possible for B=0,1,2 on this list. No finish claimed.")


if __name__ == "__main__":
    main()
