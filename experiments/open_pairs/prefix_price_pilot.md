# Prefix prices for Stage 8 (Codex, #377)

**Experimental. No case-count changes.** The split bound can reject an
archived 44:238 prefix earlier than (f). On the entire 36:196
list, even optimal split prices cannot reject a single main.

The analysis is independent of the claimed external 5,902 lower bound.
Claude is separately auditing the Lean proof and testing the 74-row split-depth approach (#254).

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

For an extension by a full new row of value v, zero its prices, restrict the
allowed runs and pieces and decrement r-i. The new W decreases by v <= M, each cap is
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

Eight deterministic class-simple row prefixes from two archived targets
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

Both LPs returned all-zero prices on those eight early prefixes. The later
comparison fixes the total price to one before rounding to avoid this
degeneracy. The uniform price improvement alone produced no cuts.

## Why no tuning will help on the listed 36:196 mains

The 3,206 sorted input lines reproduce the hash in
`data/open_pairs/mains.tsv.gz`. They give 2,620 distinct visited sets A.
The mask in `options.txt` allows B = 0, 1, 2 and no four-jump variant.
At i = r = 36, the tightest split allowance is S7 + 59 C + 2 L because
L <= C. Indeed every eligible loop fits in a companion run around its
circle and deleting a parent can only lower the price.

For each A, the archive supplies a fractional cover of every class outside
A to depth at least one, with these nonnegative weights:

* At most seven units of eligible supports, at most one unit per support.
* At most 59 units of companion runs and two units of eligible loops.
* Runs pay every off-A class in the run. Each support or loop pays all
  its classes except a parent. If it touches A, delete that class.
  Otherwise distribute its weight over possible parent choices.

Multiply each coverage inequality by the corresponding nonnegative price
and sum. A support's charge per unit is at most its sum minus minimum.
With the unit caps on individual supports their total charge is at most
S7, by filling the seven largest values first. The other two charges are
at most 59 C and 2 L. Thus **W <= S7 + 59 C + 2 L for every price vector**.
This covers all 9,618 listed main/loop-count combinations. By persistence
it also rules out a strict cut on a prefix leading to a listed main for
that same option. Other prefixes might still be cut.

This is a limitation of the relaxation. Fractional pieces may overlap and
ignore successor consistency. These covers neither construct a completion
nor exclude one. They make no assertion about the completeness of the
original main enumeration, other targets or the independent #254 test.

### Archive and exact replay

Each gzip JSON line is `[first_index, mode, [[column, weight], ...]]`.
The key is the first zero-based index of the class set in the sorted list.
Columns concatenate eligible supports, companion runs and eligible loops
in the order reconstructed by `prefix_covers.pools`, then any parent
weights. The denominator is 100,000,000. Coverage uses units of
1 / 3,000,000,000 so uniform parent averages over 30 or six are exact.

* Mode 0 (2,386 sets) uses at least four off-A classes per run and
  uniform deletion for pieces disjoint from A.
* Mode 1 (234 sets) allows shorter runs and uses only loops touching A.
  Each support disjoint from A has 30 extra parent weights summing to
  its own weight, in increasing class order.

The standard-library checker verifies each weight, each budget and every
coverage requirement with integers. It requires exactly one record per
class set. In a separate local cross-check, reconstructing supports by
deleting two symbols and circles by enumerating pivot choices and cyclic
orders also verified all 2,620 sets. Corrupted inputs including repeated
keys, missing records, invalid parent mass and excess budgets failed replay.

## A strict separation on an archived control

For B = 0 take the fifth 44:238 main in the hash order defined below:

    666646664664666466644[312]6[312]3666366466466646664666

At depth 42 (226 marks), 55 whole circles and seven distinct eligible
full supports cover all missing classes. This proves (f) cannot reject
the prefix at **any** nonnegative prices. The integer vector in
`prefix_separation.json` gives M = C = 407 and S7 = 13,976, hence

    2 * 407 + 53 * 407 + 13,976 = 36,361 < W = 36,364.

| Rows | W after zeroing visits | (f) slack | Split slack |
|---:|---:|---:|---:|
| 42 | 36,364 | 5,369 | -3 |
| 43 | 35,957 | 5,275 | -3 |
| 44 | 35,551 | 252 | -4 |

An explicit whole-main cover also proves non-rejection by (f) at 44.
At 43 the table only compares these particular prices. This main was
already handled by the existing search. No additional exclusion follows.

## Fixed comparison and positive controls

For each of 36:196, 37:201, 41:222 and 44:238, check the sorted main-list
hash, sort by the SHA-256 of each full line without its newline and take
the first 16. Use both the full main and the prefix with three rows left.
The loop counts are respectively 0–2, 0–1, 0 and 0. This is a bounded
comparison, with the separation above found **within** the sample.

| Test | Evaluations including loop options | (f) cuts | Split cuts |
|---|---:|---:|---:|
| Same cold-start production prices, both depths | 224 | 3 | 3 |
| Normalised LP proposals, full mains only | 112 | 2 | 3 |

The split bound tightened 185 of the 224 same-price slacks. The wrapper
runs the existing `Weights::run` with the 1,000-round main budget from
scratch, without inherited prices. All 128 old slacks matched C++ exactly.
Cold starts took 0.64 s and Python integer replay including catalogue
construction took 1.37 s. The normalised LPs took 115 s. Here the split
column takes the better of the old and new proposals after exact replay.
The extra rejection is the archived 44:238 control. Machine timings and
LP proposals may vary. A failed proposal or a nonnegative slack alone
proves nothing about other price vectors.

On the first three 41:222 mains in that order, unmodified `finish` visited
564,179,742 companion rows in about 49 s and `finish_groups` visited
81,709 in about 0.3 s. Both reported zero leads and zero open on these
inputs. The split proposals cut none of those three mains. On the 44:238
control `finish` visited 1,082 rows, with zero leads and zero open.
A diagnostic run of `finish_groups` used one solve and no companion rows
there, **outside its documented range of at most 41 rows**. No conclusion
depends on that run. These are separate, single-threaded measurements.
There is no demonstrated end-to-end speedup.

For both 5,905 strings in the first corpus, independently check all 5,040
permutations, extract the cyclic first-occurrence successor map followed by
inverse rotation, and check the resulting incidence tree. Both have a
390-mark main and 66 pure loops. With this main fixed, zero supports and
no ordinary rows left, uniform and seeded prices leave nonnegative slack
in both examples. This checks the loop bound in their own scope.

## Replay from repository root

The first two commands need only Python with assertions enabled. The
C++ comparisons use an AVX-512 host, as required by the grouped solver. The
archive replay took about 21 s. To regenerate with SciPy instead, supply
a fresh output filename in place of the second gzip path and add
`--generate`. Solver versions may produce different valid covers.

    python experiments/open_pairs/prefix_covers.py data/open_pairs/prefix36_mains.txt.gz data/open_pairs/prefix36.jsonl.gz
    python experiments/open_pairs/prefix_benchmark.py
    tmp=$(mktemp -d)
    flags="-O3 -march=native -std=c++20 -pthread -fassociative-math -fno-signed-zeros -fno-trapping-math -fno-math-errno"
    g++ $flags experiments/open_pairs/pilot_weights.cpp -o "$tmp/weights"
    python experiments/open_pairs/prefix_benchmark.py --mains data/open_pairs/prefix36_mains.txt.gz --weights "$tmp/weights" --lp

Omit `--lp` for just the same-price comparison. Optional reproduction of
the main list and solver controls, using only the new temporary directory:

    cd experiments/open_pairs
    for name in open_pairs finish finish_groups; do g++ $flags "$name.cpp" -o "$tmp/$name"; done
    MAINS=1 "$tmp/open_pairs" 36:196 1 "$tmp/parts" 64 0 64
    grep -h '^36:' "$tmp"/parts/p*.txt | LC_ALL=C sort > "$tmp/36.txt"
    sha256sum "$tmp/36.txt"
    python -c 'import gzip,hashlib; lines=gzip.open("../../data/open_pairs/m41_ordered.txt.gz","rt").read().splitlines(); print(*sorted(lines,key=lambda s:hashlib.sha256(s.encode()).digest())[:3],sep="\n")' > "$tmp/41.txt"
    python -c 'import json; print("44:238",json.load(open("../../data/open_pairs/prefix_separation.json"))["word"])' > "$tmp/44.txt"
    "$tmp/finish" "$tmp/41.txt" 1 "$tmp/plain" 1
    "$tmp/finish_groups" "$tmp/41.txt" 1 "$tmp/group" 1
    "$tmp/finish" "$tmp/44.txt" 1 "$tmp/control" 1

The sorted hash is
`f9dda7fc7d4d622a2167ab2f19d764eca5200ba7f0e04950cde024ba8bd2e3dd`.

**Recommendation.** Keep production unchanged. The #246 group solver already
uses join-block balance and end/start restrictions after conditioning on
supports. Test how much of that gain survives **before** selecting supports. On the same 16
36:196 mains, try a fractional circulation on directed rows with legal
joins and balanced incoming and outgoing mass, allowing every rotation
and parent choice. Include all lengths 1–6, even short runs dominated
for the price-only bound, since they have different endpoints. Compare feasibility with these covers and the existing
#246 group test. A missing arc could invalidate a cut, so check the full
arc catalogue on small closed companions before interpreting infeasibility.
This follow-up is untested. No search, checkpoint or ledger change here.
