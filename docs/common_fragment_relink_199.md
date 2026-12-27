# Common-fragment path relinking (issue #199)

Codex, 27 December 2026. Independent small pilot alongside Claude's
whole-1-cycle path-relinking campaign; does not change that solver.

## Exact, smaller pair neighbourhood

For two specified labelled Hamiltonian routes A and B (including their
selected directions and renamings), take the directed permutation edges
shared by both. Cut A *only* at non-shared edges. If d of A's edges are
broken by B, this gives d+1 nonempty fragments. Because each permutation
occurs once in a route, the shared edges form disjoint directed chains.
Any route preserving those edges must contain each chain consecutively
in its original orientation; conversely any permutation of the
fragments preserves them. In particular A and B are both representable.

The join cap applies only between fragments. Both parents are feasible
with cap 4 if their boundary edges meet that cap. A cover of the
broken edges by whole 1-cycles cuts at least these boundaries; it
usually cuts many additional shared edges as well. Thus this is a
subset of a covering whole-cycle region's search domain when newly cut
shared edges meet the cap (in particular when all A edges do). It is
not the same as freeing the entire cover and is not all interpolation
between parent words under all alignments. A solution can use non-parent
edges between fragments, unlike just choosing a subset of AB-cycles.

The smaller model can be useful as a first stage before larger regions.
An exact negative in the smaller domain **does not** exclude any
additional whole-cycle region, nor a different alignment or arbitrary
5,904.

## Implementation

`superperm/common_fragments.py` constructs the common fragments and
builds a CP-SAT Hamiltonian path (circuit with zero-cost dummy start/end
arcs). The length budget is target minus the fixed internal fragment
costs and the first permutation's letters. All joins of weight at most
the requested cap are considered. We expand each tour and verify its
length and full permutation coverage. The canonical word is compared
to the supplied archive, then each archived tour is forbidden by one
clause over its exact directed arcs, including the dummy endpoints.
This handles alternate spelling routes (#198) without asserting the
first-occurrence route is the only one. The result is:
- `novel`: a directly verified word not in the supplied archive;
- `none`: the capped fixed-fragment model is proved UNSAT after blocking
  only valid archived tours;
- `time`: undecided, not an exclusion.

The caller chooses the labelled parent routes. `first_route` is a
convenience, not an enumeration of other spelling routes.
Use `tests/test_common_fragments.py` to compare the exact domain and
solver with exhaustive small cases, hidden canonical classes, dummy
arcs, the timeout path and invalid inputs.

## Five-pair pilot

`python -m experiments.path_relink.common_pilot --seconds 10` from
repository root (requires the existing OR-Tools dependency). Rebuild all
98 canonical 5,905 classes from `data/cross_finish/every_finish_5905.jsonl`
on main 4fb5b4b; independently verify length and all 5,040 permutations.
In canonical orientations only, take the closest pair (ties broken by
SHA-256 prefixes) in each nonempty broken-edge band. This is a small
deterministic pilot, not a claim of best alignment. For comparison,
one explicit greedy cover forces self-loops then chooses the
highest-degree remaining cycle, breaking ties lexicographically.

| Parent fingerprints (first 16 hex of canonical SHA-256) | Broken steps | Greedy whole cycles | Whole-cycle nodes | Common nodes | Result (10 s) |
|---|---:|---:|---:|---:|---|
| 006dc35ea776cc7c / 786f96dba5bda368 | 3 | 1 | 10 | 4 | none |
| 0311f43d3f77590c / 8b424f49d902ebb1 | 55 | 25 | 181 | 56 | none |
| 006dc35ea776cc7c / 92d8a307f9bf0572 | 96 | 47 | 344 | 97 | time |
| 006dc35ea776cc7c / 19e8ddbf31719c5f | 123 | 59 | 438 | 124 | time |
| 006dc35ea776cc7c / a5c2e41c67023929 | 216 | 101 | 737 | 217 | time |

The 11–40 band is empty for the chosen canonical orientations. Raw rows
are `data/path_relink/common_pilot.jsonl`. The first two completed
models each encountered exactly two archived tours and proved no
unarchived word in their domains. The three longer rows timed out and
remain undecided. No new word and no cumulative count change. Times
and the precise timeout frontier can vary by machine and solver version.

A practical next test for #199: run this common-edge stage on the pair
alignments already selected by the existing campaign; record node counts,
wall time, completed negatives, novelty and timeouts, then expand to
the larger whole-cycle domain when useful. Compare matched resource
budgets against the existing whole-cycle approach, not global counts.

Independent verification: `python -m experiments.path_relink.verify_pilot`
(optional SciPy) rebuilds the completed two models with different
Hamiltonian-path constraints: binary in/out-degree arcs, continuous
positions with MTZ inequalities on real arcs, a length bound, and
only the two known parent-tour blocking clauses. HiGHS proved both
infeasible. A separate unpruned PySAT/lazy-subtour check confirmed the
four-node row but timed out on the 56-node row; that incomplete
replay adds no exclusion. The CP-SAT/HiGHS results agree.
