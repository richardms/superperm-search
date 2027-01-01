# Why the last two pieces fail at 34 outside components

## A common obstruction

In the [coverage comparison](coverage_first.md) the ordinary tree solver reached 34 components outside the main path on 175 distinct score-ranked paths and 894 coverage-ranked paths. They shared 174. All 895 paths scored 21. Replay each in both directions and observe the search before it discards any component with no options. The observer reads a copy of the forest and never changes the search order.

At score 21 the ordinary tree needs one whole 3-cycle. Its 30 rings must lie in 30 different components, reducing the component count by 29. A six-ring loop reduces it by five. At 34 outside components the 3-cycle must still be unused, since 34 is not divisible by five. The only possible finish uses one of each. To span the 35 components including the main, their two sets must overlap in **exactly one** component. A compatible reading at the shared component would still be needed.

Each path gave one such visit, in one of the two search directions. The visit count depends on the solver's branching order. It does not measure distance in letters from 5,904. At every visit we saw the same pattern.

* The current branch had uncovered components. Restoring every piece originally allowed by the main path, while keeping the current partition, still left components uncovered.
* In this restored pool one whole 3-cycle and ten loops each fit separately. Every one of the ten loops met the cycle in **six** components. All six of its components were already covered by the cycle.
* The five untouched components contained ten rings in total. None contained the main. Only ordinary loops had been added so far. Each such component therefore has size 1 modulo 5, since every merger combines six components. The five sizes must be 6, 1, 1, 1, 1.

Now drop even the restrictions on entries used by the main. Keep the 35 components fixed. **None of the 840 loops** touches all five stranded components. The best reaches four, and one reaches all four singletons. Independently test every one of the 504 whole 3-cycles by incidence alone, then try every loop after each feasible contraction. Only one whole cycle fits each partition and zero pairs finish. This rules out repairing those specific partitions by changing entries alone.

As a positive control, take a known 5,905 solution and withhold one whole cycle and one ordinary loop from its tree. Both the diagnostic and the unrestricted test recognise a possible last pair. The Python check also counts all 5,040 required permutations in the reconstructed 5,905-letter word. This control uses the known solution's original piece budget.

## Does anticipating the conflict change the search?

Reuse the same 35 edited paths and 250 second-family starts. Remove 20 or 31 rows separately in both directions. Keep width 16 and allow up to five rows beyond the starting length. Run the ordinary solver on every retained, distinct non-seed candidate of score 20 through 25, counting a reversal once within each run. The control reproduces every pass and summary line of the previous coverage ranking.

The two new rankings take the top 32 extensions under the coverage ranking. When there are at most 15 further rows available and more than 16 candidates, rerank this shortlist before retaining 16. Both ask what would happen if the eventual finish used one whole cycle, even when the current score differs from 21.

1. **Reserve a cycle.** Try each whole cycle allowed by the prefix. Contract it. Count components, including the main, that have no feasible loop, unless the contraction already finishes the tree.
2. **Propagate forced loops.** When none are missing, take the loops uniquely available to any component. Remove duplicates, visit by piece index and recheck each loop before merging. Charge one for each failed merge in a conflicting round, then stop. Otherwise repeat for up to three rounds, counting uncovered components again after each round. Stop on any deficit.

Let `m` count uncovered rings before reservation and `s` count those with one option. Let `b` be the minimum deficit across the whole cycles (721 when none fit) and `a` the number of zero-deficit choices. Use the earlier order to break ties.

    B = 12 × score − 32 × m − 2 × s
    rank = B − 18 × min(6, max(0, b − m)) + 4 × min(4, a)

These are preferences. A later row can absorb a ring or block a previously viable piece. The ranker does not check all reading conflicts. A zero deficit cannot certify a solution. The exact check still has to construct the word.

## Paired results

| Cut | Ranking | Expansions | Checks | Distinct passes | Reached ≤60 | Reached 34 |
|---:|---|---:|---:|---:|---:|---:|
| 20 | Coverage | 6,529,568 | 48,369 | 15,660 | 1,535 | 894 |
| 20 | Reserve | 6,428,170 | 45,181 | 15,362 | 1,535 | 894 |
| 20 | Propagate | 6,325,274 | 38,760 | 11,771 | 1,354 | 769 |
| 31 | Coverage | 9,833,604 | 25,278 | 8,018 | 858 | 519 |
| 31 | Reserve | 9,776,723 | 23,619 | 7,918 | 858 | 519 |
| 31 | Propagate | 9,749,859 | 20,964 | 6,829 | 762 | 449 |
| Both | Coverage | 16,363,172 | 73,647 | 16,349 | 1,535 | 894 |
| Both | Reserve | 16,204,893 | 68,800 | 16,007 | 1,535 | 894 |
| Both | Propagate | 16,075,133 | 59,724 | 12,861 | 1,425 | 803 |

Expansions count valid extensions before selection. The last three columns count paths up to reversal, deduplicated across all starts and directions in the row. Combined rows also deduplicate across cuts. Both new rankings reached exactly the same minimum of 34 outside components. Across cuts, reservation reached the same 894 paths there as coverage. All 803 reached by propagation belong to that set. The rankings differ in cost and yield, so this is not a timing comparison.

Against the 17,506 distinct passes of the earlier score and coverage experiment, reservation added 25 and propagation added 1,977, with 19 in common. Of these 1,983 additional paths, 36 reached 60 outside components and none got closer. Reuse the [broader closed-chain checks](coverage_first.md) on all 1,983. The 1,057 score-20 paths had no additional placements or flagged long joins. The 637 score-21 paths had no additional placements. The 289 score-22 paths admitted 1,156 additional placements in total. No solver hit its cap and no 5,904 word emerged.

## Decision and limits

Keep coverage as the comparison baseline. The two changes failed to improve the deepest results. The experiment leaves other widths, earlier decisions, other starting paths and the general 5,904 question open. The broader check only covered paths that passed the ordinary screen.

The next useful test is to trace the loop that creates the stranded six-ring component, then edit the main path near the affected rings before that merger. Try to make the loop through the four singletons reach the fifth component and one anchor in the cycle. Count distinct changed partitions and feasible closing pairs before expanding the search. The ordinary solver already explored the available orders for these fixed paths.

## Offline replay

In `experiments/map_elites`, use C++17 and Python 3 with assertions enabled. Generate the two earlier coverage runs as in [the previous study](coverage_first.md), or use the corresponding verified cache. Replace `STAMP` below with the identifier printed by `coverage_first.py` for those two runs.

```
python build.py --joint
python joint_diag.py coverage_replay/STAMP
python joint_fold.py 0 285 20 16
python joint_fold.py 0 285 31 16
python build.py --chains
python build.py --extra
python build.py --long-joins
python joint_compare.py coverage_replay/STAMP --chains
```

The diagnosis checks both orientations and both histograms. The comparison checks the previous transcript, all three new transcript digests, the deepest sets and each additional chain list. The new cache in `joint_replay/` is keyed by executable and inputs. Reuse the same build when resuming. The paired trial checks for `PAUSE` and `PCSHARE_REQUEST` between five-start slices, and the chain check between groups of at most 100. Inspect any `record.json`, `unresolved.json` or pending receipt before continuing. On a shared PC use the local scheduler and its hold checks. No cloud service is needed.
