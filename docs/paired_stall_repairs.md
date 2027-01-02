# Can a second region repair the gaps?

The [stranded-ring experiment](stranded_edits.md) replaced 29 rows with 31 rows visiting the same number of rings for the same cost. Changing 55 of the rings gave 18 paths on which the ordinary closing pieces could no longer reach 26 to 31 rings. This study asks whether an earlier edit can make up that loss, then allows both regions to trade rings.

## The fixed rerouting

Use the orientation of the original stall to compare labels. The missing sets across the 18 paths have a union of 31 rings and an intersection of 26.

```
19 22 29 43 84 85 91 97 100 115 118 159 201
209 245 259 279 353 361 364 384 462 558 559 622 693
```

To identify useful positions for the second edit, remove the rows in a trial interval. Keep every entry outside it fixed. A ring with no individual covering piece even after removing the interval must be visited by the replacement itself. Adding rows can only take more pieces away. This test is necessary for the ordinary loop and whole-cycle model. It does not show that any of the remaining pieces can coexist.

Freeing every row before the rerouting leaves zero of the initial gaps compulsory on all 18 paths. Freeing the rows after it, keeping the terminal row fixed, still leaves 16 to 21 compulsory. Try all 29-row intervals before the rerouting. Each leaves between five and twelve of the original gaps compulsory.

Allow a different number of rows but require the same entry at each end, the same ring count and the same join budget in the interval. Search backwards from the target to tabulate short suffixes, then grow forwards, checking actual ring disjointness throughout. Exclude the original spelling of the interval.

| Test | Count |
|---|---:|
| Starting paths | 18 |
| Placements completed | 446 |
| Backward visits | 97,609,678 |
| Forward visits | 51,092,032 |
| Legal replacements, including repeats | 2,675 |
| Replacements changing the main ring set | 2,467 |
| Fewest remaining gaps | 26 |
| Replacements with individual coverage | 0 |

No placement hit a visit or output limit. The ordered output, including one best spelling for each nonempty interval, has SHA-256 `e8fff2caf531236a10d95d9d5877faf23817d35f984e41e6a78700c0cdcee10c` with LF endings.

## Releasing the two intervals together

Return to the 895 originals and free the 29-row interval around ring 636 on the right. For the left interval try 29 rows starting at offsets 0 through 22 inclusive. This gives 20,585 cases. These offsets fit all 895 paths. Some paths have room for additional offsets. Both spellings must change. Each interval keeps its own start and target entries. The first comparison preserves both ring counts and both budgets separately.

First grow the left interval against the exterior of **both** intervals. With up to three alternatives grow the right interval separately against each new left interval. Otherwise grow it once against the shared exterior and test the two ring masks for disjointness before replay. The two orders can explore different subsets under a cap. Every surviving pair is replayed from the first row. Count a transfer when either interval visits a ring previously on the other interval.

A legal pair passes the screen if every remaining ring has an individually available cover and the number of available whole cycles and remaining rings suffice for the score. Run the ordinary exact completion solver on every pass. Save its best remaining component count as a diagnostic. A positive word or an unresolved solver case interrupts that worker for inspection. A limited interval search counts as a sample only.

### Baseline results

The 20,585 cases gave 9,341,610 earlier alternatives and 40,147 legal pairs including repeats. Of those pairs 39,124 transferred rings and all 40,147 changed the set of main rings. None passed the ordinary coverage screen. The smallest number of gaps seen was 18. This is a sample because 964 cases encountered a limit. The ordered output digest is `868d9f1c2505f36b88d512788fc32ce1906ad04a59e898394ca30966a85a4a95`.

| Earlier offset | Cases | Limited cases | Legal pairs | Pairs transferring rings | Fewest gaps |
|---:|---:|---:|---:|---:|---:|
| 19 | 895 | 8 | 1,080 | 934 | 18 |
| 20 | 895 | 88 | 9,342 | 9,190 | 18 |
| 21 | 895 | 259 | 14,391 | 14,307 | 19 |
| 22 | 895 | 537 | 14,198 | 14,193 | 24 |

These four offsets account for 39,011 of the 40,147 observed pairs. Their limits also matter most. Consider case 18,148, source 158 at offset 20. The reference search found 46 legal pairs and 18 gaps in its best pair. Its two-million-comparison cap prevented testing the remaining pairs. Increasing the comparison cap to 500 million and visit cap to 40 million completed this case. The walk counts stayed unchanged, the legal pair count rose to 78 and the best gap count fell to **17**. All 78 pairs transferred rings. This is a useful ranking measure for this experiment. A gap count is not a distance in letters to a shorter superpermutation.

The follow-up family `focus` tries each of the four offsets on all 895 sources with 1, 2 or 3 rings transferred in either direction in the target counts. It keeps the two budgets fixed. The other settings in the driver support adjusting one of the budgets against the other, changing the interval boundaries and varying the total score. A `deep-` prefix extends the search limits for a specified case. Keep deep results separate from the original samples.

We then extended all 964 limited baseline cases, including this control. Of these, 962 finished within the new bounds. Cases 18,134 and 19,924 still reached a limit. The deeper search found 141,402 pairs, including 140,448 that transferred rings. None passed the ordinary coverage test. The best gap count was 14, attained in cases 17,239, 18,134 and 19,029. These counts **replace** the earlier observations on these cases. The digest over just these 964 extended cases, sorted by original index, is `bfc18df1df3bd0af4c152a02b444e9a7bdbd5553ae526289a1fd1ee540f1122f`.

### Shifting the two target counts

Across 21,480 cases, 1,433 produced at least one legal pair. The 31,824 legal pairs include repeats. Every pair exchanged rings and changed the main ring set. None passed the individual coverage screen. Of the 21,480 cases, 6,545 reached a search limit. The ordered output digest is `f617928c7462441348035786176a9a9068e59d2c8ca0a72c7f658e8133d756b7`.

| Change in left ring count | Cases | Limited | Cases giving a pair | Legal pairs | Fewest gaps |
|---:|---:|---:|---:|---:|---:|
| −3 | 3,580 | 1,872 | 6 | 14 | 38 |
| −2 | 3,580 | 979 | 0 | 0 | — |
| −1 | 3,580 | 549 | 21 | 105 | 45 |
| +1 | 3,580 | 909 | 1,116 | 30,531 | 16 |
| +2 | 3,580 | 1,692 | 25 | 644 | 29 |
| +3 | 3,580 | 544 | 265 | 530 | 11 |

The +1 group supplied most pairs. The best coverage came from +3, with three fewer rings on the right. All **165 cases reaching 11 gaps** finished without hitting a limit. They used 157 starting paths. Of these cases, 67 started the left interval at offset 21 and 98 at offset 22. Taking one least-gap spelling per case and identifying reversals gives 81 distinct representatives. These results motivate varying the nearby boundaries while keeping the +3 balance. The capped comparisons leave the other shifts open.

### The same eleven gaps

The 81 representatives all leave the same eleven rings uncovered in the original orientation.

```
30 190 232 334 477 552 592 608 669 693 695
```

The independent check in `focus_gaps.py` starts from the permutation strings in `perm.dat`. It generates every six-ring loop and whole 30-ring cycle by rotating and joining actual letters from all 5,040 starting entries. Grouping by ring sets gives 840 loops and 504 whole cycles. A piece can cover a gap individually if it meets the main at most once and has a reading avoiding the occupied entries. Removing all individually covered rings and the main gives precisely the set above for every saved representative. This tests one best spelling per case. It does not establish the same property for all tied alternatives or a wider closing model.

The `three` experiment retains the +3 balance. Move the left endpoint of the right interval later by up to three rows, reducing padding symmetrically, and extend the earlier interval to the latest end safe for every source. Vary the earlier start over six positions per padding, omitting the already tested offset 22 with 12 rows of padding. The 24 settings give 21,480 new cases.

### Extending the limited focus cases

The extended search revisited only the 6,545 cases that hit a limit. It produced 72,788 legal pairs, with 1,630 cases still limited. The digest for the extended rows alone is `632578895b8eb3e8ae56291f85324fe36f6dbeaf8856826b643d3caebe94ab43`.

Replacing the 6,545 original rows with the deeper results gives 91,315 legal pairs across the 21,480 cases. No pair passed the individual coverage screen. Another 21 cases achieved 11 gaps, all at offset 22 with a three-ring shift left. The 186 best cases now give 88 distinct saved spellings. They still have exactly the same eleven missing rings. The combined digest is `f6d50dfb55c569bf0e308b24452e2d9faa7db5dd6986c41b6ed5572e532f7449`.

### Where can one interval restore coverage?

For each of the 88 saved spellings, remove one interval of consecutive rows. Keep the other entries fixed. Ask only whether each of the eleven missing rings can now be reached by some individual closing piece. This calculation leaves out the replacement itself. It is a necessary test for a replacement that **leaves all eleven rings off the main path**. A replacement that visits some of the eleven directly has fewer rings to cover in this way.

For a piece to become available, at most one of its old contacts with the main can remain. If one remains, a reading of the piece must avoid the occupied entry there. For every permissible choice of retained contact, including none, take the interval spanning all rows with the other contacts. Removing this span releases the piece. If the same row contains the optional contact, losing that contact as well is harmless.

For a fixed left boundary, each gap needs at least one such span contained in the removal. For each gap take the earliest feasible right boundary, then take the maximum across all eleven. Minimise the width over all left boundaries, allowing the removal to include the first or last row.

| Minimum consecutive rows removed | Original representatives | After extending limited cases |
|---:|---:|---:|
| 25 | 8 | 8 |
| 26 | 28 | 30 |
| 27 | 45 | 50 |

**All 88 representatives have a unique shortest interval, and each ends immediately before the final row.** In the positive control below, the zero-based interval is [66, 92) in a 93-row path. A separate regression test checks every 25- and 26-row removal for that path by replaying exterior coverage directly.

All these intervals begin at entry `2415637` and return to `2134567` at the last row. The 25-, 26- and 27-row versions visit 133, 138 and 143 rings respectively, with join budgets 26, 27 and 28. Each has score 3. The 88 intervals have ten distinct row spellings and four distinct sets of rings. Any shared enumeration must still check each outside path for collisions.

This points to moving the right edit towards the free end and retaining the final row. Individual availability does not imply that the pieces coexist, that a replacement can reach the boundary, or that the lower bound holds for a different main path.

### Positive control for transferring three rings

In the focused comparison, case 18,908 uses source 238 at offset 21. Give the earlier interval three extra rings, requiring three fewer on the right. Exactly one left alternative survives, and two new right spellings compose with it. Both change the ring set and transfer rings across intervals. The better pair leaves **11 uncovered rings**. This case finished without a limit. It was reproduced independently on Windows. It is a useful test case for the method and is still short of the necessary coverage.

### Moving the boundaries with three extra rings on the left

All 21,480 cases of `three` ran. Of these, 7,852 reached a limit. We observed 31,356 legal pairs including repeats. Each transferred rings and changed the main ring set. None passed the coverage screen. The best 2,801 cases left 11 gaps. Taking one best spelling from each gave 94 distinct spellings, 72 already in the focused set of 88. All 94 had the same eleven gaps listed above. The digest in index order is `25e0c2fcc0b3ff349426029e6415ea2711eb5d079b50a737d8a57022298ac908`.

We extended all 7,852 limited cases. Of these, 5,327 still reached a bound. Substituting the deeper rows by case number gives 46,796 legal pairs in all, with no coverage pass. The number of cases reaching 11 gaps rose to 3,324. Their saved answers give **exactly the same set of 94 spellings** as before. The extended rows alone have digest `e26397ccdc5cebdc8734b6639a15169669546c1228b1e628057172d37ad23f4c`. The combined digest is `3b15a71962b2b26d5f6c5a168071bfb87ba575a0f082b9f16c87e690bbfefcc9`.

### Rebuilding the whole interval before the final row

Return to the 88 focused paths. Keep the prefix up to entry `2415637` and the final row beginning at `2134567`. Replace everything in between, allowing the replacement to use a different number of rows. For join budgets *b* from 24 through 32 and score changes *d* of −1, 0 or 1, require exactly `5b + 3 + d` rings in the replacement. A three-letter join uses one budget unit and a four-letter join uses two. This gives a total main path score of 21 + *d*.

First forbid only the 368 rings common to all the fixed exteriors. Enumerate replacements that meet the two boundaries, then replay each against every actual exterior to reject collisions. All **27 settings** completed within their limits. We recovered each of the 88 unchanged inputs once at its original budget and score. We count identical oriented paths once within each setting in the fourth column. The same path can occur in more than one setting.

| Total score | Boundary spellings | Legal replays including repeats | Sum of distinct counts per setting | Fewest gaps |
|---:|---:|---:|---:|---:|
| 20 | 882 | 48,472 | 5,510 | **8** |
| 21 | 218 | 12,609 | 1,431 | 11 |
| 22 | 271 | 15,323 | 1,727 | **8** |

Under the ordinary closing rule, scores 20, 21 and 22 need zero, one and two whole cycles respectively. At score 20 we count only individual coverage by six-ring loops. At higher scores we also allow individual coverage by whole cycles. No path had complete individual coverage.

The independent check in `tail_audit.py` reconstructs one least-gap path per nonempty setting from permutation strings. The three saved score-20 paths with eight gaps (budgets 26–28) lack rings `122 357 477 552 669 693 695 714`. The four at score 22 (budgets 25–28) lack `190 232 477 552 669 693 695 714`. Each of those four has just one available whole cycle and needs two. The two groups share six uncovered rings. These lists describe the saved examples only. Other tied paths, different boundaries and more general closing pieces remain open.

The exported input SHA-256 is `59a7e0ce50227727d42fb9d0e163895ed410a73ac159fce23f0f38fcf150828f`. The combined output SHA-256 is `77ef0617051d090e4deeb554232c7fe8e336d7bb309485f32e64e4435b537152` in the command order below with LF endings.

### Which shifted paths add new suffix searches?

The 94 shifted paths include 22 spellings absent from the 88 focused examples. In each of the 94, the shortest release interval again runs from `2415637` to `2134567` immediately before the final row. Its width is 25 rows in 10 examples, 26 in 34 and 27 in 50.

Once the interval is removed, only the prefix and final row determine the exterior. The original 88 paths give ten distinct exteriors. The 94 shifted paths also give ten, of which eight overlap the earlier ten. All the removed segments occur among the original ten segment spellings. So only **two new exteriors** need a suffix search. For each, `three_gaps.py` takes the lexicographically first saved spelling as a control.

We repeated the 27 settings on just these two exteriors. Both controls returned at budget 28 and score 21. The 378 rings common to these exteriors gave the following results. No setting hit a limit and no replay passed individual coverage.

| Total score | Boundary spellings | Legal replays | Fewest gaps |
|---:|---:|---:|---:|
| 20 | 558 | 1,116 | 8 |
| 21 | 113 | 226 | 11 |
| 22 | 110 | 220 | 10 |

The saved score-20 examples at budgets 26 and 27 have the same eight uncovered rings as before. This comparison covers the 12 distinct exteriors obtained from the saved paths. The remaining limited cases and alternative tied paths may yield others.

The two additional inputs together have SHA-256 `81fb3ced41d2332a99688144ae9a84c3e47800676788afc8597f01102d9bef87`. The corresponding output digest is `a4fbed525cdad272a0d94c6d03148cd1e921ec3db7b71051a5d426e7668904f7`.

### Four five-gap examples at score 20

The `near` family allows the total score to change. Cases 3,721, 3,839, 4,121 and 4,239 start the left interval at offset 20 on sources 891, 894, 886 and 889 respectively. Each keeps both join budgets and the left ring count unchanged while removing one ring on the right. All four finished within their bounds. Their saved paths are distinct and leave the same **five uncovered rings**.

```
24 59 460 477 672
```

All four output rows matched on independent Windows replays. For example, case 3,721 gave 441 left alternatives and 78 legal pairs. Of those, 62 exchanged rings. The native paired screen counts individual coverage using all available pieces. This can be optimistic for a score of 20 because whole cycles cannot be used. We checked the four saved paths directly from permutation strings with just the 840 six-ring loops. Each still has exactly these five gaps and no available whole cycle.

In all four, the unique shortest interval whose removal restores individual loop coverage of these five rings is **rows 66 through 80**, indexed from zero. This gives a 15-row region for another repair attempt. Any new path would have to preserve the required coverage or visit the affected rings itself. The four examples establish a result for these cases only. We have no complete closure or record string.

## Offline reproduction

Follow the [stranded-edit instructions](stranded_edits.md) first. In `experiments/map_elites` substitute the completed pivot and window cache directories below. Keep assertions enabled. Follow the local sharing and pause rules on a shared computer.

```
python build.py --two
python two_regions.py --inputs PIVOT_DIR WINDOW_DIR
python two_regions.py pilot
python two_regions.py fixed --count 446
python two_regions.py paired --count 20585
python two_regions.py deep-paired --first 18148 --count 1
python two_regions.py focus --first 18908 --count 1
python two_regions.py focus --count 21480
python focus_gaps.py FOCUS_CACHE_DIR
```

Use the output directory printed by the full focused replay as `FOCUS_CACHE_DIR`. For each index I whose focused row reports a limit, run `python two_regions.py deep-focus --first I --count 1` with the same build. Then check the extended rows, combined digest and shortest intervals and export the 88 paths. Use the directory printed by `tail_repair.py` as `TAIL_CACHE_DIR`. The final command separately tests the shifted boundaries.

```
python focus_gaps.py FOCUS_CACHE_DIR --extended --export-tail
python build.py --tail-repair
python tail_repair.py --budget 24 25 26 27 28 29 30 31 32 --delta 0 -1 1
python tail_audit.py TAIL_CACHE_DIR
python two_regions.py three --count 21480
```

For each limited index I in `three`, run `python two_regions.py deep-three --first I --count 1` with the same build. Use the paired replay directory for `THREE_CACHE_DIR` and the new suffix output directory for `EXTRA_CACHE_DIR`. Keep the earlier `tail_inputs.txt` for comparison.

```
python three_gaps.py THREE_CACHE_DIR
python tail_repair.py --extra --budget 24 25 26 27 28 29 30 31 32 --delta 0 -1 1
python tail_audit.py EXTRA_CACHE_DIR --extra
```

For the four score-20 examples run `python two_regions.py near --first I --count 1` for I equal to 3721, 3839, 4121 and 4239. The regression test in `tests/test_two_regions.py` includes the full input and expected output for case 3721, an independent check of its loop gaps and the shortest release interval.

To reproduce the extended baseline, run `deep-paired --first I --count 1` with the same driver for each index I whose baseline row reports a limit. For the gap intersection run the compiled program with no arguments and feed it `changed.txt` on standard input. For a smaller slice add `--first` and reduce `--count`. The local driver saves each case in a directory keyed by the executable, driver and runtime files. Check for a partial receipt before proceeding. The two input files are rebuilt from sorted path spellings with pinned digests. The first ten reference cases gave identical output on Windows and Linux. Three overlap the fixed search and one overlaps the first paired search. They finished below their lower pilot limits and were counted only once in each family.

A case is identified by its family and zero-based index. The parameter list specifies index, input index, earlier offset, width, later padding on both sides of the five core rows, score moved to the left, budget units moved to the left, total score change and per-direction visit cap. A padding of −1 keeps the rerouting fixed. Each changed unit adjusts the target by five rings before applying the score change. Forward and reverse enumeration, combinations and reported passes have independent limits.

The final row per case gives the index, compulsory count (−1 for paired), number of interval searches, backward and forward visits, limit events, earlier alternatives, legal replacements, transfers, changes of ring set, passes, least uncovered count, best remaining component count and one spelling with least uncovered count. The sentinel 721 means no such observation. Hash the output strings in case order, including each trailing LF, to reproduce the study digest.
