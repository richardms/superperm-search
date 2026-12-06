"""Stage 2: where does a superpermutation spend its characters?

Vocabulary (n = 7 in brackets):

- A 1-cycle is the n rotations of one permutation, joined by weight-1 edges.
  There are (n-1)! of them [720]. It is named by its rotation that starts with "1".
- A run is a maximal stretch of the route joined by weight-1 edges. It stays
  inside one 1-cycle and holds 1..n permutations.
- A jump is any edge of weight 2 or more; jumps separate runs.
- A weight-2 jump from a0 a1 a2..a6 lands on a2..a6 a1 a0. In cyclic terms the
  symbol a0 hops over its neighbour a1. Each such edge belongs to exactly one
  2-cycle, named by that hopping symbol and the cyclic order of the other n-1
  symbols. There are n * (n-2)! 2-cycles [840], each made of n-1 1-cycles [6]
  joined in a ring by n-1 weight-2 edges, and each 1-cycle lies in n of them.
  After a full run of n the next jump stays in the same 2-cycle; after a
  shorter run it moves to a different one.

Accounting. A string of length L has L - (n-1) windows, so

    L = n! + (n-1) + waste,    waste = number of windows that are no permutation.

Every jump of weight k wastes k-1 windows. For a route with no repeat visits,

    waste = (runs - 1) + sum over jumps of (weight - 2)
          = ((n-1)! - 1)  +  re-entries  +  sum over jumps of (weight - 2)

where re-entries = runs - (n-1)! counts every time a 1-cycle is entered beyond
its first visit. The first term [719] cannot be avoided, so the second and
third together are the only place a saving can come from. Call them the excess.
"""
from __future__ import annotations

import argparse
import math
import sys
from collections import Counter
from dataclasses import dataclass

import numpy as np

from .graph import overlap_graph
from .perms import all_perms
from .route import string_to_route


def one_cycle_ids(n: int = 7) -> np.ndarray:
    """For each permutation index, the index of its rotation that starts with symbol 0 ("1")."""
    perms = all_perms(n)
    place = n ** np.arange(n - 1, -1, -1, dtype=np.int64)
    shift = np.argmax(perms == 0, axis=1)
    rotated = np.take_along_axis(perms, (shift[:, None] + np.arange(n)) % n, axis=1)
    codes = rotated.astype(np.int64) @ place
    all_codes = perms.astype(np.int64) @ place
    return np.searchsorted(all_codes, codes).astype(np.int32)   # lexicographic order = code order


def two_cycle_of_jump(perm: np.ndarray) -> tuple[int, tuple[int, ...]]:
    """The 2-cycle of the weight-2 edge leaving `perm`: (hopping symbol, cyclic order of the rest).

    The cyclic order is written starting from the smallest remaining symbol.
    """
    hop = int(perm[0])
    rest = [int(v) for v in perm[1:]]
    i = rest.index(min(rest))
    return hop, tuple(rest[i:] + rest[:i])


@dataclass(frozen=True)
class Jump:
    position: int            # index in the route of the permutation the jump leaves
    string_offset: int       # offset in the string of that permutation's first character
    weight: int
    two_cycle: tuple | None  # for weight 2 only
    tail: tuple | None       # for weight >= 3: the order in which the dropped symbols a0..a(k-1) come back


@dataclass(frozen=True)
class Analysis:
    n: int
    length: int
    route: np.ndarray
    weights: np.ndarray            # edge weights along the route
    run_starts: np.ndarray         # route index where each run starts
    run_lengths: np.ndarray
    run_cycle: np.ndarray          # 1-cycle id of each run
    jumps: tuple[Jump, ...]

    # ---- headline numbers -------------------------------------------------
    @property
    def weight_counts(self) -> dict[int, int]:
        return {int(k): int(v) for k, v in sorted(Counter(self.weights.tolist()).items())}

    @property
    def waste(self) -> int:
        return self.length - math.factorial(self.n) - (self.n - 1)

    @property
    def unavoidable(self) -> int:
        return math.factorial(self.n - 1) - 1

    @property
    def reentries(self) -> int:
        return len(self.run_lengths) - len(set(self.run_cycle.tolist()))

    @property
    def heavy_jump_excess(self) -> int:
        return int(sum(j.weight - 2 for j in self.jumps))

    @property
    def excess(self) -> int:
        """Waste above the unavoidable (n-1)! - 1. Egan's string: 141. The 5,884 bound: 119."""
        return self.waste - self.unavoidable

    # ---- structure --------------------------------------------------------
    def run_length_counts(self) -> dict[int, int]:
        return {int(k): int(v) for k, v in sorted(Counter(self.run_lengths.tolist()).items())}

    def split_patterns(self) -> dict[tuple[int, ...], int]:
        """How each 1-cycle is covered: (7,) in one go, (3, 4) in two visits, and so on."""
        visits: dict[int, list[int]] = {}
        for cyc, length in zip(self.run_cycle.tolist(), self.run_lengths.tolist()):
            visits.setdefault(cyc, []).append(length)
        return dict(sorted(Counter(tuple(v) for v in visits.values()).items(), key=lambda kv: -kv[1]))

    def two_cycle_stretches(self) -> list[tuple[tuple, int, int]]:
        """Maximal stretches of consecutive weight-2 jumps in one 2-cycle: (2-cycle, first jump number, jump count)."""
        out, current, start, count = [], None, 0, 0
        for i, j in enumerate(self.jumps):
            if j.weight == 2 and j.two_cycle == current:
                count += 1
                continue
            if current is not None:
                out.append((current, start, count))
            current, start, count = (j.two_cycle, i, 1) if j.weight == 2 else (None, i, 0)
        if current is not None:
            out.append((current, start, count))
        return out

    def two_cycle_usage(self) -> dict[int, int]:
        """Histogram: how many 2-cycles have k of their weight-2 edges used (k = 1..n-1)."""
        used = Counter(j.two_cycle for j in self.jumps if j.weight == 2)
        return {int(k): int(v) for k, v in sorted(Counter(used.values()).items())}

    def kernel_string(self) -> str:
        """Run lengths in order, with "|" after a run that ends in a jump of weight 3 or more."""
        out = []
        for i, length in enumerate(self.run_lengths.tolist()):
            out.append(str(length))
            if i < len(self.jumps) and self.jumps[i].weight >= 3:
                out.append("|")
        return "".join(out)

    def excess_by_position(self, bins: int = 20) -> list[tuple[int, int, int, int]]:
        """Excess split along the string: (start offset, end offset, re-entries, heavy-jump excess) per bin."""
        edges = np.linspace(0, self.length, bins + 1).astype(int)
        seen: set[int] = set()
        reentry_offsets = []
        for start, cyc in zip(self.run_starts.tolist(), self.run_cycle.tolist()):
            if cyc in seen:
                reentry_offsets.append(int(self.weights[:start].sum()))
            seen.add(cyc)
        re_hist, _ = np.histogram(reentry_offsets, bins=edges)
        heavy = [(j.string_offset, j.weight - 2) for j in self.jumps if j.weight > 2]
        hv_hist, _ = np.histogram([o for o, _ in heavy], bins=edges, weights=[x for _, x in heavy])
        return [(int(edges[i]), int(edges[i + 1]), int(re_hist[i]), int(hv_hist[i])) for i in range(bins)]

    def symmetry(self) -> dict[str, str] | None:
        """If the reversed string is the string itself under a relabelling of symbols, return that relabelling."""
        from .route import route_to_string
        s = route_to_string(self.route, self.n)
        mapping: dict[str, str] = {}
        for a, b in zip(s[::-1], s):
            if mapping.setdefault(a, b) != b:
                return None
        return dict(sorted(mapping.items()))


def analyse(string: str, n: int = 7) -> Analysis:
    """Decompose a string into runs, jumps and 2-cycle stretches. Repeat visits are kept in the route."""
    route = string_to_route(string, n)
    if len(route) == 0:
        raise ValueError("string contains no permutation")
    perms = all_perms(n)
    weights = overlap_graph(n)[route[:-1], route[1:]].astype(np.int64)
    cuts = np.flatnonzero(weights > 1)
    run_starts = np.r_[0, cuts + 1]
    run_lengths = np.r_[cuts, len(route) - 1] - run_starts + 1
    offsets = np.r_[0, np.cumsum(weights)]
    jumps = []
    for c in cuts.tolist():
        a, b, k = perms[route[c]], perms[route[c + 1]], int(weights[c])
        if k == 2:
            jumps.append(Jump(c, int(offsets[c]), 2, two_cycle_of_jump(a), None))
        else:
            dropped = a[:k].tolist()
            jumps.append(Jump(c, int(offsets[c]), k, None, tuple(dropped.index(v) for v in b[n - k:].tolist())))
    return Analysis(
        n=n,
        length=n + int(weights.sum()),
        route=route,
        weights=weights,
        run_starts=run_starts,
        run_lengths=run_lengths,
        run_cycle=one_cycle_ids(n)[route[run_starts]],
        jumps=tuple(jumps),
    )


def report(string: str, n: int = 7, bins: int = 20) -> str:
    a = analyse(string, n)
    total = math.factorial(n)
    lines = [
        f"length {a.length} = {total} permutations + {n - 1} + {a.waste} wasted windows",
        f"edge weights: {a.weight_counts}",
        f"waste {a.waste} = {a.unavoidable} unavoidable + {a.reentries} re-entries + {a.heavy_jump_excess} from jumps heavier than 2"
        f"  (excess {a.excess})",
        f"runs: {len(a.run_lengths)} over {len(set(a.run_cycle.tolist()))} 1-cycles; run lengths {a.run_length_counts()}",
        f"1-cycle coverage patterns: {a.split_patterns()}",
    ]
    stretches = a.two_cycle_stretches()
    lines += [
        f"weight-2 jumps: {sum(1 for j in a.jumps if j.weight == 2)} in {len(stretches)} stretches, "
        f"touching {len({s[0] for s in stretches})} distinct 2-cycles",
        f"stretch lengths (jumps): {dict(sorted(Counter(s[2] for s in stretches).items()))}",
        f"2-cycles by number of their edges used: {a.two_cycle_usage()}",
        f"heavier jumps: {dict(Counter((j.weight, j.tail) for j in a.jumps if j.weight > 2))}",
        f"mirror symmetry (reverse + relabel): {a.symmetry()}",
        "excess by position (offset range: re-entries + heavy-jump excess):",
    ]
    for lo, hi, re, hv in a.excess_by_position(bins):
        lines.append(f"  {lo:5d}-{hi:5d}: {re:3d} + {hv:2d}  {'#' * (re + hv)}")
    lines += ["run lengths, '|' marks a heavier jump:", a.kernel_string()]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Break a superpermutation into cycles and costed jumps.")
    ap.add_argument("file", help="text file; the first non-empty line is analysed")
    ap.add_argument("-n", type=int, default=7)
    ap.add_argument("--bins", type=int, default=20)
    args = ap.parse_args(argv)
    line = next(l.strip() for l in open(args.file) if l.strip())
    print(report(line, args.n, args.bins))
    return 0


if __name__ == "__main__":
    sys.exit(main())
