"""The block picture: a seven-symbol main path as a walk on six symbols, and what a finish looks like in it.

Every row of a main path with ordinary and [4321] joins is part of a 2-cycle in which the same symbol hops
(the last one, when the path starts at 1234567).  The 120 2-cycles of that symbol cut the 720 1-cycles into 120
blocks of six; a block is a cyclic order of the other six symbols, that is a 1-cycle on six symbols, and its six
members are the six places the hopping symbol can take.  A row of 6 is a whole block.

A loop is of one of two kinds:
  - the hopping symbol of the rows hops: the loop is a whole block;
  - another symbol x hops: the loop has two members in one block (its "double" block) and one member in each
    of four others; the five blocks are a 2-cycle on six symbols (x hops through the other five).

usage: blocks.py            prints the checks and writes data/lift_from_six/summary.json (1 minute)
"""
from __future__ import annotations

import collections
import json
import lzma
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "cross_finish"))
from superperm.corpus import decode  # noqa: E402
from superperm.kernel import make_kernel, tables  # noqa: E402
from superperm.routes import lay  # noqa: E402

SIX = Path("/mnt/project-files/superperm/data/known/n6_minimal_872_all45116.txt.xz")


def hop_symbols(n: int = 7) -> np.ndarray:
    """The symbol (0 to n-1) that hops in every 2-cycle."""
    return np.array([name[0] for name in tables(n).tc_names])


def blocks(n: int = 7, symbol: int | None = None) -> np.ndarray:
    """For every 1-cycle the 2-cycle of `symbol` (default the last) that holds it."""
    t = tables(n)
    symbol = n - 1 if symbol is None else symbol
    out = np.full(t.n_cycles, -1)
    for q in np.flatnonzero(hop_symbols(n) == symbol):
        out[np.asarray(t.tc_cycles)[q]] = q
    return out


def rows_hop(text: str, n: int = 7) -> list[int | None]:
    """The hopping symbol of every row of a main path (None for a row of one 1-cycle)."""
    t = tables(n)
    tc = [set(row.tolist()) for row in np.asarray(t.tc_cycles)]
    hop = hop_symbols(n)
    L = lay(text, n)
    cyc, out, i = [int(c) for c in L.cycles], [], 0
    for r in L.rows:
        k = r if isinstance(r, int) else len(r)
        seg, i = set(cyc[i:i + k]), i + k
        qs = [q for q, members in enumerate(tc) if seg <= members]
        out.append(int(hop[qs[0]]) if len(qs) == 1 else None)
    return out


def loop_shapes(n: int = 7) -> dict:
    """How the members of a loop that hops another symbol spread over the blocks."""
    t, b, hop = tables(n), blocks(n), hop_symbols(n)
    c = collections.Counter(tuple(sorted(collections.Counter(b[row].tolist()).values()))
                            for q, row in enumerate(np.asarray(t.tc_cycles)) if hop[q] != n - 1)
    return {" ".join(map(str, k)): v for k, v in c.items()}


def counts(text: str, loops, n: int = 7) -> dict:
    """For a finish of a main path whose rows are whole blocks: T loops that are whole blocks, the other loops,
    and the blocks off the path that have no whole-block loop."""
    b, hop = blocks(n), hop_symbols(n)
    on = {int(b[c]) for c in lay(text, n).cycles}
    T = int((hop[sorted(loops)] == n - 1).sum())
    return dict(blocks_on_path=len(on), whole_block_loops=T, other_loops=len(loops) - T,
                blocks_without_one=len(set(b.tolist())) - len(on) - T)


def rewalks(text: str, n: int = 7) -> list[str]:
    """Other spellings of a main path that visit the same 1-cycles: each join [4321] or [4312] swapped for the
    other.  After such a join into a whole 3-cycle (`66666`) the swap walks the same 30 1-cycles as five rows of
    another symbol.  A finish of one spelling is a finish of the others unless it uses a loop that the new
    walk forbids (`build_string` says so)."""
    import itertools
    import re
    parts = re.split(r"\[(4321|4312)\]", text)
    joins = parts[1::2]
    same = {int(c) for c in lay(text, n).cycles}
    out = []
    for pick in itertools.product(("4321", "4312"), repeat=len(joins)):
        if list(pick) == joins:
            continue
        new = "".join(a + (f"[{j}]" if j else "") for a, j in itertools.zip_longest(parts[0::2], pick))
        L = lay(new, n)
        if L is not None and {int(c) for c in L.cycles} == same:
            out.append(new)
    return out


def six_symbol_degrees(path=SIX) -> dict:
    """For every known string of 872 on the main path 5555: in how many of its loops each 1-cycle off the path
    lies.  -> {largest number seen, how many strings per largest number}"""
    t = tables(6)
    tc = np.asarray(t.tc_cycles)
    on = set(make_kernel("5555", n=6).cycles.tolist())
    off = np.array([c for c in range(t.n_cycles) if c not in on])
    most = collections.Counter()
    for line in lzma.open(path, "rt"):
        if not line.strip() or not line[0].isdigit():
            continue
        try:
            got = decode(line.split()[0], 6)
        except Exception:
            got = None
        if not got or got[0] != "5555":
            continue
        deg = np.zeros(t.n_cycles, int)
        for q in got[1]:
            deg[tc[int(q)]] += 1
        most[int(deg[off].max())] += 1
    return dict(strings=sum(most.values()), largest=max(most), by_largest=sorted(most.items()))


if __name__ == "__main__":
    corpus = collections.Counter()
    for line in open(ROOT / "data" / "corpus" / "corpus.jsonl"):
        r = json.loads(line)
        if r.get("length") == 5907 and r.get("kernel") == "66666-66666-66666-66666":
            corpus[counts("66666[4321]66666[4321]66666[4321]66666", r["two_cycles"])["whole_block_loops"]] += 1
    s = dict(loop_shapes=loop_shapes(), rows_hop_of_66666=rows_hop("66666"),
             corpus_5907_whole_block_loops=sorted(corpus.items()), six_symbols=six_symbol_degrees())
    with open(ROOT / "data" / "lift_from_six" / "summary.json", "w") as f:
        json.dump(s, f, indent=1)
    print(json.dumps(s))
