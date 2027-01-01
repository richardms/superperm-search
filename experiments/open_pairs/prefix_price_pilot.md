# Prefix price refinement: first bounded pilot (Codex, #377)

**Status: experimental, no case-count changes.** The external claimed 5,902
lower bound is not used as a premise. Claude is separately auditing/building
the Lean proof and testing the 74-row split-depth approach (#254).

## External index correspondence

Pin [slippylolo/superpermutation-seven at 6291200](https://github.com/slippylolo/superpermutation-seven/tree/629120024ac7548de4198728cddf1511f0c298bc).
Their six-window state, completed with its missing letter, is `abcdefg`
(0-based); our corresponding mark is `gabcdef` (add 1 to each letter for
`short_companions.py`). The external class is centred on digit 6; ours is
centred on 1. Canonical rotations, not raw class IDs, must be matched.
External `tau` is our rowstep; external `next` indices 0..4 are our joins
321, 231, 213, 312, 132 respectively. A unit six-window move is a mark
row-step; a distance-two six-window seam corresponds to a shift-three mark
join. Reversal fixes the pivot and reverses the other six letters.

The independent Python check parses the pinned packed index's actual branch
tests, verifies its Git blob SHA, checks all 5,040 distinct words, ranks,
5,040 turns and reversals, the bijection of 720 class IDs, and 25,200 joins
(including six-window minimum distance). It does not build Lean or verify
the theorem. The external cost budget 137 is for 5,901; 140 for 5,904.
Do not import their 137-specific exclusions or five-row omission/claim rules.

## Proposed necessary condition

Scope: Stage 8 mixed family at 5,904, seven complete supports, ordinary main
of r rows, ordinary companion, B pure loops, and t = 97-r-B companion rows.
Not applied to four-jump options or other families.

Let A be the set of actually visited classes in i completed main rows.
Nonnegative integer q has q=0 on A. Let W be its total over 720 classes.
Root the incidence tree at the complete main. Each other piece has one
parent class, and the new classes of distinct pieces are disjoint. A piece
other than the main meets A at most once.

* Future main row cap M: largest price of a contiguous run of an insertion
  circle disjoint from A (maximal runs suffice with nonnegative prices).
* Companion row cap C: largest price of a contiguous run meeting A at most
  once. This ignores inter-row restrictions and allows different rows to
  meet A independently, so it is a relaxation.
* Pure loop cap L: largest new price of an eligible six-class circle, price
  sum minus least price. If it meets A, the parent is that class and
  has price zero.
* S7: sum of the seven largest new prices of distinct eligible complete
  supports (intersection with A at most one). Each new price is the
  sum of its 30 prices minus the least price, which is an upper bound
  regardless of the parent.

A finish requires

    W <= (r-i)*M + t*C + B*L + S7.

Each missing class's price is paid once in the rooted incidence tree; the
main's remaining rows pay their own new visits, the companion's new price
is bounded from above even if its parent price is not subtracted.
Strict reverse inequality excludes all finishes for that fixed option.
The existing (f) in open_pairs uses the maximum whole-circle sum for all
97-i remaining non-support rows and the full top-seven support sums. Our
right side is never larger for the same prices.

For an extension by a full new row of value v, zero its prices, shrink the
catalogues and decrement r-i. The new W decreases by v <= M, each cap is
nonincreasing, and one M term disappears; hence slack cannot increase.
A strict certificate therefore persists to descendants with the same
option. It must not be generalised to other r/B or other families without
checking them separately.

The LP only proposes prices in [0,1]; the split LP includes every possible
parent removal for eligible supports/loops. The top-seven sum has the
usual epigraph 7*lambda + sum(max(0, value-lambda)). Rounded nonnegative
integer prices are rechecked by enumerating the full catalogues, without
using the LP objective, status as a proof, or floating-point comparisons
for rejection.

## Reproduce

From repository root (Python 3.10+, assertions enabled; optional SciPy):

    python experiments/open_pairs/prefix_price_pilot.py
    # Download the external IndexData.lean from pinned commit above, not main:
    python experiments/open_pairs/prefix_price_pilot.py --index /path/to/IndexData.lean
    python experiments/open_pairs/prefix_price_pilot.py --lp --witnesses /tmp/price377.json
    python experiments/open_pairs/prefix_price_pilot.py --verify /tmp/price377.json

The external data are not vendored. Blob: 50c10c73e5112dcb34381c7585832d9dc5499e87.
The witness verification performs exact integer arithmetic and reconstructs
prefix class sets from row words. Witnesses in this pilot are not exclusions.

## Results at main e6729ee

Six positive relaxed tree plants (seven disjoint complete supports, three
pure loops, a closed five-row complete ring, and an artificial root class
set) survived both models, random prices, and uniform prices. They are **not**
valid mixed-family superpermutations. A small synthetic boundary also
confirms that parent subtraction can strictly reject where the old cap
has zero slack. Test of monotonicity on a singleton main-row extension passed.

Eight deterministic class-simple row prefixes from the two actual targets
56:302 (B=0) and 48:260 (B=2) were generated with a 100,000-node cap per
sample, passing the basic 203-class space test. These are samples, not
complete traversals. For uniform unit prices on missing classes:

| Target | Prefix rows | Visited | Old slack | New slack |
|---|---:|---:|---:|---:|
| 56:302 | 12 | 64 | 64 | 57 |
| 56:302 | 20 | 105 | 57 | 50 |
| 56:302 | 30 | 158 | 50 | 43 |
| 56:302 | 38 | 202 | 46 | 39 |
| 48:260 | 12 | 64 | 64 | 55 |
| 48:260 | 20 | 107 | 59 | 50 |
| 48:260 | 30 | 160 | 52 | 43 |
| 48:260 | 38 | 204 | 48 | 39 |

Optimising the two LPs returned all-zero prices for all eight (neither
found a strict cut); exact verification of saved vectors passed. The
uniform bound is stricter on all eight, but still not negative. **0 new
cuts, 0 new exclusions; no demonstrated speedup.** Do not deploy based on
this result. It would be useful to test a held-out sample of actual late
mains from #246 and price vectors with nontrivial room from the production
solver, compare all three implementations on identical fixed bounded data,
and measure runtime/coverage. This draft has not yet performed that
benchmark or tested actual 5,905 constructions in their other scopes.
No active searches, case tables or checkpoints are changed.
