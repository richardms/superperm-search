# MAP-Elites on the second family of 5,905

**No string of length 5,904 in 100 million attempted edits.** The full chain checks covered the 250 starting paths and 1,807 other score-23 paths. In the tree model below, changing the closed chains beside any of those paths cannot save the last letter. This says nothing about an unseen main path or a different way of joining parts.

## What was searched

The [second family](https://github.com/richardms/superperm-search/issues/344) comes from Julien Launay’s [W-0500](https://superpermutations.com/w/W-0500) in the Superpermutation Almanac, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [seed file](../experiments/map_elites/second_seeds.txt) takes just the ordered route column of [the 250-path inventory](https://github.com/richardms/superperm-search/blob/9496b706f331433e735c7f2d4392885ffd7806b2/data/route_net_second/main_paths.json). Its string counts add up to 21,990. This fixes one reading per source string. Some have other readings.

Every starting path has score 23. A whole 3-cycle costs one point and a loop with a hole costs six. Two whole 3-cycles plus a hole therefore leave 15 points, or 5,905 letters. We reconstructed a word of that length from **each** start and checked all 5,040 permutations directly in the letters. Three whole 3-cycles would leave 20 points, or 5,904 letters. All 250 such tests failed, in agreement with #344.

## The first three matched comparisons

In each comparison, partition the 250 paths into 25 groups of ten by taking steps of 73 modulo 250. Use the same group and random seed for the two arms. Each run maintains an archive with one survivor per combination of path size, score, gaps, scarce exits, motif and a structural coordinate. Offspring come from replacing an end, replacing a short interior section with matching endpoints, changing a join or crossing two paths. Reject repeated 1-cycles. Ignore the starting spellings and their reversals when counting children.

| Comparison | Policy | Edits per arm | Distinct spellings reaching the diagnostic threshold |
|---|---|---:|---:|
| 1 | Penalise gaps in ordinary loops | 4,500,000 | 4,264 |
| 1 | Account for 3-cycles and reward solver progress | 4,500,000 | 4,886 |
| 2 | Random edit location | 10,500,000 | 5,781 |
| 2 | Prefer rows touching a stalled component’s loop choices | 10,500,000 | 5,731 |
| 3 | Favour higher scores | 20,000,000 | 3,934 |
| 3 | Also penalise gaps more heavily | 20,000,000 | 4,898 |

For scores 20 to 25, the target is ordinary loops and score minus 20 whole 3-cycles. The diagnostic threshold is a solver branch reaching at most 60 components outside the main component. Count a row spelling once per arm up to reversal, including reversal of the joins. The diagnostic depends on branch order. It does not measure letters saved or count distinct completion problems. Even a dead branch can reach it. The first comparison changes both ranking and archive coordinates. The second comparison uses the same new set of edits in both arms and changes where a proposed patch starts when a focus is available. Targeting the stalled region gave no useful improvement. Comparisons have different budgets.

The last comparison favours higher scores and adds longer end regrowth. Score 26 can pay for the hole and still leave 20 points. We saw 11,271 occurrences at score 26 and 4,231 at 27, none at 28 or 29. There were 13,583 calls to the checker with a hole, including 2,312 with one whole 3-cycle. Other combinations failed preliminary counts. No high-score branch got closer than 99 outside components. These are per-trial counts, with possible repeats across trials. No cap was reached in the three main comparisons. Their 150 full trials exclude the separate platform pilots.

## A larger test for the 250 fixed main paths

Use the [closed-chain model](chain_parts.md) with a tree of pieces. Each added piece joins distinct components. A closed chain can meet at most one of the 1-cycles already on the main path, and it cannot use an occupied exit. Floating chains are allowed. Each row visits one to six distinct 1-cycles and ends with a join of at least three letters. Whole loops are separate pieces. Other decompositions, overlapping parts outside this model, and alternative readings outside the seed list are out of scope.

Let a chain have r rows, D distinct 1-cycles and E extra join letters beyond three. Its value is V = D − 5(r + E) and its cost is 6 − V. A fixed main of score 23 can spend three points. We first look for **all** chains with V ≥ 3, including any that would make points available for a more expensive chain.

1. The shortest main in the inventory occupies 503 of the 720 rings (1-cycles). Thus D ≤ 720 − 503 + 1 = 218. Since D ≥ 5r + 3, at most 43 rows can qualify.
2. Subtract 3/43 from every row contribution. Every qualifying closed walk has nonnegative adjusted total, so starting just after a minimum prefix sum gives a rotation with all adjusted prefixes nonnegative. Try every starting permutation, keeping prefixes with 43 times their value at least three times their row count. Also discard any prefix that cannot reach 3 even at one point per remaining row. This removes no qualifying closed walk up to rotation.
3. The code tries all orders of three and four letters. The first join of five or more would cost at least ten extra points. The count of prefix positions that could still pass both tests after that charge was zero on every seed. This last check matters for the scope of the result.
4. Group by value and sorted set of rings, keeping the different exit maps. Eliminate readings with a main exit conflict. A placement here is a surviving group. The totals below agree on every path.

| V | Cost | Rings and number of placements per main | Placements |
|---:|---:|---|---:|
| 3 | 3 | 68 × 2, 73 × 4, 78 × 86, 88 × 4 | 96 |
| 4 | 2 | 54 × 40, 64 × 6 | 46 |
| 5 | 1 | 30 × 14, all ordinary whole 3-cycles | 14 |
| ≥ 6 | ≤ 0 | None | 0 |

With no free or profitable chains, there are only three possible partitions of the budget. Check one cost-three chain, one cost-two chain plus one whole 3-cycle, or three whole 3-cycles. Ordinary loops may be used throughout. The first two partitions account for 250 × (96 + 46) = **35,500** fixed placements. The last partition is the 250 negative control cases.

The solver contracts the main path and each fixed chain. A new piece is legal only when its rings belong to distinct components. At a smallest-degree remaining component it branches on the last incident piece of a possible solution in the current ordering, leaving earlier ones available. This permits multiple branches at one anchor. Each leaf tries the retained readings with disjoint exits and checks the resulting word. A capped branch stays open. All 250 full enumerations and all completion calls here finished without a cap. The preliminary unrotated, capped scan is discarded.

## Does the same obstruction recur away from the seeds?

Take every emitted child reaching at most 34 outside components in any of the first three main comparisons. Reverse to a common spelling and deduplicate. That gives 312 score-20 and 2,971 score-21 paths. This is a selected sample, and the cutoff was chosen after seeing the first comparison.

For a main of score S occupying M rings, the minimum chain value to test is 26 − S. The depth bound becomes floor((721 − M − (26 − S)) / 5). The same prefix argument works with these values. The extra search included all 3,283 paths, with no cap and no prefix that could admit a longer join. It also repeated the ordinary finish test in the canonical orientation.

- On every score-20 path there was no chain of value 6 or more. A finish at 5,904 would have to use ordinary loops alone. All 312 failed.
- Each score-21 path allowed 14 whole 3-cycle placements and no other chain of value 5 or more. All 2,971 failed with one whole 3-cycle and ordinary loops.

## Fourth comparison, reserving the closed parts first

Does the search need to preserve room for the required cycles *before* it chooses the next parent? Take one starting path at a time. Choose either one labelled whole 3-cycle out of 14 or a triple out of 24 compatible triples. Choose one set for each path and each case, using the same set and random seed in both arms. The first arm allows incompatible parents. The second drops them before they can enter the archive. Both arms require the same selected parts at completion. The early check requires a free reading against the main exits for each part and checks that its rings still join distinct components. Final spelling checks the exits jointly.

One run gets 30,000 attempted edits. All four arms cover the 250 paths, including the first two from the matching platform pilot exactly once. This adds **30 million** edits. The target path score is 21 with one reserved cycle or 23 with three. Contract the reserved cycles, then try ordinary loops. Each run counts a spelling once and omits its own initial spelling. Reversals can change compatibility with a labelled set, so here we count them separately. The same spelling can recur across trials.

| Cycles | Parent policy | Scored and compatible | Reached ≤60 | Starts reaching ≤60 | Fewest remaining |
|---:|---|---:|---:|---:|---:|
| 1 | Allow all | 78,131 | 2,357 | 64 | 15 |
| 1 | Protect | 120,262 | 5,383 | 62 | 15 |
| 3 | Allow all | 93,031 | 8,584 | 60 | 25 |
| 3 | Protect | 116,824 | 10,522 | 60 | 25 |

Protecting one cycle increased the number of compatible target-score children on 233 of 250 starts. Protecting three did so on 230. For the count reaching the diagnostic threshold, the one-cycle policy won on 51 starts, lost on 14 and tied on 185. The triple policy won on 49, lost on 9 and tied on 192. **More visits to the same difficult region did not increase the number of starts reaching it or improve the best residual.** The residual counts components in a partial branch. A residual of 15 does not mean 15 letters short. No completion test hit its cap.

### Do the best new paths admit different chains?

Take the first spelling attaining the lowest residual of each of the 1,000 runs. Canonicalise up to reversal, drop the 250 starts and the 3,283 previously checked spellings, and keep one copy per remaining spelling. There were 41 new paths at a cutoff of 34 and 117 at 60. We then removed the cutoff to include **all 562** additional paths. This is a post hoc sample. Unfix the reserved cycles before checking these paths so the solver can use *any* affordable placement.

* The 309 score-21 paths each admitted only whole 3-cycles. The number of possible placements ranged from 3 to 17. All failed.
* The 253 score-23 paths had the same counts by value and size as the 250 original starts. All 35,926 alternative placements failed, as did the three-whole-cycle option on each path.

The 562 full checks had no capped calls or sites for a longer join. We compared each placement as the pair consisting of its value and its sorted set of labelled rings. In the supplied orientation for the seeds and the canonical orientation for the children, **the same 156 placements appeared on every one of these 503 score-23 paths**. Their intersection and union both had size 156. This compares membership of the rings. Exit maps and the ordinary loops available for completion can still differ. It is an observation about these selected paths, with no invariance claim for all relatives of this family.

## A full sweep of the existing short replacements

We next tested a specific way the search could escape this pattern. For every starting path in both directions, try **every score-preserving replacement in the short-fragment table** used by `inside()`. The table is built from entry zero by `enumerate(0, 5, ...)`. Remove one to six consecutive rows while leaving a following row. Insert one to four rows with three-letter joins and a total of at most five missing rings relative to six per row. Require the original boundary permutation at the far end. The old window can include a four-letter join. A replacement may start at the first row. This sweep does not cover edits that temporarily sacrifice score, arbitrary new joins or multiple replacements.

* The 500 orientations gave 271,800 windows and 294,114 score-preserving, non-identical proposals. A full path replay left 65,804 legal edits. The independent check against just the cleared window gave the same counts.
* Drop the original starts and their reversals. All 500 orientations generated something new. There were 9,136 distinct edited spellings when counting separately for each oriented start, and 1,717 after pooling and removing reversals. In each oriented comparison the available whole 3-cycles agreed with the parent. The three-whole-cycle test failed for all 1,717.
* All 1,717 canonical paths had exactly the same 156 placements as the first seed. The 243,814 other placement tests all failed. No prefix admitted a longer join and no search reached its cap. Of these 1,717 paths, 163 already appeared in the 253 additional score-23 paths above. That leaves **2,057 distinct score-23 paths** across the three sets after accounting for overlaps, with 292,094 alternative placements across them. Those numbers include the 250 original starts. The deterministic sweep is separate from the 100 million random edits.

**Decision.** The one-cycle restriction generates more testable children, but it did not improve the best residual. Stop spending on further draws from the same short-fragment library. A search designed to change the available cycles will need to leave this one-step, score-preserving neighbourhood. A useful target for a new operator would be a pair of separated rewrites whose scores compensate, with different available cycles after accounting for relabelling.

## Reproduction

The [experiment folder](../experiments/map_elites) contains the ordered seeds, source and run summaries. The C++ programs use the same permutation and loop tables as [the earlier study](map_elites.md). Build with assertions enabled. Run from that folder. On a shared PC follow the repository’s PC Share instructions. The commands here describe the worker steps. No cloud account is needed.

```sh
python build.py --second
python build.py --chains
python build.py --reserve
python second_check.py
python second_chains.py 0 250 43 30000000 second_chains43.json
python second_evidence.py
python second_evidence.py 0 51 100
python second_reserve.py --verify 0 2
python second_reserve.py --middle
```

The first check verifies all 250 reconstructed words and the 250 negative controls. The next checks the full closed-chain enumeration against the [saved rows](../experiments/map_elites/second_chains43.json). Each row gives visits, cap flag, whole 3-cycle placements, other placements, finish nodes, peak prefix score, possible longer-join sites and a histogram of value, size and placements.

The [150 trial receipts](../experiments/map_elites/second_results.json) give the input plan (arm, first seed, group size, edit count, random seed), counters and SHA-256 of the full deterministic output. The first ten counters are arm, first seed, random seed, edits, valid visits, distinct edited spellings within the trial, archive cells, finish nodes, least residual and cap count. Five groups of six give the counts offered, checked, entering a branch, at the diagnostic threshold and greatest search depth for scores 20 to 25. For arms 4 and 5 the extra field gives the best residual at scores 26 to 29, then groups of four for occurrences, checks with one hole and checks without. A best residual of 721 means no qualifying test. Pilot and main directories must stay separate.

The two `second_evidence.py` commands above recount the summaries and reproduce three sample trials. For a full replay run `python second_evidence.py all`, then `python second_audit.py`. These cache completed trials and blocks locally. Use a clean directory for a fresh computation. The first writes the hash-checked derived paths. The second verifies the [31 blocks](../experiments/map_elites/second_derived.json) and the combined output digest. Local pilot results were compared with Linux before each expansion. Hashes exclude wall time. No data from these heuristic searches are incorporated into the production ledger.

For the fourth comparison, `python second_reserve.py --verify 0 2` replays the first two paths and checks all eight results. The [receipts](../experiments/map_elites/second_reserved.json) give the first path, path count and full output digest for each of 26 blocks. Each numeric row gives path index, cycles, protection flag, random seed, attempts, possible sets, distinct visited edits, compatible edits, target-score edits, compatible target-score edits, those reaching at most 60, least residual, solver nodes, archive cells and the selected cycle IDs. Distinct visits include candidates rejected by the early check. The digest also covers the spelling attaining the least residual.

After `python second_evidence.py all` has created `derived.txt`, run `python second_reserve.py --audit` to check all 26 blocks, reconstruct the 562-path panel and repeat the unrestricted choice of supplements within the tree model. The extra rows store the number of cycles, best residual and closed-chain output in order of cycle count, residual and canonical spelling. Use `python second_reserve.py --inventory` to compare the labelled placements. Both commands reuse verified trials in `reserve_replay` and check for a pause between blocks. Run the Python programs with assertions enabled.

The fast `--middle` command verifies the exact short replacement counts and the digest of the 1,717 canonical paths. Use `python second_reserve.py --middle-audit` for the full chain comparison. It checks the per-path counts and intersection with the first seed’s placement set, saving every 20 paths in `middle_replay`. The final digest covers the canonical spelling, chain output, number of placements and size of the intersection for each path. To reproduce the overlap, intersect the first column of these cache rows with the score-23 spellings of the 562-path panel.

For the native regression controls, build with `python build.py --controls`. The executable checks a four-vertex forest in both incident orders against exhaustive subsets, two synthetic cycles against unpruned rotations, and one preselected whole 3-cycle from a known 5,905 finish. The Python test checks every permutation directly in the reconstructed word. On a machine without a `c++` command set `SECOND_CONTROL_BINARY` to the absolute path of the built executable when running `tests/test_second_map.py`.

The fixed-seed command saves up to ten scans per slice in `fixed_replay`, keyed by the binary and input. A checkpoint or local `PAUSE` leaves the combined receipt untouched. Resume with the same command to finish the checks. A paused replay prints an incomplete message. Only a completed verification confirms the full receipt.
