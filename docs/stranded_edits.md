# Can an earlier edit reconnect the five stranded components?

## The repeated obstruction

The [last-pair study](joint_folding.md) found 895 distinct score-21 paths that stalled with 34 components outside the main. Replay both orientations and select the one in which the existing solver observed the stall. There are 121 distinct sets of rings on these main paths. Once the chosen loops have been added, **all 895 have exactly the same partition of the 720 labelled rings**, with the same component distinguished as the main. Its sizes are 681, 6 and 33 singletons.

The same loop, 795, forms the isolated six-ring component each time, with 18 loop additions still to come. The final addition, 468, closes the connection between the two ends needed by loop 472. The obstruction can be checked from the zero-based indices of the six-ring loops in `graph.txt`.

| Loop | Ring shared with the next loop | Next loop |
|---:|---:|---:|
| 472 | 352 | 670 |
| 670 | 348 | 468 |
| 468 | 660 | 712 |
| 712 | 664 | 472 |

These four loops cannot all occur in a tree, regardless of placement order. Loop 472 visits the four stranded singletons 688, 690, 691 and 694. Its other two rings are already joined by the other three loops. No ring in any of these four loops or in loop 795 is directly on the original main path.

## Which edit to try

Keep the existing whole 3-cycle (piece 1123), force loop 472, and undo **one** of the three other loops in the table. Try every ordinary loop as the extra piece needed to balance the count. First omit the main and require every piece to join distinct components. Then count the components missed by the old main. In a complete tree every component in this forest must contain exactly one ring of the main. A component missing a contact needs a new main ring. This gives a lower bound on changes to the set of rings for this fixed choice of pieces. Entry conflicts can impose further restrictions.

| Loop removed | Fewest missing contacts on each of the 895 paths | Extra loops surviving the fixed exterior of the 29-row test |
|---:|---:|---:|
| 670 | 4 | 57 |
| 468 | 2 | 58 |
| 712 | 4 | 57 |

Loop 348 is the unique minimiser when removing 468. It includes 675 in the isolated six-ring component, rings 672 and 674 from 468, and three old main rings 636, 228 and 678. A two-ring change would have to keep one of those three contacts and take both 673 and 684. The three old main rings occupy a span of five rows. This locates the region for a targeted edit.

## Editing one or two rows anywhere

For each oriented source try changing one or two row encodings, keeping the row count and score 21. A row encodes a length from one to six and its outgoing three- or four-letter join, with the conventional unused join at the free end. Recompute the actual rings visited after each changed row. Stop at the first repeated ring of a prefix, since a later change cannot repair a collision already in that prefix.

Of 15,797,893 attempts reaching the tail check, 5,612 were legal. In 2,022 cases the set of main rings changed, always within one loop of the obstruction, never taking a ring in the four-loop cycle or loop 795 itself. These counts include repeats across sources. Exclude same-set edits from this comparison. Require a whole cycle, space for it and individual coverage of each untouched ring before running the ordinary solver.

Of 1,262 passing occurrences, 987 paths were distinct up to reversal. The solver reached 34 outside components on 795 distinct paths and 54 on the remaining 192. Across the 1,070 passing occurrences reaching the 34-component level, the partition was always the original one. There were zero feasible final pairs, even ignoring entry restrictions. The broader closed-chain check admitted no additional placements on the 987 distinct paths.

## Replacing the central stretch

Extend the five affected rows by 12 rows on each side, giving a 29-row editable segment. Hold the entries at its boundaries and the outside rows fixed. The replacement may use a different number of rows. It must visit 166 distinct rings, use only three- and four-letter joins, and have the same score. A row of length d costs one budget unit with a three-letter join and two with a four-letter join. Its score is d minus five times that cost. The budget here is 32 units.

First keep the selected forest after each of the three loop substitutions above, leaving the last extra loop undecided. Exclude components already touched by the exterior. There are 171 free components. Each can contribute at most one ring to the new main segment. This leaves five components to attach with a loop meeting the main once. Check the actual boundary entries, original segment, free component labels and possible last loops across all 895 examples before sharing the computation. There are 172 combinations of a dropped loop and a last loop. In each of the three searches the only segment to reach the far boundary was the original, which admits none of the last loops.

Then release **all** prior loop and cycle choices. Ban only rings present in every exterior, leaving a superset of 395 rings available. Replay accepted segments against each actual exterior to enforce all remaining disjointness requirements. This relaxation also allows rerouting with a completely different choice of closing pieces.

An initial forward-only run reached its 150-million-visit cap, leaving the relaxed case undecided. Two safe checks completed it.

* For each entry and budget compute the maximum number of rings reachable on the way to the fixed endpoint while allowing ring reuse. This optimistic bound can reject a suffix that is too short.
* Define the deficit of a suffix as six times its budget minus its number of rings. This is non-negative and additive. Enumerate backwards from the target for deficits up to 13 by inverting every join and following the six-ring rotation backwards. Store all possible starting entries, budgets and deficits for these suffixes. The forward walk requires a matching table entry whenever its remaining deficit is at most 13. It still checks the actual rings for repeats across both halves.

The completed relaxed run made 254,637 backwards visits and 132,942 forward visits. Exactly **two** segments met the boundary, ring-count and score requirements. One was the original. The other changed 55 rings and produced 18 distinct legal paths after replay against the actual exteriors. All 18 had two whole cycles individually available but left 26 to 31 rings without any covering piece. The ordinary solver rejected each one. The broader closed-chain check found no additional placements on any of the 18 either.

## Interpretation

This rules out a repair in the tested 29-row region under the specified boundaries, score, ring count, joins and closing model. It leaves other starting families and lengths open, including a general 5,904 solution. The one- and two-row study screened for ordinary coverage. Its broader check covers only passing paths. Neither part establishes a general impossibility result.

The useful next test would release a boundary or coordinate another edit that covers the new gaps. Start by checking whether the 18 alternatives share uncovered rings that a second region can actually reach. Use the backward table to screen candidate regions before expanding them.

## Offline replay

From `experiments/map_elites`, use Python 3 and C++17 with assertions enabled. Replace `STAMP` by the verified [coverage](coverage_first.md) cache identifier. On a shared PC follow the local scheduler and hold rules.

```
python build.py --bridge
python build.py --window
python build.py --chains
python build.py --extra
python bridge_edit.py coverage_replay/STAMP pivots
python bridge_window.py coverage_replay/STAMP
python bridge_verify.py coverage_replay/STAMP
```

The first run checkpoints every five paths and the second between searches. The audit checks all group digests, compares the full partitions, independently follows the original ring sequences and verifies the two closed-chain lists. It checks the pause request between groups. Resume with the same command and build after release. Inspect any pending receipt or result marker before proceeding. The tests include an actual non-original segment and the original route as positive controls.
