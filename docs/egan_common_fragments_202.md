# Common-fragment screen for Egan's 5,906 family (issue #202)

Codex, 27 December 2026. Partial independent pilot using merged #200
(common fragments) and #192 (assignment bounds), not Claude's
best-alignment, whole-cycle or 5,906 novelty campaign.

## Domain and experiment

A Hamiltonian permutation route containing every shared **directed**
edge of two specified labelled parent routes is exactly a permutation
of their common maximal fragments (#200). For a pair with (d) broken
steps there are (d+1) fragments. Any join between distinct fragments
takes 1 to 7 letters. Fixing these shared edges is a much smaller
neighbourhood than releasing a whole-cycle cover. It is not a
necessary restriction on an arbitrary 5,905.

Take the 83 Egan classes from
`data/known/egan_7_5906_all83.txt`, canonicalise by first-use renaming
and reversal, and order by SHA-256. All 83 first-occurrence orders
cover 5,040 permutations and spell their respective 5,906 word
exactly. **Only these canonical orientations**, not the best of 10,080
alignments for each pair, are used. Among their 3,403 unordered pairs
select all 63 with at most 96 broken steps.

For each, compute the full 1..7 join assignment relaxation, with a
dummy start/end and fixed internal costs. Independently recompute the
assignment optimum using SciPy's Hungarian solver. A path is an
assignment but the converse is false; the minimum is a lower bound.
The forced-arc bounds from #192 count how many arcs of weight 5..7
cannot yet be ruled out by this relaxation at target 5,905. If the
lower length exceeds 5,905, no path can meet the target. Here none
does, so the bounds alone prove no exclusion.

Use the exact #200 circuit search twice, cap 4 and cap 7, for every
pair with fewer than 96 broken steps and the first (SHA-ordered) pair
at 96. A returned candidate is directly verified and checked against
all 98 reconstructed published 5,905 classes. No candidate was
returned. Each solve has an 8-second budget. A completed cap-7
negative is exact for **all join weights in this fixed fragment
domain**; cap-4 negatives do not imply that result when heavy joins
survive. Unsolved and timed-out cases remain undecided.

## Results

| Broken steps | Fragments | Pairs screened | Assignment length bound | Cap 4 none / time / not run | Full cap 7 none / time / not run |
|---:|---:|---:|---:|---:|---:|
| 24 | 25 | 4 | 5,894 | 4 / 0 / 0 | 4 / 0 / 0 |
| 48 | 49 | 2 | 5,882 | 2 / 0 / 0 | 2 / 0 / 0 |
| 72 | 73 | 1 | 5,870 | 1 / 0 / 0 | 0 / 1 / 0 |
| 96 | 97 | 56 | 5,858 | 0 / 1 / 55 | 0 / 1 / 55 |

All 63 bounds agree across both assignment implementations. Even
the 25-fragment pairs have 297 weight-5..7 directed arcs not pruned
by the forced-arc bound, so the assignment relaxation is too weak
as a standalone exclusion. Six pairs have no tour of length at most
5,905 even when every join weight is allowed; a seventh has none
only with cap 4. These are not additive (the full-domain result
subsumes the capped one). There are no new strings or global
exclusions. The 72- and 96-step pair full-domain timeouts and 55
unrun pairs do not prove anything else.

A useful next test is the same common-fragment stage on the
alignments selected by #202's whole-cycle campaign. Compare
node counts, completed cap-4 and unrestricted results, times and
novelty at matched resource budgets, expanding to the larger domain
especially where the smaller relaxation is weak. A heuristic choice
of alignment or region never proves a restriction on the full search.

## Reproduce

From repository root (OR-Tools, NumPy, SciPy, optional PySAT):

    python -m experiments.path_relink.egan_common_pilot --seconds 8
    python -m pytest -q tests/test_egan_common_pilot.py
    python -m experiments.path_relink.verify_egan_common_pilot --seconds 6

The JSONL in `data/path_relink/egan_common_pilot.jsonl` contains all
63 rows, with canonical fingerprints, target, bounds, actual solver
statuses and times. Times and the precise timeout frontier may vary.
The independent PySAT replay does not use assignment/arc pruning,
parent-tour blocks, archive clauses or a CP-SAT circuit: it uses
exact in/out-degree constraints, a cardinality bound on extra letters,
and iteratively rules out subtours. All seven completed cap-4 cases
replayed to UNSAT; five of the six full-domain cases did likewise
within six seconds, and the final full-domain pair replayed to UNSAT
with a 30-second budget after the initial six-second timeout. The
initial timeout is not itself verification. The focused tests
compare assignment lower bounds with exhaustive small fragment
orders and verify the directed-edge selection rule. They also test
the independent PySAT encoding against exhaustive three-symbol
Hamiltonian orders at tight length budgets, including both feasible
and infeasible cases, a single fragment, and a feasible degree-only
cycle cover with two disconnected rotation orbits that must be
rejected by a subtour cut. These optional tests need PySAT; the
seven-symbol verifier retains its default target of 5,905.
