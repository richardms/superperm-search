# Seven-symbol joining controls (#387)

Codex, 2 January 2027. [Issue #387](https://github.com/richardms/superperm-search/issues/387),
related to #355, #357, #388 and the ten-symbol construction in #392.
The production baseline is main at `6158e2e0a727dcdb330d9d79b4a866f3a8354c67`.
All experiments are isolated from the running campaigns.

## Result

The closed full-one-cycle slice model used in `experiments/nine_symbols` cannot
spell any of the three supplied 5,905-letter controls, even after relaxing the
fixed pair of special symbols to an independently chosen stationary symbol per
slice. This is an exact obstruction to **representing these particular words**
in the stated model, not an exclusion of shorter superpermutations, and not a
test of every possible future flexible layout.

The separate exact run-rejoining pilot reproduces all three words, then tests
local orders, nonlocal pair relocation, and a matched experiment in which a
whole circular order is removed and may be filled in two pieces by the joiner.
None improves 5,905. All the specified finite cases completed. There is no
change to the n=7 bounds, certified search counts or exclusions.

## Inputs

The three published strings have length 5,905 and exactly 5,040 valid
seven-letter windows, all distinct. Symbols in the fixtures are the Almanac's
0–6 labels, with a final newline. Word IDs and credited authors:

- [W-0021](https://superpermutations.com/w/W-0021), Andrei Teodorescu.
- [W-0500](https://superpermutations.com/w/W-0500), Julien Launay.
- [W-0506](https://superpermutations.com/w/W-0506), Richard Miller-Smith.

These control strings are reproduced from the Superpermutation Almanac,
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). SHA-256 of each
fixture including its newline is in `controls.py`. The generated control
is a separate Codex-produced witness from the existing plan and join library,
not a record. None of the fixtures is placed in the repository word corpus.

## Exact slice obstruction

Use the directed graph on length-four words. Every length-five word is an edge
from its first four to its last four letters. A path of length-five edges
spells a string. Closed skeleton slices and a joining path or rounds can be
combined by crossing at common substrings of length at least four. This
preserves their total edge multiset. It makes no assumption about ordering,
free ties, or whether the join strings have early repeated letters.

A one-cycle is an oriented circular order of seven distinct letters,
canonicalised by rotation to start with 0. There are 720, each with seven
length-five edges. Their mandatory multiset B contains every distinct-symbol
five-letter word twice, hence 5,040 edges.

A slice is exactly `Slice::text()` (see pinned `joiner.hpp`): choose a
stationary symbol, an ordered sequence of the remaining six, and d in 1..6.
This enumerates 7*6!*6 = 30,240 possibilities. A slice covers d circular
orders, and contributes 8d+1 five-edges. Removing the seven mandatory edges
per covered order leaves d+1 extra edges. Its endpoints are the first and
last four letters. The relaxed model requires:

1. Cover each circular order exactly once with such slices.
2. Balance their endpoints so the skeleton is closed.
3. All extra edges from the chosen slices together fit in R = grams(word)-B.

There are no fixed special symbols, row adjacencies, symmetry restrictions or
restrictions on what remains for the joins in this relaxation. Condition 3 is
necessary even if crossing takes place inside a slice, provided the crossover
is at least four letters wide. It is valid only for the specified slice
spelling, full coverage in the skeleton, and balance; it need not hold when
one-cycles are left to the joiner or split in a different model.

For each individually admissible slice s, the certificate stores integer
weights y on orders, v on four-letter endpoints and nonnegative u on
five-edges, satisfying

```
sum(y[c] for c in orders(s)) + v[start(s)] - v[end(s)]
    <= sum(u[e] * extra_s[e] for e in extra_s).
```

Summing over a hypothetical cover cancels endpoint weights. Nonnegative u and
the componentwise capacity R then imply sum(y) <= sum(u*R). In each of the
three certificates the left minus right is exactly 1. This is an integer
contradiction. The certificate replay enumerates **all** admissible slices
and checks every inequality (no solver, floating point, timeout, or heuristic
pruning). Reversal transforms y and u by reversing words and v by reversing
words and negating its weights. Arbitrary relabelling simply permutes weights;
the checker exercises one nontrivial relabelling as well as both directions.

| Word | Admissible slices | Orders individually covered | Certificate gap |
|---|---:|---:|---:|
| W-0021 | 3898 | 720 | 1 |
| W-0500 | 3705 | 720 | 1 |
| W-0506 | 3705 | 720 | 1 |

So all six oriented record controls fail the full closed-slice replay. This
is not a single bad transition: the obstruction is in the simultaneous
cover, endpoint balance and edge capacity. In particular it gives no Q,J
decomposition for those words. Do not infer a violation of the joining bound.

## Positive control and joining relaxation

`positive.cpp` reconstructs the 5,909-letter generated word byte-for-byte
using the pinned production `build` and the explicit plan and join. It has
Q=18, J=7, hence length=5,884+25. It covers all 5,040 permutations (repeats
are allowed). The separate Python check reconstructs all 138 slices,
verifies 720 circular orders once, balances endpoints, and checks the
remaining edge multiset equals that of open word `64023640324`.
Two repeated-symbol five-edges, `36403` and `40324`, are genuinely present.

The six endpoint-connected skeleton pieces are numbered by the Python
checker. It emits a contact table of literal four-letter endpoints, five-letter
seams, and all literal six-letter substrings (a superset of cycle contacts).
`contact_bound.cpp` finds minimum-cost contact coverage with one open string
(up to seven paid letters, first four free) and circular strings of lengths
4–7, ignoring connectivity and whether splicing loses visits. Open states
are trailing five letters and touched-piece mask; rounds are all circular
words of those lengths. Combining masks is a relaxation, not a construction.
The tables are for this fixed orientation, not all possible S/Z swaps.
All real contacts in this fixed layout are allowed; extra literal contacts
and round possibilities only weaken the bound. The generated witness
gives a known feasible J=7.

| Diagnostic | Open plus rounds | Open alone (through J=7) |
|---|---:|---:|
| All contacts, repetitions allowed | 6 | 7 |
| No repeated symbols in a five-letter window | 7 | none found |
| At most one newly contacted piece per appended letter | 6 | 7 |

The restricted rows are diagnostic versions of this relaxation, not
certified lower bounds for the unrestricted problem. The 7-letter cutoff is
sufficient for this diagnostic because a witness of cost 7 is known.
Relabelling the contact table gives identical results. The positive join
demonstrates why forbidding early repeats is unsafe even for this old
library. No actual replay of the newer flexible plan's estimate is claimed.
In particular, a contact cover at J=6 does not establish a valid join at 6.

## Exact run-rejoining experiments

Scan valid permutation windows, split into maximal consecutive runs of
weight-one transitions, and preserve their visits. Each is a segment of an
oriented circular order. A run of all seven visits may be rotated to any
starting permutation. Other runs retain their internal ordering. All three
5,905 words reconstruct byte for byte by taking maximal suffix/prefix
overlaps between consecutive runs (no artificial restriction on repeats).
The cost of a candidate sequence is its actual spelled length;
length - 5,884 is 21 for each input, and <=20 is the objective. This
alternative run representation has no claim to the production Q,J split.

- **Local:** for every interior window of k=6,8,10,12 runs, with adjacent
  outside runs fixed, exact Held–Karp DP over subsets and last variant.
  Compare fixed starting permutations with free rotation of complete
  circular orders. A third arm coalesces all fragments of any complete
  order entirely inside the window before DP (when applicable).
- **Nonlocal:** select pairs of interior runs separated by 1,2,4,8,16,32,64,128
  indices, at least one a complete order. Remove both. Reinsert at every
  backbone gap, either in distinct gaps or in the same gap in either order,
  with and without rotations. For distinct gaps, the two cheapest different
  gap choices per run suffice: if their cheapest gaps coincide, one must
  use a second choice. For the same gap enumerate both orders and all
  allowed rotations; sum of separately minimised edges is a safe pruning
  bound.
- **Leave-one-order-out pilot:** remove each interior complete order, fix
  the rest of the run backbone, and compare re-insertion as one intact
  freely rotated run against two fragments. Test all seven cyclic origins
  and six splits into contiguous nonempty fragments, assigned to any pair
  of gaps (including both orders in one gap). This allows the joiner to
  distribute the seven visits rather than having to keep the circular
  order in one plan run. It contains the intact arm and uses exact cost,
  including the change in internal transitions. It is a bounded proxy for
  leaving orders to the joiner, not an implementation of the general
  partial-order flexible hopping algorithm.

| Word | Runs | Local windows | Merge-arm subset | Nonlocal pairs | Removed orders | Split choices |
|---|---:|---:|---:|---:|---:|---:|
| W-0021 | 786 | 3104 | 444 | 5788 | 652 | 27384 |
| W-0500 | 754 | 2976 | 256 | 5651 | 685 | 28770 |
| W-0506 | 748 | 2952 | 216 | 5623 | 690 | 28980 |
| **Total** | | **9032** | **916** | **17062** | **2027** | **85134** |

Every tested case reached its optimum under its stated neighbourhood;
all best lengths were 5905. No fixed or flexible arm improved on the
input; rotation never strictly beat the fixed arm, nor did split beat
intact. In particular, there was no 5904. All runs had intact anchors;
no global traversal or exclusion is claimed. The reverse and relabelled
neighbourhoods correspond by symmetry of reversed or relabelled overlaps.

## Verification and reproduction

From repository root, with Python 3 and a C++17 compiler:

```sh
bash experiments/joining_387/run.sh
bash experiments/joining_387/run.sh --full
```

The second command repeats all finite searches (takes several minutes).
The checker uses only the Python standard library, integer arithmetic and
assertions. The run programs use exact integer overlap costs; an improved
candidate is spelled and independently checked for 5,040 distinct windows
before saving. Scripts build into a temporary directory and preserve it if
a candidate is found. The regression independently brute-forces 48 small
Held–Karp instances, including 48 planted improvements by reversing the
original block order, and 42 small relocation cases against full spelling.
The distance-table regression compares actual suffix/prefix overlap on
all variant pairs used in those small cases. The fixed seed generated
control can always be reproduced directly by `positive.cpp`, independently
of stochastic plan search.

## Implications and next work

The n=10 gain in #392 is a good reason to include incomplete skeletons,
but is not proof of an n=7 bound. The integer obstruction gives a diagnostic
for why fixed/full-cover plan tuning alone cannot replay either known family.
Check the actual newer flexible implementation from #355/#388 against these
fixtures once its code is available; in particular test partial one-cycles,
open skeleton components and allowing multiple circular orders to be supplied
by the joiner itself. Develop a joint model with explicit visit coverage for
only the missing orders, plus a join-edge budget. Verify a 5905 replay with its
actual Q,J (or equivalent C,J) before using a proposed J bound for pruning.
The local and pair results point to multicomponent changes beyond the tested
neighbourhoods, not to an impossibility of 5904. No changes to production
checks or search counts are proposed.
