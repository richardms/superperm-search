# Can MAP-Elites get past compulsory loops?

**We can escape the original conflicts. We have no 5,904-symbol string.** Starting with nine blocked routes, the crossover variant found at least one survivor in 9,518 of 9,522 matched trials in the [larger comparison](#larger-comparison). Across all four policies and both starting sets we saw 241,632 survivor occurrences. They represent just 393 distinct main paths. The exact solver rejected all 613 surviving spellings without hitting its cap.

**The [local follow-up](#local-comparison-of-parent-selection) found less diversity when frequent parents were penalised.** The ordinary crossover method reached 49 different loop problems and the modified method reached 35. All were already present in the larger study.

**Changing the [starting routes](#starting-routes-before-the-first-survivor) reached 210 fresh loop problems.** The largest contribution came from starting with widely separated representatives of previous survivors. All 210 failed the two-exit test and the full solver.

**The [mixed-start pilot](#one-resistant-starter-among-eleven-broader-routes), [cut experiments](#joining-resistant-routes-to-every-survivor) and [new endings](#generating-short-ends-directly) added 18 further problems.** Three came from mixed-start trials, two from joining resistant parents, twelve from the wider pool and one from generating endings. All eighteen failed both exits at a component on the first round. The 19-route study before these experiments had added seven.

[Search and verification code](../experiments/map_elites/) · [Local comparison](../experiments/map_elites/evidence/comparison.jsonl) · [Pilot records](../experiments/map_elites/evidence/pilot.json) · [Larger study](../experiments/map_elites/evidence/followup.jsonl.gz) · [Reproduction](../experiments/map_elites/README.md)

## What went wrong with the earlier repairs?

A main path visits rotation classes of the seven symbols. Each additional pure loop must attach six different connected components, joining them into one. A gap is an off-path class with no available loop. Even a path without gaps can fail. If a component has only one way out, we have to take that loop. This can eliminate the last way out of another component.

The [earlier experiments](../experiments/map_elites/evidence/earlier.json) used PERM growth with a MAP-Elites archive. The archive kept different kinds of promising partial paths available for later growth. Adding it beat PERM alone on best score in 185 of 208 paired trials, with 19 ties and four losses. Those trials used only 16 starting forests. Score measured the quality of the main path.

A second comparison gave each of three methods 40 CPU seconds over 32 new starting forests. The original archive found 322 score-20 routes, each with at least three gaps. Penalising current gaps found 62, including seven with at most two gaps. Predicting gaps six rows ahead found 20, of which three had at most two gaps.

Local repairs of three related paths yielded [nine gap-free routes](../experiments/map_elites/proofs.json). For the original labelling, classes 21, 61 and 67 forced loops 605, 368 and 499 in succession. The next attachment isolated either class 66 or the six classes 171, 172, 173, 181, 205 and 517. A further 900 repair windows produced 81 alternatives. Nine had no immediate gap and all nine still failed. The node cap interrupted 194 windows. The check during growth fired on 505,668 of 520,610 scans, which left little scope to distinguish promising paths.

## What counts as escaping a conflict?

We record three separate outcomes for a new score-20 path.

1. **The old explanation fails.** Replay both chains using their original class labels. Require each singleton, its unique attachment and the final isolated component. An edit can break the recorded chain while leaving the same island cut off. For example, a local variant at origin 4616 forces 605, 368 and 637, omitting 499, and still isolates the six classes.
2. **The path survives all forced choices.** Start again with the entire main path contracted. Repeatedly join components with one legal exit. A path survives if this process reaches a connected forest or gets stuck without a contradiction. The second outcome still requires branching. The independent Python replay scans components in a different order from the C++ code.
3. **The entire string passes verification.** Search for a complete loop forest. For each success, reconstruct the word, check its alphabet, count its length and require all 5,040 permutations among its seven-symbol windows. A capped search remains unresolved.

For the first comparison, every edit has to preserve distinct rotation classes. We reverse the path to edit its beginning, grow a new ending, swap an interior interval for a short segment with the same boundary permutation, or change an individual row. The archive accepts intermediate scores from 6 through 20. Temporary conflicts affect the ranking. An edit can undo a forced choice.

## Fixed local comparison

Each cell below combines five random seeds and 200,000 attempted edits. Each method saw the same starting routes for a given seed. The first set used all nine old failures. The second drew twelve routes with replacement per seed from a pool of 273 prior score-20 paths with at most ten gaps. Only the first set has a common reference for the old failure chains.

| Starts | Archive policy | Score 20 | Gap-free | Old chains broken | Survived all forced choices |
|---|---|---:|---:|---:|---:|
| Nine | Gaps | 596 | 70 | 15 | 0 |
| Nine | Structural | 252 | 45 | 16 | 0 |
| Nine | Structural + propagation | 118 | 26 | 13 | 0 |
| Mixed | Gaps | 389 | 28 | — | 1 |
| Mixed | Structural | 325 | 25 | — | 1 |
| Mixed | Structural + propagation | 266 | 9 | — | 0 |

Both successes in the last column were the same route. The independent replay got through 15 forced joins. The exact search then exhausted its alternatives in 32 nodes. This route is now a control in every cloud task.

```text
origin 4382
666646646666[4312]6666466466646664[312]636664[312]63666466646646666
```

## Modal pilot

The fourth policy adds suffix crossover, a coarse description of unusual joins and five-class rows, stronger selection and more weight on preserving attachment options. These changes were tested together. We cannot attribute the improvement to crossover alone.

Each trial had a 3.2-second wall limit and stopped early at four survivors or when its visited set exceeded 250,000 entries. The table counts only seeds for which all four methods returned. A successful trial found at least one survivor. Occurrences include repeated discoveries across trials.

We count diversity in two ways, separately within each table row. A **spelling** records row lengths and joins, identifying reversals. A **path** records the score and the order of rotation classes visited. We start at 1234567 in each direction and take the lexicographically smaller order. Different spellings can visit the same classes in the same order. We still check each spelling for completion.

The [standard family through 70 rows](long_paths.md) uses lengths 6, 4 and 3 and joins 321 and 4321. The last two columns give total counts with counts outside this family in parentheses. We count a path as outside only if all its observed spellings in that sample lie outside. A path with both types is reported separately. This test concerns the scope of that particular search. It cannot establish novelty.

| Starts | Policy | Successful trials | Occurrences | Spellings (outside) | Paths (outside) |
|---|---|---:|---:|---:|---:|
| Nine | Gaps | 0/13 | 0 | 0 | 0 |
| Nine | Structural | 0/13 | 0 | 0 | 0 |
| Nine | Structural + propagation | 0/13 | 0 | 0 | 0 |
| Nine | Crossover | **10/13** | 40 | 17 (11) | 15 (9) |
| Mixed | Gaps | 5/51 | 15 | 11 (8) | 9 (6) |
| Mixed | Structural | 2/51 | 6 | 6 (4) | 5 (3) |
| Mixed | Structural + propagation | 0/51 | 0 | 0 | 0 |
| Mixed | Crossover | **21/51** | 68 | 40 (30) | 33 (23) |

Including unmatched final trials, the pilot made 71,358,227 attempts across 266 trials. The 65 written survivors reduced to **56 spellings** (44 outside) and **45 paths** (33 outside). Eleven paths had two spellings each. None had both types of spelling. All 65 exact verdicts were reproduced locally. The longest replay took 36,938 nodes, below the one-million-node cap.

## A second completion check

The native solver tries an orientation for each loop. A separate [Python solver](../experiments/map_elites/component_check.py) ignores orientation. It represents each connected component by a bit set of incident loops. Joining six components removes any remaining loop that touches more than one of them. Such a loop would close a cycle.

At each decision, take the component with fewest exits. A connected completion must use at least one of them, so branch on its first included exit and exclude earlier alternatives on later branches. A search that reaches a cap is inconclusive. Changing the initial alphabet changes tie breaking and provides another way to search the same tree of possibilities.

The independent procedure accepted 92 witnessed forests when restricted to their listed loops. It rejected the nine blocked parents and **all 56 pilot spellings**. One initial traversal hit its 100,000-node limit. The final check varied the alphabet and obtained a completed rejection for every spelling.

## Where do survivors fail next?

After seeing the pilot, we [tested a stronger rule](../experiments/map_elites/split_check.py) on the saved paths. When a component has exactly two possible exits, a connected forest must use at least one of them. Try including each loop separately, then follow only compulsory choices. An isolated component proves that this loop cannot occur in a completion of the current path. If both exits fail, we can reject the path immediately.

When no single pair proves failure, forbid all loops that failed individually and repeat forced contraction. This can expose further two-exit components. Stop if a round makes no progress. The test only concerns a fixed path. A later edit can restore a blocked exit.

| First decisive event | Pilot spellings | Pilot paths |
|---|---:|---:|
| Both exits of one component fail in the first round | 32 | 27 |
| Combining failed choices in the first round isolates a component | 4 | 3 |
| A later round proves failure | 9 | 7 |
| Still undecided | 11 | 8 |

This accounts for 37 of 45 pilot paths without a full tree search. We tested all 56 spellings and found no difference between spellings of the same path. The rule preserved all 14 feasible control routes and detected the original nine failures before any split. The full solver was still needed for the eight undecided paths. This diagnostic was separate from candidate generation.

## Larger comparison

All 40 scheduled inputs returned on 29 December 2026. Each used 16 search processes on eight CPU cores, a window of 3,620 seconds and a 16-second maximum per trial. The same early stopping rules applied as in the pilot. Modal preempted and restarted seven inputs. Each index contributes its single completed result. Counts exclude work lost on interruption. The seeds and time limits differ from the pilot, which we report separately.

We matched all four policies on 47,594 seeds. The table includes 190,376 trials. The 2,118 trials from incomplete groups at the ends of the time windows contribute only to the overall totals. A trial is successful here if any path survives compulsory joins.

| Starts | Policy | Successful trials | Occurrences | Spellings (outside) | Paths (outside) |
|---|---|---:|---:|---:|---:|
| Nine | Gaps | 1,393/9,522 | 4,867 | 106 (88) | 75 (57) |
| Nine | Structural | 18/9,522 | 50 | 23 (18) | 16 (11) |
| Nine | Structural + propagation | 11/9,522 | 28 | 14 (8) | 13 (7) |
| Nine | Crossover | 9,518/9,522 | 38,060 | 189 (146) | 135 (92) |
| Mixed | Gaps | 11,538/38,072 | 37,758 | 329 (281) | 226 (178) |
| Mixed | Structural | 4,481/38,072 | 11,776 | 164 (137) | 116 (89) |
| Mixed | Structural + propagation | 2,681/38,072 | 7,060 | 115 (92) | 88 (65) |
| Mixed | Crossover | 35,745/38,072 | 139,529 | 509 (436) | 327 (254) |

From the nine blocked routes, the crossover variant alone succeeded on 8,100 seeds. On another 1,418 it succeeded alongside at least one other method. All four methods failed on the remaining four. On mixed starts the corresponding counts were 22,941, 12,804 and 1,519, with 808 seeds where only the other methods found survivors. Crossover, selection, descriptors and scoring changed together. The comparison measures that combination.

### How many different paths did we reach?

All 192,494 trials together made **194,922,222,870 attempted edits**. The native Windows solver reproduced the Linux verdicts and node counts for all 6,318 distinct pairs of written route and starting permutation. The 613 spellings include 538 outside the standard family. Of the 393 main paths, 318 were observed only outside it. No path had spellings on both sides of this boundary. Counts overlap between methods and starting sets.

The ten most frequent paths accounted for 131,975 of 241,632 occurrences (54.6%). Just 58 paths occurred once. In order of scheduled input index, the cumulative path counts were as follows.

| Inputs included | 1 | 5 | 10 | 20 | 30 | 40 |
|---|---:|---:|---:|---:|---:|---:|
| Distinct main paths | 188 | 259 | 297 | 346 | 375 | 393 |

The last ten inputs added 18 paths. This is a description of the sample, with no claim that the search has exhausted the family.

### How many different loop problems did we reach?

The [review of the larger study](https://github.com/richardms/superperm-search/pull/286) suggested counting the completion problems themselves. We reproduced the grouping in [loop_groups.py](../experiments/every_path/loop_groups.py) with an [independent recount](../experiments/map_elites/graphs.py). In each direction start at 1234567. Record the score, the occupied rotation classes and every available loop. A loop is available if the path does not forbid it and it meets at most one occupied class. Take the smaller of the two tuples.

The 393 paths reduce to **372 distinct fixed-path problems**. Nineteen keys each cover multiple paths. No path order maps to multiple keys in these data. All 45 pilot keys reappear, leaving 327 additional problems relative to that pilot. The reviewer also reported independent rejections for all 372 using the component solver, including the 19 left open by the two-exit test.

Equal keys give the same unrestricted whole-loop choices for a fixed path. This comparison assumes no barred symbol. Different spellings of the same problem can still offer different edits, so we retain them and never reject a descendant on this basis.

### How much does the two-exit check explain?

| First decisive event | Spellings | Paths |
|---|---:|---:|
| Both exits of one component fail in the first round | 501 | 314 |
| Combining failed choices in the first round isolates a component | 39 | 29 |
| A later round proves failure | 46 | 31 |
| Still undecided | 27 | 19 |

The diagnostic explained **374 of 393 paths (95.2%)**. The remaining 19 (4.8%) include 13 outside the standard family. Every spelling of a given path landed in the same category. The full solver rejected all 19.

### Is it faster?

We [timed both methods](../experiments/map_elites/timing.py) on the same 613 representatives. For each spelling we chose the lexicographically first recorded pair of route text and origin. We prepared the main path and solver input once, then ran one pass per method on one Windows CPU thread. Each pass used one persistent C++ solver. CPU time sums the Python driver and solver, including process startup and communication. The native-only pass ran first.

| Method | Calls to C++ | C++ search nodes | CPU seconds | Elapsed seconds |
|---|---:|---:|---:|---:|
| Full solver alone | 613 | 640,473 | 2.75 | 3.22 |
| Python two-exit check, then full solver if needed | 27 | 168,190 | 7.44 | 8.06 |

The diagnostic left 27 of 613 spellings (4.4%) undecided. Its Python overhead outweighed the savings from fewer native calls. The combined pass took 2.7 times as much CPU time. This single paired measurement concerns these implementations on saved paths. It does not measure generation speed or predict the cost of a compiled probe.

## Local comparison of parent selection

Does reducing the priority of frequently rediscovered paths increase the number of different completion problems we find per CPU hour? We froze the 241,632 occurrences in the larger study before generating any local candidates. For each new survivor we counted how often its path order and its completion problem occurred in that archive. A problem is called new here only when it was absent from that archive.

We compared the crossover policy against the same policy with a discount during parent selection. In a tournament of candidate parents we subtract the following quantity from the usual quality of a score-20 survivor, with `o` and `g` its historical order and completion counts.

```text
0.20 × (min(10, log2(1 + o)) + min(10, log2(1 + g)))
```

An unseen order and unseen problem together receive no penalty. A frequent survivor can lose up to four points. We keep the original archive replacement rule, random exploration and crossover. An old path remains eligible for editing. We make no inference about a partial path or a future edit from the completion test on its parent.

Each of the two starting sets had 24 fresh seeds. We alternated the order of the two methods and used the same starting routes within each pair. Both methods continued past four survivors to make exactly 240,000 attempts per trial. This gives 48 matched pairs and 23,040,000 attempted edits. Fixed work lets a method that finds a survivor early continue exploring. Success rates are not directly comparable with the timed study.

The [trial driver](../experiments/map_elites/run_arms.py) measured the CPU time of one native process per trial on a single Windows thread. This includes startup and loading the same history in both methods. It excludes the later exact checks and Python recount. Count each order or completion problem once per method, then divide by the CPU hours used by that method. The resulting rates describe this sample. Repeated discoveries make linear extrapolation unreliable.

### Results of the 48 matched pairs

| Method | Trials with survivors | Occurrences | Spellings | Orders | Loop problems | CPU seconds | Problems per CPU hour |
|---|---:|---:|---:|---:|---:|---:|---:|
| Crossover | 27/48 | 317 | 77 | 51 | 49 | 98.20 | 1,796 |
| Crossover with discount | 27/48 | 256 | 53 | 37 | 35 | 100.70 | 1,251 |

The discount changed 29,362 parent choices across 27 trials. Both methods have identical behaviour up to the first survivor. In the other 21 pairs neither method found one, and the deterministic counters agreed. The discounted method found more different problems in eight pairs, fewer in twelve and the same number in 28.

From the nine blocked starts the ordinary method reached 45 problems and the discounted method reached 28. From mixed starts the counts were 27 and 23. Counting across both starting sets, the methods shared 29 problems. Twenty appeared only with ordinary crossover and six only with the discount.

Across both methods, 84 spellings represented 57 orders and 55 completion problems. **No order or completion problem was new relative to the frozen archive.** The two-exit test left 12 problems undecided. We reran the native solver on all 124 distinct pairs of spelling and origin. All failed exact completion below the node cap. [Saved evidence](../experiments/map_elites/evidence/novelty.json) · [Recount and replay](../experiments/map_elites/novelty.py)

### Decision

Keep ordinary crossover. This discount yielded about 30% fewer different problems per CPU hour in this sample. The paired results offer little evidence that discouraging previously successful parents helps, and the discount cannot change which survivor appears first. A next test could diversify the initial routes before the first survivor, matching the CPU budget and counting problems absent from the same frozen archive. The present experiment cannot rule out other ways to encourage diversity.

## Starting routes before the first survivor

We moved the diversity choice to the start of the trial. The comparison uses ordinary crossover throughout. We vary two things separately, the pool of routes and how we pick twelve of them.

| Pool | Routes | Source |
|---|---:|---|
| Original | 273 | The previous mixed starting pool, with up to ten gaps |
| Published | 288 | Three equal samples of previously rejected paths through 70 rows |
| Previous survivors | 372 | One representative of every fixed-path completion problem in the 40-input study |

The published pool contains 96 paths from each of the [through 58](every_path.md), [59 to 66 and 67 to 70](long_paths.md) row archives. Within each band, we sort the 1,024 largest recorded step counts in descending order and break ties by route text. We take the first 96 distinct loop problems absent from the old starting routes and the 40-input archive. This biases the pool towards harder cases under the earlier solver. It is not a uniform sample of all paths. For previous survivors we take the lexicographically first mirror-normalised spelling of each problem. A rejection applies to the unedited path. Its neighbours can have different completion options.

**Random** sampling makes twelve uniform draws with replacement, as in the mixed baseline. **Spread** sampling begins with the same first draw. Each further draw maximises the smallest distance to any route already chosen. Distance is the count of differing bits across the 720 occupied-class flags and 840 usable-loop flags in the canonical direction. A seeded shuffle breaks ties. This gives twelve different keys. The comparison includes the effect of avoiding duplicates. Several starting routes can still compete for one archive cell.

We use 24 seeds, rotating the execution order of the six conditions. Each trial starts a fresh archive. We reset the random generator before editing to keep the initial edit seed the same despite any tie breaking during insertion. Every trial makes 240,000 attempts on one CPU thread. We suppress the original seed spellings, the twelve selected starters and their reversals. All subsequent surviving spellings are retained for checking.

We count a completion problem as **fresh** only if its exact masks are absent from the entire 40-input archive and all three starting pools, including unselected routes and the nine earlier failures. This is a comparison with a fixed reference set. Different keys may still be equivalent under other symmetries. We make no claim of global novelty.

### Which starting routes worked?

The [144 saved trials](../experiments/map_elites/evidence/starts.json.gz) made 34,560,000 attempted edits. Each row below covers 24 trials. The distance column gives the median of the smallest pairwise distance among each trial's twelve starters. The first fresh column gives the median edit number among trials with a fresh problem. Rows can share discoveries.

| Starting pool | Selection | Distance | Trials with survivors | Trials with fresh problems | First fresh | Distinct problems | Fresh problems | Fresh per CPU hour |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Original | Random | 416 | 9 | 1 | 166,635 | 77 | 1 | 73 |
| Original | Spread | 618 | 7 | 0 | — | 64 | 0 | 0 |
| Published | Random | 398 | 24 | 18 | 6,731 | 113 | 12 | 718 |
| Published | Spread | 650 | 24 | 19 | 27,678 | 131 | 20 | 1,209 |
| Previous survivors | Random | 138.5 | 24 | 23 | 2,026 | 461 | 168 | 9,839 |
| Previous survivors | Spread | 668.5 | 24 | 24 | 1,292.5 | 427 | **182** | **10,807** |

Changing pools had the largest effect. With previous survivors, spread sampling found more fresh problems in 18 of 24 pairs and fewer in six. The two methods shared 151 fresh problems. Random sampling added 17 of its own and spread sampling added 31. Spread sampling found fewer total problems in this pool, but more that were absent from the reference set. Its yield of fresh problems per generator CPU hour was about 10% higher. This rate includes process startup and loading counts, and excludes pool preparation, exact checks and analysis. No assumption of a sustained hourly rate is justified.

On published starts the two methods shared nine fresh problems. Spread sampling won ten pairs, lost twelve and tied twice. Its larger total came from covering more different problems across seeds. Original starts produced a single fresh problem across both methods. Random draws included repeated keys in 12 of the 72 trials across the three pools. A comparison against random sampling without replacement would separate the effect of avoiding duplicates.

### Did any new candidate get further?

The 17,795 survivor occurrences reduced to 1,916 spellings, 643 orders and 545 distinct loop problems. Of these, 214 problems were absent from the old 40-input archive. Four were present among the starting routes. Removing them left **210 fresh problems** against a reference of 926 keys. Of the 210, 189 appeared only with spellings outside the standard family through 70 rows. Here, scope is computed over all observed spellings of a problem.

We took the lexicographically first canonical spelling of each fresh problem for the two-exit diagnostic. Both exits of one component failed immediately in 155 cases. Combining individually failed choices in the first round exposed 21 more. Later rounds resolved the remaining 34. **None escaped the two-exit check.** Independently, the full native solver rejected all 6,553 distinct pairs of spelling and starting permutation. The [replay](../experiments/map_elites/starts/recount.py) matched every verdict and node count. The largest search used 67,313 nodes, with no capped cases.

## Three starting strategies on the 19 resistant problems

**None of the seven fresh problems survived the two-exit test.** The 19 parents that resisted this test had all failed exact completion. We asked whether editing those parents would produce *new* problems that were similarly hard to reject, and whether selecting twelve different parents would help. This comparison holds the pool of 19 fixed. A comparison against a size-matched pool of other parents remains open.

### How the starts were matched

We used the first canonical spelling in lexicographic order for each of the 19 qualifying mask pairs from the original 372. We checked all 613 prior spellings for consistent pass or fail decisions within each key. The [schedule](../experiments/map_elites/resistant/plan.py) takes consecutive integer seeds above 620,000,000. Within each of 20 rounds we keep the first seed to produce each possible first route. That gives 380 matched triples with each route starting exactly 20 triples.

Every trial starts with twelve draws. **Random** allows repeats. **Unique** follows the same stream of uniform draws, skipping repetitions. **Spread** starts with the same first draw and uses the earlier farthest-first rule. The three trials use ordinary crossover, separate archives, the same editing seed after insertion and 240,000 attempts each. The first six trials on the PC and on Linux matched on all deterministic fields, including 522 hits. The Linux results include those trials once. We used 30 parallel single-worker trials on a temporary 32-vCPU RunPod instance.

We froze the reference before generation. It includes all 926 previous reference problems and the 210 fresh problems from the starting-pool study. A problem is fresh here if its pair of exact masks is absent from these 1,136 keys. Shared discoveries count once in the union. A trial with a fresh problem can rediscover a problem also found by another trial.

### Results

The [1,140 trials](../experiments/map_elites/evidence/resistant.jsonl.gz) made 273,600,000 attempted edits. The primary outcome was a fresh problem that the two-exit probe could not reject. All methods scored zero.

| Strategy | Trials with repeated starters | Distinct starter sets | Distinct problems | Trials finding a fresh problem | Fresh problems | Fresh problems passing the probe |
|---|---:|---:|---:|---:|---:|---:|
| Random | 377 | 380 | 191 | 12 | 5 | 0 |
| Unique | 0 | 379 | 188 | 4 | 4 | 0 |
| Spread | 0 | 10 | 181 | 9 | 4 | 0 |

Starter sets ignore order and multiplicity. Spread increased the median minimum distance between starters from 11 for Unique to 26, but repeatedly chose the same few sets. On per-trial fresh counts, Spread beat Unique nine times, lost four and tied 367 times. Each found one fresh problem the other missed. Random and Spread tied in 359 of 380 triples. The small differences in total discoveries give little basis for preferring any one strategy.

The 95,338 survivor occurrences represent 289 spellings, 203 orders and 196 completion problems. The cumulative union of fresh problems after each quarter was 5, 6, 7 and 7. All seven were seen only outside the standard family through 70 rows. Every one failed both exits at a component in the first round. Seventeen previously seen problems resisted the probe. None of those was fresh.

The [native solver](../experiments/map_elites/evidence/resistant_checks.json) rejected one representative of each of the 196 problems with no caps. A separate component search confirmed all seven fresh rejections and all 17 undecided cases. We then [checked all 1,093 distinct pairs of written route and starting permutation](../experiments/map_elites/resistant/labels.py) without grouping by mask. All failed, using 1,600,831 nodes in total and at most 49,765 for one case. No cap or record occurred.

**Decision.** Stop scaling this pool alone. A useful next comparison would draw the first route from the 19 resistant problems and the other eleven from the wider survivor pool. Use the same editing seeds and compare with twelve draws from the wider pool. Freeze the seven new problems into the reference before measuring fresh survivors. The different reference sets and budgets prevent a direct comparison of discovery rates with the 144-trial study.

These sampled outcomes apply to the tested fixed paths. They leave the independent exhaustive folding search unchanged and give no general exclusion at length 5,904.

## One resistant starter among eleven broader routes

The [first local round](../experiments/map_elites/evidence/mixed_first.jsonl.gz) covers 19 matched triples, one per resistant starter. The reference now includes the seven recent discoveries, for 1,143 problems in total. This is the first of 20 rounds available in the [schedule](../experiments/map_elites/resistant/mixed.py). All counts here come from this round alone.

For the **broad** control, sample twelve different routes from all 372 earlier survivors. For the **mixed** trial, replace the first route with a resistant one absent from the twelve. Keep the other eleven in order. The control can already include resistant routes. In twelve pairs the change went from zero resistant starters to one. In six pairs another resistant starter was present among the eleven and the first route was ordinary. In one pair the first route was already resistant. As a third comparison, **recent** starts use twelve distinct routes from the 210 plus seven subsequent discoveries. Every triple uses the same edit seed for all three methods. The same first six local trials counted once in the 57.

| Pool | Observations | Distinct problems | Trials with a fresh problem | Fresh problems | Fresh problems passing the probe |
|---|---:|---:|---:|---:|---:|
| Broad | 5,821 | 466 | 2 | 2 | 0 |
| Mixed | 5,465 | 459 | 2 | 2 | 0 |
| Recent | 10,095 | 389 | 4 | 1 | 0 |

The broad and mixed trials tied on fresh counts 17 times and won once each. They shared one discovery, which was also the only one found by recent starts. In the twelve zero-to-one pairs the broad control won once and eleven pairs tied. There is little evidence here that forcing a resistant starter helps. The sample is too small to establish equivalence.

In 13,680,000 attempts, 21,381 observations reduced to 1,962 spellings, 621 orders and 521 mask pairs. All three fresh problems failed both exits in the first round. An independent solver rejected those three and the 17 previously seen undecided cases. The [representative checks](../experiments/map_elites/evidence/mixed_first_checks.json) and all 6,167 labelled checks completed with zero successes and zero caps. The labelled replay used 8,978,072 nodes, at most 60,947 in any one check. These fixed-path results give no general exclusion.

## Joining resistant routes to every survivor

We adapted the cut-and-join method from [#305](https://github.com/richardms/superperm-search/issues/305) and [#306](https://github.com/richardms/superperm-search/pull/306) to a different population. Our parents all reached score 20 and failed completion. The 592 chosen spellings represent 372 original problems, 210 from the starting-pool study, seven from the resistant pool and three from the mixed round. The reference for measuring novelty now contains 1,146 problems.

The [enumerator](../experiments/map_elites/splice.cpp) takes each of the 19 resistant parents on the left and all 592 on the right, including itself. It reads both in both directions, keeps at least eight whole rows from each and replaces the join at the cut. The final row on each left fragment contributes its row length less five for a three-letter join or ten for a four-letter join. An index by suffix score selects all cuts that give 20. We try every permutation of those three or four letters. Reversing a route covers the opposite parent order. A trial here counts a cut and a join, including duplicates.

| Join | Trials | No repeated class | No initial gap | Survived compulsory joins | Spellings | Problems | Fresh |
|---|---:|---:|---:|---:|---:|---:|---:|
| Three letters | 27,265,974 | 234,424 | 150,950 | 111,473 | 398 | 356 | 2 |
| Four letters | 115,447,656 | 190,876 | 12,785 | 742 | 8 | 8 | 0 |
| Union | 142,713,630 | 425,300 | 163,735 | 112,215 | 398 | 356 | 2 |

The [38 saved parts](../experiments/map_elites/evidence/splices.json.gz) retain one witness per spelling modulo reversal within each part. Python independently counted eligible trials and reconstructed each retained spelling from its two parents and the replacement join. It checked class occupancy and forced joins for each distinct spelling. Both new problems failed both exits on the first round. The exact solver used 52 and 51 nodes respectively, and the independent component search used 33 and 32. Both returned dead. A separate replay in both directions rejected all 795 distinct readings, using 819,258 nodes in total and at most 61,593 per case. No solver reached its limit.

The eight spellings from four-letter joins also arose from three-letter joins elsewhere on the route. That overlap motivates broadening the three-letter experiment first. It says nothing definitive about four-letter joins in other populations.

## All pairs of the 592 parents

The [wider search](../experiments/map_elites/join_pool.cpp) allows a cut after any whole row, including the last. It also allows a single retained row on either side. Every retained prefix, with its old final join removed, is the mirror of a suffix of the reversed parent. We therefore list every distinct nonempty suffix in either reading of the parents. Reversing the first suffix gives the prefix. We take unordered pairs including the diagonal because reversal swaps the two suffixes and permutes the six possible joining orders. We keep all six orders. With three-letter joins the two suffix scores must sum to 20.

There were 26,688 distinct suffixes. Of these, 891 long suffixes occurred in the resistant parents, 25,591 other long suffixes occurred only in the wider pool and 206 contained fewer than eight rows. A short end on either side puts the pair in the short group. Among the remaining pairs, a suffix occurring in any resistant parent puts the pair in the control group. This convention gives disjoint attempts, although several choices can produce the same spelling or completion problem.

The [35 parts](../experiments/map_elites/evidence/pool.json.gz) use a reference of 1,148 problems including the two just discovered. The control generated **exactly the same set of 398 spellings** as the previous three-letter enumeration, with 5,448,972 attempts in place of 27,265,974.

| Pair | Attempts | No repeated class | No initial gap | Survived compulsory joins | Spellings | Orders | Problems | Fresh |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Resistant control | 5,448,972 | 25,396 | 11,320 | 5,364 | 398 | 356 | 356 | 0 |
| Other long pairs | 67,620,852 | 190,581 | 73,696 | 33,747 | 1,212 | 578 | 544 | 9 |
| At least one short end | 2,020,194 | 34,400 | 19,850 | 9,470 | 988 | 618 | 605 | 8 |
| Union | 75,090,018 | 250,377 | 104,866 | 48,581 | 1,373 | 645 | 609 | 12 |

Five of the twelve fresh problems arose both ways. Four came only from the long pairs and three only from short ends. Each failed both exits on the first round and both solvers rejected all twelve. The full replay rejected all 2,743 distinct readings with no caps, using 3,876,940 nodes in total and at most 61,593 per reading. This comparison tests the chosen spellings. Different spellings of a single completion problem can yield different fragments.

The short group reached eight new problems in about 2 million attempts, close to the nine in 67.6 million other long pairs. This describes a fixed set of cuts. It motivates generating short ends directly, without assuming that other pools will have the same yield.

## Generating short ends directly

We replaced one end of a retained fragment from the same 592 parents with a new section of one to seven rows. Each new row has length one to six. All joins inside the new section and the join to the retained fragment use any permutation of three letters. Both readings of every parent are available. We skipped sections already present in the pool because the preceding all-pairs run had covered them.

The [first run](../experiments/map_elites/evidence/ends.json.gz) enumerated the one-, two- and three-row sections directly against a reference of 1,160 problems. The [extension](../experiments/map_elites/evidence/ends_long.json.gz) grew sections a row at a time. A repeated rotation class cannot be undone by further growth at this end. The best retained fragment has score 22, so the new section needs at least −2. Each remaining row can contribute at most one. We cut off a partial section when even this would fall short.

For lengths one through three the faster generator reproduced the entire set of eligible new sections and the counts from direct enumeration. We then applied it to lengths four through seven, adding the one new problem from the shorter run to the reference. An independent count by score gives the size of the unfiltered product. It is much larger than the number of actual trials. The table counts only trials left after removing previously used ends and sections with an internal collision.

| New rows | Eligible new sections | Joins tried | No repeated class | No initial gap | Surviving spellings | Problems | Fresh |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | 37 | 51,006 | 9 | 7 | 0 | 0 | 0 |
| 3 | 273 | 178,146 | 557 | 216 | 2 | 1 | 1 |
| 4 | 1,257 | 854,472 | 1,682 | 538 | 7 | 5 | 0 |
| 5 | 4,760 | 3,318,570 | 3,334 | 1,078 | 8 | 6 | 0 |
| 6 | 18,258 | 12,954,054 | 10,216 | 3,109 | 17 | 14 | 0 |
| 7 | 67,997 | 47,723,610 | 25,983 | 6,187 | 84 | 34 | 0 |

The 92,582 new sections produced 65,079,858 actual joins. A spelling can occur at several lengths. The two three-row survivors represented the same fresh problem. Both exits failed on the first round, and the native and independent checks rejected it in 18 and 41 nodes respectively. The four readings failed in 146 native nodes altogether. Lengths four through seven produced 84 distinct spellings in total, representing 34 problems already in the enlarged reference. A replay of all 168 readings rejected them in 96,167 nodes, at most 13,723 per case. No caps or successful completions occurred.

**Decision.** Stop expanding this one-end family for now. The new cases passed compulsory joins but failed as soon as we tested both choices at a component with two exits. A useful next test would keep the two failure explanations and change two intervals in the same edit, one affecting each explanation. Compare that with two randomly placed changes under equal edit counts. Measure new problems that resist the two-exit test and check every survivor exactly. The present results cover only this parent sample and these allowed joins. They do not exclude a string of length 5,904.

## Changing two intervals together

We applied the [two-interval search](../experiments/map_elites/paired_search.cpp) to 607 parents. They include the earlier 592 and the fifteen distinct problems added by the two cut studies and new endings. We fixed the reference at 1,161 problems before the comparison. The goal was a fresh problem that would survive the two-exit check. Every survivor still needs exact completion.

### Choosing the changes

A replacement preserves the entry and exit permutations of the interval. Its number of rows can change. Each edit removes at least one row, keeps the terminal row outside the interval and must change both boundary rows of the interval. A pair must leave at least one original row between the edits. We allow a score loss in one interval if the other makes it up. We also allow an edit to reuse a rotation class removed by its partner. This permits some changes that could never be applied one at a time.

The [catalogue](../experiments/map_elites/paired_search.cpp) contains simple fragments whose outgoing join reaches a class outside the fragment. Cost is the number of rows less the score, with a four-letter join costing five more than a three-letter join on the same row. Both old and new lengths are at most the width. The cost limit applies to each new fragment. The smaller catalogue used width 11, cost at most 9 and an absolute score change of at most 4 per interval. The deeper catalogue used 13, 11 and 5. They contained 1,335,056 and 18,207,637 fragments respectively.

For each parent, [the planner](../experiments/map_elites/paired/plan.py) contracts forced loops, then takes the first pair of exits in mask order for which both choices lead to isolation. It records the loops incident to the first stranded component on each branch. A row gets one weight per branch, summing the number of shared incident loops over its classes. An edit takes the weights of rows from which it removes at least one class. This measures proximity to a failure. It gives no guarantee that an exit actually opens.

Assign the two edits to different branches in the better of the two orders. First maximise the smaller assigned weight, then their sum. Random priority breaks ties. If no failed pair is available all weights are zero. Of 607 parents, 472 had positive weights for both branches somewhere in the route. Two had weights for just one branch. The other 133 had none.

The random and guided methods each take the first quarter of legal pairs, rounded up separately for each parent. They use the same pseudorandom priorities. We separately test every legal pair and every qualifying single edit. No parent hit the 200,000-choice limit. The full set contains both samples. We count attempts before discarding repeated spellings within a parent and method.

### Matched results

The two [smaller](../experiments/map_elites/evidence/paired_pairs.gz) and [deeper](../experiments/map_elites/evidence/deep_pairs.gz) archives came from a temporary RunPod CPU instance. The first six parents at each depth matched the Windows controls byte for byte after decompression, including all spellings and counters. These controls count once in the 607.

| Width | Selection | Attempts | Surviving occurrences | Distinct problems | Fresh | Fresh surviving both exits |
|---|---|---:|---:|---:|---:|---:|
| 11 | Single edit | 19,744 | 8,233 | 500 | 8 | 1 |
| 11 | Random quarter | 40,966 | 12,479 | 263 | 6 | 0 |
| 11 | Guided quarter | 40,966 | 4,893 | 244 | 6 | 1 |
| 11 | All pairs | 163,051 | 49,062 | 303 | 12 | 1 |
| 13 | Single edit | 32,533 | 10,247 | 508 | 14 | 1 |
| 13 | Random quarter | 113,808 | 16,379 | 266 | 12 | 0 |
| 13 | Guided quarter | 113,808 | 4,568 | 205 | 8 | 1 |
| 13 | All pairs | 454,315 | 65,068 | 310 | 16 | 1 |

At width 13, 105,003 pairs exchanged score and 95,362 reused a class released by the other edit. These sets can overlap. Guidance put positive weight on both targeted edits in 43,833 attempts against 14,291 at random. Yet it won on the number of fresh problems for just four parents, lost for eight and tied for 595. The two selections differed for 458 parents. At width 11 the corresponding win, loss and tie counts were 3, 4 and 600.

The smaller study found fifteen fresh problems. The deeper study included them all and raised the union to **nineteen**. Fourteen failed both exits immediately. Four failed after combining several failed choices. One remained undecided. The [two independent solvers](../experiments/map_elites/evidence/pair_checks.json) rejected that last representative in 4,242 and 1,033 nodes. The full solver rejected all 520 mask representatives and the independent solver confirmed the 19 fresh problems and 16 older undecided cases. The separate ungrouped replay rejected all 2,666 distinct written routes at origin zero in 2,998,349 nodes, with a maximum of 34,523. No search hit a cap.

The same fresh resistant key arose in both guided samples and from a single edit. In zero-based, half-open row coordinates, parent 570 supplies a guided example by replacing rows [5,11) with `6` and [23,26) with `5[4321]6666`. Parent 35 reaches the same problem by replacing [26,27) with `6[4321]5`. Neither random quarter found it. One such observation is too little to establish an advantage for guidance. The two edits also preserve the permutation at each boundary, limiting how far they can change the path. We next relaxed that restriction.

## Freeing the boundary permutations

The [two-cut program](../experiments/map_elites/bends.cpp) revisits the same 607 parents. It allows the permutation at the far side of each edit to change, which can relabel every later rotation class. The reference now includes all 19 fresh problems from the interval study, giving 1,180.

* **Pivot.** Select any two different row positions in order. Change both encoded rows. Each replacement can use any length from one to six and any three- or four-letter joining order. Keep a pair only if the changes in score cancel.
* **Reverse.** Cut after rows i and k, with k at least i + 2. Reverse the subpath from i + 1 through k, including the corresponding reversal of each internal join. Choose new lengths and joining orders for row i and the last row of the reversed subpath. Preserve the total score. This includes symmetric cases that reproduce the original route.

The terminal row always uses the conventional implicit join. The attempt counts include cuts that fail early when a prefix or middle repeats a class. Python counts the compatible pairs independently using only their scores.

| Method | Compatible choices | No repeated class | No initial gap | Survived compulsory joins | Spellings | Problems | Fresh |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Pivot](../experiments/map_elites/evidence/pivot_turns.gz) | 96,946,332 | 3,226 | 1,920 | 1,134 | 911 | 424 | 1 |
| [Reverse](../experiments/map_elites/evidence/reverse_turns.gz) | 102,397,698 | 91,323 | 84,669 | 78,816 | 1,378 | 612 | 5 |

Reversal found the fresh problem from the pivot test as well. All five failed both exits in the first round. The [exact checks](../experiments/map_elites/evidence/turn_checks.json) rejected 615 mask representatives. The independent solver rejected the five new and 19 previously undecided cases. The separate replay rejected all 2,257 distinct written routes at origin zero, using 2,886,584 nodes in total and at most 61,593 for one route. No cap or completed string occurred.

## Repeating the moves until the queue is empty

A single unsuccessful edit can still lead to a better starting point. We kept every spelling surviving the compulsory joins, including those already known to fail exact completion. We tried the same single and paired interval changes at width 13, the pivot and the reversal. We kept both directions of each written route. Two readings with the same completion problem need not offer the same next move.

The earlier trials had already covered the first 607 routes. Their survivors and the reversed readings supplied another 3,678 routes. Those produced just **ten new readings**. Trying all four moves on the ten added none. The [saved queue](../experiments/map_elites/evidence/walk.json.gz) therefore ends after 4,295 readings including the original parents. Neither the route limit nor the pair limit was reached.

| Work on the 3,688 additional readings | Count |
|---|---:|
| Legal single interval changes | 287,361 |
| Legal interval pairs | 3,644,159 |
| Score-compatible pivots | 1,080,680,158 |
| Score-compatible reversals | 1,139,613,294 |
| Surviving written neighbours, deduplicated within each source | 1,257,815 |

Those ten readings represent five spellings after reversal and four completion problems. Three were new against the 1,185-problem reference. Two failed both exits directly. One failed after combining choices. The [exact checks](../experiments/map_elites/evidence/walk_checks.json) rejected all four and the independent solver rejected the three fresh ones. Testing each reading separately took 538 nodes in total and at most 112 per reading. Nothing hit a cap.

The local replay rebuilt every discovery from its source. It also regenerated the first, middle and final batches on Windows, matching the counters, discoveries and digests of all neighbours for 64 sources. The rest of the enumeration ran on a temporary Linux CPU instance. This is evidence of exhaustion for **these starts, survivor filter and four move rules**. A path through a discarded intermediate, a new kind of move or a different initial route lies outside this test.

## Can the failed branches tell us where to edit?

The earlier priority used proximity to two stranded components. A [review suggestion](https://github.com/richardms/superperm-search/pull/286#issuecomment-8222140684) asked whether the **actual changes to the masks along the failed branches** are more informative. We measured how soon a fixed sample budget recovers problems that were fresh against the original 1,161. This retrospective comparison cannot add a discovery to the full enumeration.

We reconstructed the [failure traces](../experiments/map_elites/evidence/traces.json.gz) in both branches of the first failing two-exit test. We scanned the root component first, then singleton classes in ascending order, appending merged components. We tried two-exit masks in increasing numerical order. Each branch retains the common forced sequence, the chosen exit, subsequent forced loops, terminal class set and all incident loop IDs. Of the 607 parents, 474 had such a witness. We used all 474, including four without legal pairs, without assuming the branches touch disjoint classes.

For each edit and branch we counted two things.

* Occupied bits that changed within the old or replacement interval and lie on a forced loop or in the terminal component.
* Initially usable loop bits that changed for loops meeting that interval and appearing on the path or incident to the terminal component. A loop is initially usable if it is allowed and meets the occupied set at most once.

Both scores use the **joint** result of the two edits. A changed loop can count for both edits. This gives four [weights](../experiments/map_elites/evidence/trace_weights.gz) per candidate. The temporary Linux worker reproduced the entire unannotated width-13 archive byte for byte. Its first six annotated parents matched the Windows run. We independently recomputed 481 weight rows in Python, covering the first and last surviving pair per eligible parent with survivors and every occurrence of a fresh key.

The 454,315 legal pairs gave 453,642 written candidates after deduplication within each parent. The eligible 474 parents contributed 342,195. For each parent and each of 16 fixed seeds we kept a quarter of its distinct candidates, rounded up. Each method selected 85,726 candidates per seed, using identical random priorities for ties. We held the reference, edit count, score and exact decisions fixed. No outcome label enters a ranking.

1. **Random** uses the random priorities alone.
2. **One target** alternates branches across parents and seeds. It rewards the better of the two edits on that branch. The other edit has no separate score. Random ties select between equally ranked legal pairs.
3. **Two targets** assigns the two edits to opposite branches. Of the two assignments it chooses the one maximising the weaker score first and the sum second.

Only 18 eligible parents produced any fresh problems. The complete eligible pool contained 14 fresh problems, just one of which resisted the probe.

| Ranking | Mean survivors per seed | Mean fresh per seed | Fresh across all seeds | Seeds recovering the resistant problem |
|---|---:|---:|---:|---:|
| Random | 12,030 | 8.50 | 14 | 3/16 |
| One target | 4,399 | 1.31 | 2 | 0/16 |
| Two targets | 3,016 | 0 | 0 | 0/16 |
| Smallest positive total, exploratory | 18,924 | 11.94 | 12 | 16/16 |
| Smallest total including zero, exploratory | 19,518 | 10.00 | 10 | 16/16 |

The two methods favouring large changes lost many candidates at the compulsory joins. The two-target method lost to random on the number of fresh problems in 173 parent-seed comparisons and tied in the other 7,411. The one-target method won five, lost 161 and tied 7,418.

**Exploratory follow-up.** After seeing those results we reversed the preference. We summed all four weights, preferring the smallest positive sum and putting zero last in one test, and allowing zero to come first in the other. This counts overlaps more than once. Both recovered the one resistant problem on every seed. Random selection was the only method to cover all 14 across the seeds. Repeated recovery of a single case says little about a different starting population. None of these priorities is a valid reason to discard an edit.

### Testing the rankings on separate starting problems

Before looking at this test we fixed the five rankings above and expanded the comparison set to 1,188 keys. We took one canonical representative for each of the 554 keys in the original reference that was absent from the 607 starting problems. They come from the old seeds and the previously sampled long paths. These are separate inputs to the interval search, although the pools had already been used in earlier experiments.

Only **six** had a first-round two-exit failure. For 548 a component became isolated during compulsory joins, before branching. For this second group we kept just the single forced path and stranded component and set the unused branch weights to zero. We compared random selection and the two minimal-change rules there. The groups are reported separately.

The [complete width-13 run](../experiments/map_elites/evidence/reserve_pairs.gz) included 37,632 single changes and 1,244,258 pairs. The first six parents reproduced the Windows control exactly. Nineteen single and 63 paired results survived, representing 59 distinct written routes. The [native solver](../experiments/map_elites/evidence/reserve_checks.json) rejected all 31 completion problems. The independent solver confirmed seven of those decisions, including all three fresh problems. Single edits added one and pairs added two. All three failed both exits at the first round. The ungrouped replay rejected all 59 in 178,302 nodes with a maximum of 23,633 and no cap.

| Starting failure | Parents | Distinct pairs within parents | Selected per seed | Fresh problems available to pairs |
|---|---:|---:|---:|---:|
| Both exits | 6 | 21,334 | 5,335 | 2 |
| Earlier isolation | 548 | 1,216,332 | 304,288 | 0 |

Among the six, both small-change methods found both fresh problems on all 16 seeds. Random selection found both once, one on ten seeds and neither on five. The two large-change methods found none. Both fresh problems came from **one parent**. Among the 548, random selection averaged 13.69 surviving pairs per seed, the smallest total 30.00 and the smallest positive total 37.56. All those survivors were already known. The independent sample provides no additional resistant case on which to test the apparent advantage.

We checked the six eligible starting routes and all 59 surviving written routes in both directions against the earlier queue. That left 16 additional readings. A [local pass](../experiments/map_elites/evidence/reserve_walk.json.gz) tried 1,374 single changes, 69,371 pairs, 2,576,348 score-compatible pivots and 2,606,220 score-compatible reversals. The 92 surviving neighbours counted within sources were all already known.

The [last local pass](../experiments/map_elites/evidence/isolated_walk.json.gz) tried the two remaining moves on the same representative of each of the 548 initially isolated problems. An independent count from the row scores matched all 119,082,369 compatible pivots and 130,143,198 compatible reversals. The 39 surviving neighbours counted within sources were already known. This covers the four moves on one starting spelling for each of the 1,161 original problems and both readings of admitted survivors. We did not require both readings of an initially isolated input.

### Decision after the two-interval study

The interval trials, two-cut trials, repeated moves and separate starters added 19 + 5 + 3 + 3 = **30 distinct problems** to the original 1,161. Twenty-four failed both exits immediately and five failed when choices were combined. Only one resisted the probe and both exact solvers rejected it. No length-5,904 string was found.

Stop scaling this set of moves and survivors. The queues have emptied, and prioritising these same candidates differently cannot supply a new problem. If we later have genuinely different starting families, small positive changes merit a comparison with random selection. Retain a random sample because it reached problems the priority missed. These results leave the general length-5,904 question open.
