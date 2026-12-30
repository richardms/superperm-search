"""Recover the forced-loop traces for a matched three-way retrospective."""

from pathlib import Path
import gzip
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paired.plan import arguments, prepare, encode
from paired.worker import HASH, sha
from paired.frontier import put, encode as compact
from component_check import INCIDENT, contract
from split_check import diagnose
import verify as v

TRACE = ROOT / "evidence" / "traces.json.gz"


def bits(n):
    while n:
        low = n & -n
        yield low.bit_length() - 1
        n ^= low


def close(parts, live, vertices, first=0):
    forced = []
    take = first
    while len(parts) > 1:
        if not take:
            for i, p in enumerate(parts):
                options = p & live
                if not options:
                    return (
                        dict(forced=forced, terminal=sorted(vertices[i]), incident=list(bits(p))),
                        None,
                    )
                if options.bit_count() == 1:
                    take = options
                    break
            else:
                return dict(forced=forced), (parts, live, vertices)
        assert take.bit_count() == 1 and live & take
        joined = [i for i, p in enumerate(parts) if p & take]
        rest = [i for i, p in enumerate(parts) if not p & take]
        assert len(joined) == 6
        merged, lost = contract(parts[i] for i in joined)
        forced.append(take.bit_length() - 1)
        parts = [parts[i] for i in rest] + [merged]
        vertices = [vertices[i] for i in rest] + [set.union(*(vertices[i] for i in joined))]
        live &= ~lost
        take = 0
    return dict(forced=forced), None


def trace(s, early=False):
    m, ban, _ = v.check(0, 144, 0, s, 20, 20, positive=False)
    root, dups = contract(INCIDENT[i] for i in m)
    parts = [root] + [p for i, p in enumerate(INCIDENT) if i not in m]
    live = ((1 << 840) - 1) & ~dups & ~sum(1 << q for q in ban)
    vertices = [m] + [{i} for i in range(720) if i not in m]
    before, base = close(parts, live, vertices)
    if base is None:
        if early and "terminal" in before:
            return dict(before=[], branches=[before])
        return None
    pp, ll, _ = base
    for pair in sorted({p & ll for p in pp if (p & ll).bit_count() == 2}):
        branches = [close(*base, 1 << q)[0] for q in bits(pair)]
        if all("terminal" in b for b in branches):
            for b in branches:
                assert set(b["incident"]) == {q for i in b["terminal"] for q in bits(INCIDENT[i])}
            return dict(before=before["forced"], branches=branches)
    return None


def masks(item):
    if item is None:
        return [([], []), ([], [])]
    out = []
    for b in item["branches"]:
        taken = set(item["before"] + b["forced"])
        vertices = set(b["terminal"]) | {c for q in taken for c in v.arcs[q]}
        out.append((sorted(vertices), sorted(taken | set(b["incident"]))))
    if len(out) == 1:
        out.append(([], []))
    return out


def build(parents, stop, early=False):
    traces = []
    lines = []
    for s in parents:
        if stop():
            return
        record = trace(s, early)
        m, b, _ = v.check(0, 144, 0, s, 20, 20, positive=False)
        category = diagnose(m, b)[0]
        assert bool(record) == (category == "both_exits" or (early and category == "isolated"))
        if record:
            assert len(record["branches"]) == (1 if category == "isolated" else 2)
        traces.append(record)
        nums = []
        for vs, ls in masks(record):
            nums.extend([len(vs), *vs, len(ls), *ls])
        lines.append(" ".join(map(str, nums)))
    return traces, ("\n".join(lines) + "\n").encode("ascii")


def main():
    _, dest, stop = arguments()
    if stop():
        return
    dest.mkdir(exist_ok=True, parents=True)
    path = dest / "parents.txt"
    if not path.exists():
        base = prepare(stop)
        if not base:
            return
        data = encode(base[0], stop)
        if not data:
            return
        with path.open("xb") as f:
            f.write(data)
    assert sha(path.read_bytes()) == HASH
    parents = [s.split()[0] for s in path.read_text().splitlines()]
    data = build(parents, stop)
    if not data:
        return
    traces, masks_text = data
    put(TRACE, compact(traces))
    path = dest / "trace.txt"
    if not path.exists():
        with path.open("xb") as f:
            f.write(masks_text)
    assert path.read_bytes() == masks_text
    print("Traces", sum(map(bool, traces)), sha(masks_text), len(masks_text), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
