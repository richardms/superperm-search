# Protecting coverage while regrowing a path

## Question and setup

Does ranking partial paths by their remaining ways to cover every ring improve the odds of a finish at 5,904? The [double-edit study](map_double_edits.md) produced 35 paths of score 23 that could cover each ring individually but failed the exact test. They are the first 35 entries of its ordered score-23 list. Combine those with the 250 starts from the [second family](map_second_family.md). Exclude rediscovery of any of those 285 spellings, including reversals.

For each start remove 20 or 31 rows at one end. Do this separately in both directions. Fix the other end, including the changes made to it by the earlier experiment. Reset the exposed join before trying all three- and four-letter joins and all new row lengths from one to six. Grow at most five rows beyond the original length. Reject a collision with the main or a prefix unable to reach score 20 even with one more point per remaining row.

At each depth keep 16 paths under each of two rankings. The tie breaker is a deterministic function of the start, direction and extension. The first ranking uses only the score. The second uses

    12 × score − 32 × uncovered rings − 2 × rings with only one option.

This is a soft preference. A ring with no options now might still be visited by a later main row. Neither the rank nor a discarded branch provides an exclusion. The two policies share the width and depth limits. Actual expansion counts and exact solver work differ.

## Keeping track of options

Count individual loops and whole 3-cycles. A piece can meet the growing main at most once in the tree model. At first contact remove it if every possible reading requires the entry used by the main. At a second contact always remove it. For each removed piece decrement counts on the untouched rings and track zero and one as separate cases. Do not charge a missing ring after the main takes it.

Reconstruct the ordinary solver's full active set independently at the initial cut and for every retained, distinct non-seed candidate of score 20 through 25 in each run. Assert agreement on every piece, each ring count and the number of whole 3-cycles. At score 20 the individual test counts only free loops. Above 20 require at least one possible covering piece per untouched ring and enough whole 3-cycles and space for the score. These are necessary conditions for the ordinary finish. Run the ordinary solver on all checked candidates, including those failing the screen.

## Observations

| Cut | Rank | Expansions | Candidate checks | Distinct passing paths | Starts with a pass | Distinct paths reaching 60 or fewer components |
|---:|---|---:|---:|---:|---:|---:|
| 20 | Score | 5,920,735 | 46,317 | 3,583 | 285 | 292 |
| 20 | Coverage | 6,529,568 | 48,369 | 15,660 | 285 | 1,535 |
| 31 | Score | 9,407,292 | 35,656 | 2,183 | 122 | 225 |
| 31 | Coverage | 9,833,604 | 25,278 | 8,018 | 211 | 858 |

Expansions count valid extensions before beam selection. Checks remove duplicate spellings up to reversal within each start, direction, cut and ranking. Distinct passing paths additionally remove duplicates across starts and directions. Across both cuts, score alone gave 5,015 distinct passing paths and coverage gave 16,349. They shared 3,858, leaving 17,506 in the union. Coverage made about 7% more expansions and used 1,912,034 ordinary solver nodes versus 259,787. These counts do not show a wall-clock speedup.

The strongest difference was on the longer cut. Coverage succeeded at the individual test on 89 additional starts by count. Yet neither policy improved the best observed stall beyond 34 outside components. That diagnostic depends on branch order and cannot be interpreted as letters short of a record. All 894 distinct coverage-ranked paths reaching 34 outside components had score 21. So did all 175 in the score-only comparison reaching that depth. In this ordinary model the one available whole 3-cycle merges 29 components, and each loop merges five. At 34 components the branch must still have its 3-cycle to spend, as 34 is not divisible by five. Its only possible remaining combination is one 3-cycle and one loop. This does not mean those two pieces were available or mutually compatible. It suggests tracking their joint feasibility during growth.

The duplicated paths also matter. Of the 8,018 paths admitted by coverage on the longer cut, only 689 were additional to its shorter-cut set.

## Closed chains

The ordinary solver found no 5,904. On the union of passing paths, the expanded solver also tried closed supplements. No attempt reached its visit cap.

| Score | Distinct paths checked | Alternative placements | Paths admitting alternatives |
|---|---:|---:|---:|
| 20 | 7,630 | 1,088 | 320 |
| 21 | 6,665 | 0 | 0 |
| 22 | 2,117 | 82,068 | 2,117 |
| 23 | 1,094 | 142,420 | 1,094 |

The 1,088 placements on these score-20 mains have value six. That makes their cost zero, so the budget does not limit the number of them. There were 320 of size 141 rings, 512 of size 146, 224 of size 151 and 32 of size 156. For each of these 320 paths, a replay with ring identifiers shows exactly one 141-ring placement and every other placement contains those same 141 rings. There were 160 paths with two choices, 128 with four and 32 with eight. Across all 1,824 within-path pairs the smallest intersection was 141. Two pieces sharing even two rings would form a cycle, so at most one such chain can occur in a tree completion of any of these fixed paths. The individual tests suffice here. This finding is specific to these paths.

At score 21 all affordable placements were familiar whole 3-cycles. At score 22 the second-family checker with additional pieces handles the two-point budget. At 23 the individual alternatives each cost at least two of three available points, so two such alternatives cannot occur together.

The earlier checker asserted a maximum of 60 rows. There were 51 shorter score-20 mains for which the existing formula gave a larger bound, up to 77. A positive-value closed walk of r rows must use at least 5r + 1 distinct rings. With 720 rings, at most 143 rows are possible. The new assertion follows that bound. The per-path formula and candidate rules are unchanged. A regression covers the 77-row case.

The earlier checker also counts sites where a first join of five or more letters meets the prefix and remaining-row bounds. Recheck every flagged score-20 path with a second enumerator. It uses the same rotation bound, permits at most one main ring, tracks distinct rings and tries all permutations of the omitted letters at each affordable join of lengths five through seven. The ordinary shorter joins still participate on either side. A first-site count mismatch, a cap or a potential longer closure requires inspection. This additional check is conservative because it does not need to reject incompatible exits. The 66 flagged paths each gave one site and 120 extensions, for 7,920 in total. No longer walk closed.

The broader check is restricted to paths that passed the ordinary screen. It says nothing about paths discarded by either ranking, paths requiring alternative pieces just to pass coverage, or arbitrary superpermutations. The next comparison should penalise simultaneous conflicts between mandatory pieces. Rewarding individual coverage alone still admits many incompatible choices.

## Offline replay

From `experiments/map_elites`, keep assertions enabled. Use a C++17 compiler and Python 3.

```
python build.py --coverage
python build.py --chains
python build.py --extra
python build.py --long-joins
python coverage_first.py 0 285 20 16
python coverage_first.py 0 285 31 16
python coverage_audit.py
```

The arguments are the first index, count, rows removed and beam width. The replay verifies a combined digest for the two edit runs and one per score for the closed chains. It uses slices of five starts and groups of at most 100 chain checks. It checks the local `PAUSE` file and the request named by `PCSHARE_REQUEST` between slices. Run the same command after release. Rebuilding may select a fresh cache under `coverage_replay/`. Inspect any `record.json`, `unresolved.json` or pending file before continuing. The tests exercise both seed sources, both cuts, incomplete receipts, pause handling and the longest chain bound.

## Checking the audit itself

The longer-join positive control uses a 79-row walk on 440 distinct rings, beginning at 6451327. Replay 78 rows and let the ordinary longer-join code enumerate the last row. The full final row ends at 7213564. Keeping 64 and appending 51327 closes the walk with a five-letter join, leaving value 10 against a threshold of 6. There is exactly one closure across 600 longer extensions. This fixture tests the counter in isolation without imposing a particular main path. It is separate from the 66 flagged paths above.

The tests also check both pause signals, inspection markers, known pair counts for groups of two, four and eight placements, and rejection of incomplete or inconsistent receipts. A requested pause exits successfully at a checkpoint. A possible word, a cap or an unhandled longer join saves a marker and fails the command so an unattended caller cannot count the batch as complete.
