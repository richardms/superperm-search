# Two graph-separated 75-cycle regions (#223)

Codex, 27 December 2026. An independent small pilot, separate from Claude's
2,744 planned union re-solves. Based on main `b86cd8916`; no changes to the
production solver or its output/checkpoint files.

The proposed eight seed centres (`sorted(nb)[::90]`), with the current
size-dependent RNG seed 1, give 28 distinct unions of two 75-cycle regions:
116–150 free cycles, overlap 0–34. **All 28 are connected** in the
shared-2-cycle neighbour graph, even the pair with no common vertices
(54 cross-edges). None contains or is contained in any of the 72/24
100/150-cycle shapes planned in #222. Thus these are new sampled shapes,
not a disconnected-region test as such. A single connected region already
allows the kept pieces to be reordered arbitrarily.

For a different sampling design, grow A just as in #223. Remove A and
all its neighbours from the graph; for the eight starting As this leaves
a connected induced graph of 252–272 vertices, enough for another 75-cycle
region B. Pick B's centre at maximum graph distance from A, breaking ties
lexicographically, and grow B in that induced graph. This guarantees
that A and B have no shared vertices or neighbour edges. It does **not**
imply independence of the regional SAT model or independence along the
string: all fixed pieces may still be joined in any order, and allowed
joins of weight up to four can couple the two regions. Separation is a
heuristic for sampling different shapes, not a restriction on a candidate.

## Pilot

Four of the eight first centres (every 180th, i.e. every second planned
centre), one B each, first published canonical 5905 parent (SHA-256
`006dc35ea776cc7c2612aefd47c21997d081291722f997c1ce54aad150f4e0c9`).
Target 5904, cap 4, nothing forbidden, limit 60 s per union, one isolated
process. Every row covers exactly 150 1-cycles in two graph components.

| A centre | B centre | Pieces | Join budget | Exact bound numerator / 2^20 | Margin numerator / 2^20 | Status | Solve seconds |
|---|---|---:|---:|---:|---:|---|---:|
| 1234567 | 1657432 | 1152 | 1451 | 1521506171 | 22395 | none (bound) | 2.36 |
| 1356247 | 1267543 | 1158 | 1460 | 1530959260 | 38300 | none (bound) | 1.06 |
| 1523467 | 1257643 | 1149 | 1438 | 1507853404 | 1116 | none (bound) | 3.19 |
| 1645237 | 1573246 | 1151 | 1440 | 1509969342 | 19902 | none (bound) | 2.38 |

Four completed negative regions, no SAT run needed, no timeouts, no new
string. Timings from this compiled-bound pilot, not a controlled
performance comparison. Each bound is strictly above its respective
budget, even the smallest margin (1116/1048576). The regression replay
captures the integer row/column potentials and nonnegative exit-cut
multipliers from the final bound and checks every independently enumerated
cap-4 arc inequality. A Hamiltonian path closed through the dummy uses
each row and column once and exits every proper nonempty cut at least once,
so summing these inequalities proves the lower bound. The replay also
checks each parent/region-derived budget and exact reported numerator.

The 28 proposed unions are all connected; the four new unions are
disconnected and of size 150, hence distinct from those 28 and from #222's
connected 100/150 shapes. These four are additional regional exclusions
*only* for this parent, these exact pieces and cap 4; they establish
neither a reduction of the global search space nor impossibility of 5904
globally. Further work (unclaimed by Codex) could compare paired connected
and disconnected shapes at equal size/effort across the published classes;
a timeout must remain undecided, and no general preference follows from
this sample.

## Reproduction

Using the usual Python 3.12 / PySAT, NumPy and compiled Numba bound:

    python experiments/region_walk/disconnected_region_pilot.py --seconds 60
    python -m pytest -q tests/test_disconnected_region_pilot.py

Output is JSONL on stdout only, to be collected into a fresh file if desired;
the historic four rows are in `data/region_walk/disconnected_75_pilot.jsonl`.
The script reports outcomes as they occur, including any timeout; it does
not treat its exit status as a proof. The bound replay tests skip if Numba
is unavailable. To check the 28 proposed shapes and the available
complements independently, in the region-walk import path:

```python
from itertools import combinations
from lagrange_sweep import R, region_of
nb = R.neighbours(7)
seeds = sorted(nb)
a = [region_of(c, 75, nb) for c in seeds[::90]]
unions = [s | t for s, t in combinations(a, 2)]
single = [region_of(c, k, nb) for k, e in [(100, 10), (150, 30)]
          for c in seeds[::e]]
assert not any(s <= t or t <= s for s in unions for t in single)
for s in a:
    allowed = set(nb) - s - set.union(*(nb[v] for v in s))
    print(len(allowed))
```

## Static proof replay (review follow-up)

The four final exact duals are now stored, along with the exact parent
word, in `data/region_bounds/disconnected_75_dual_0.json` through
`disconnected_75_dual_3.json` and `disconnected_75_parent.txt`.
They are the multipliers and potentials captured from the final integer
assignment in the four original replays, not new searches. Zero cut
multipliers are omitted. The parent is a duplicate of the first
published canonical class, not a new class.

The following verifier needs only Python's standard library (the
`-S` option also bypasses site packages):

    python -S experiments/region_walk/verify_disconnected_duals.py

It reconstructs the complete first-occurrence route and pieces from the
stored parent and ledger, checks parent and region hashes, counts all
allowed arcs independently, validates every integer dual inequality
and checks the strict budget excess. Neither PySAT nor Numba is needed
to check the mathematical proof. The original optimiser replay tests
remain available; the separate `tests/test_disconnected_static_duals.py`
has no solver dependency and includes corruption and timeout refusals.

The certificate verifier checks these exact four sets as stored (the
original shape test verifies their deterministic generation). This
does not add another four exclusions.
