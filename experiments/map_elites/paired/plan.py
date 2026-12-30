"""Locate two failed exits per parent and prepare reproducible interval priorities."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from splices.run_arms import inputs
from component_check import contract, INCIDENT
from graphs import graph_key
from replay import stopped, ROWS
from resistant.run_arms import pin
from run_arms import digest
from split_check import initial, diagnose
import verify as v


def blocked_front(parts, live, take):
    """Return incident loops of the first stranded component in this branch."""
    while len(parts) > 1:
        if not take:
            for part in parts:
                options = part & live
                if not options:
                    return part
                if options.bit_count() == 1:
                    take = options
                    break
            else:
                return 0
        assert take.bit_count() == 1 and take & live
        joined = [m for m in parts if m & take]
        assert len(joined) == 6
        merged, lost = contract(joined)
        parts = [m for m in parts if not m & take] + [merged]
        live &= ~lost
        take = 0
    return 0


def fronts(marked, ban):
    parts, live = initial(marked, ban)
    for pair in sorted({x & live for x in parts if (x & live).bit_count() == 2}):
        low = pair & -pair
        a = blocked_front(parts, live, low)
        if a:
            b = blocked_front(parts, live, pair ^ low)
            if b:
                return a, b
    return 0, 0


def priority(s):
    m, b, exits = v.check(0, 144, 0, s, 20, 20, positive=False)
    a, c = fronts(m, b)
    assert bool(a and c) == (diagnose(m, b)[0] == "both_exits")
    seq = iter(exits)
    weights = []
    for d, _ in ROWS.findall(s):
        # Count incident loops shared with either isolated component per class.
        x = [INCIDENT[v.lookup[next(seq)]] for _ in range(int(d))]
        weights.append([sum((q & z).bit_count() for q in x) for z in (a, c)])
    assert next(seq, None) is None
    return weights


def prepare(stop):
    original = inputs(stop)
    if not original:
        return
    routes, reference = original
    added = []
    for name, num in [("splices", 2), ("pool", 12), ("ends", 1)]:
        data = json.loads(gzip.decompress((ROOT / "evidence" / (name + ".json.gz")).read_bytes()))
        assert len(data["checks"]) == num
        for rec in data["checks"]:
            s = rec["route"]
            assert graph_key(s) not in reference
            reference.add(graph_key(s))
            added.append(s)
    assert len(reference) == 1161 and len(routes) == 592
    # Start with all eighteen recent discoveries, then the previous parents.
    routes = routes[-3:] + added + routes[:-3]
    assert len(routes) == len({graph_key(s) for s in routes}) == 607
    return routes, reference


def encode(routes, stop):
    rows = []
    for s in routes:
        if stop():
            return
        weights = priority(s)
        rows.append(s + " " + " ".join(str(k) for w in weights for k in w))
    return ("\n".join(rows) + "\n").encode("ascii")


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--pause-file", action="append", type=Path, default=[])
    p.add_argument("--mode", default="plan")
    p.add_argument("--phase", default="small")
    args = p.parse_args()
    dest = args.directory

    def stop():
        return stopped() or any(
            f.exists()
            for f in (
                *args.pause_file,
                dest / "PAUSE",
                dest.parent / "PAUSE",
                dest / "record.json",
                dest / "unresolved.json",
            )
        )

    return args, dest, stop


def main():
    args, dest, stop = arguments()
    if stop():
        return
    dest.mkdir(parents=True, exist_ok=True)
    base = prepare(stop)
    if not base:
        return
    routes, reference = base
    # A private reference cache accelerates subsequent local comparisons.
    keys = sorted((a + b).hex() for score, a, b in reference if score == 20)
    assert len(keys) == 1161
    pin(dest / "keys.json", keys)
    data = encode(routes, stop)
    if not data:
        return
    path = dest / "parents.txt"
    if not path.exists():
        with path.open("xb") as f:
            f.write(data)
    assert path.read_bytes() == data

    def arms(line):
        a = list(map(int, line.split()[1:]))
        return sum(bool(sum(a[i::2])) for i in (0, 1))

    counts = Counter(map(arms, data.splitlines()))
    print(len(routes), len(reference), counts, digest(path), digest(dest / "keys.json"), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
