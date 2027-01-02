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

### Nine five-gap examples at score 20

The first 10,740 cases of `near` reduce the total score by one. All ran and 5,167 reached a limit. Of 46,926 observed legal pairs, 43,942 exchanged rings. All changed the main ring set, and none passed the native screen for individual coverage. The ordered digest is `f200b30483f8f3d2601610653579e596e5e51bea15b912dac61f157d56e352db`.

The native paired screen allows all available pieces when ranking paths. This can be optimistic at score 20 because whole cycles cannot be used. We independently checked the saved answer for every case reporting eight or fewer gaps, using the 840 six-ring loops only. All 814 answers (452 distinct spellings) retained the reported gap counts. There were 9 cases with five gaps, 54 with six, 181 with seven and 570 with eight.

The nine best examples start the left interval at offset 20 and use sources 885 through 894 except 888. They keep both join budgets and the left ring count unchanged while removing one ring on the right. They finished within their bounds. Each has the same **five uncovered rings** and no available whole cycle.

```
24 59 460 477 672
```

Cases 3,721, 3,839, 4,121 and 4,239 also matched on separate Windows replays. Case 3,721 gave 441 left alternatives and 78 legal pairs. Of these, 62 exchanged rings. In all nine saved paths, the unique shortest interval whose removal restores individual loop coverage of these gaps is **rows 66 through 80**, indexed from zero. It visits 82 rings between entries `2415736` and `2435167` and uses 16 budget units.

### What happens when we replace these 15 rows?

All nine paths contain the same segment `64666466636666[4132]5`. Replacing it with `64666466636666[4312]` preserves both boundary entries. The replacement uses 15 budget units and visits 77 rings. Its score stays at 2. We obtain **four gaps** on every one of these nine paths. Ring 24 is now covered, leaving `59 460 477 672`.

We tested this interval and three wider ones. For each start and end below we fixed the actual outside paths and allowed budgets in the stated inclusive range. For an interval of original score *s*, budget *b* and target total score *T*, the replacement must visit `5b + s + T − 20` rings. We tested total scores 20, 21 and 22. All 153 settings finished within their limits. Each interval recovered its nine unchanged controls once. Counts include repeated paths between different settings.

| Original rows, inclusive | Budgets | Settings | Legal replays at score 20 | At score 21 | At score 22 |
|---|---:|---:|---:|---:|---:|
| 66–80 | 12–28 | 51 | 18 | 0 | 0 |
| 63–83 | 18–30 | 39 | 81 | 9 | 0 |
| 60–83 | 21–32 | 36 | 234 | 9 | 0 |
| 57–83 | 24–32 | 27 | 234 | 9 | 0 |

### Why the individual coverage passes still fail

The three wider intervals each produced the same nine distinct score-21 paths. **Every ring is individually reachable on each path.** The native solver rejected all nine. A second calculation in `middle_audit.py` checks why the pieces cannot form a single connected tree, even if we ignore reading conflicts between added pieces.

Each path requires one whole cycle and has 14 available. For each choice, merge the rings of the main path into one component and then join the components touched by the cycle. Every remaining six-ring loop must touch six distinct components. If two of its rings already belong to the same component, later merges can never make it usable. Every component needs at least one incident loop until the tree is connected.

At each step choose a component with the fewest options. An isolated component rules out that branch. A single possible loop is forced. Otherwise, try each option. The calculation checks all 126 path and cycle combinations. On **each** path, 12 choices fail by forced steps alone. The other two fail with at most three and four branching decisions respectively. The audit stops on a connected tree or a search limit. Neither occurred.

This obstruction applies to these nine spellings and the ordinary closing model only. Individual coverage by itself is insufficient. A useful next test is to change which loops are forced while retaining coverage. No record string has been found.

### Does the same obstruction recur on different exteriors?

We extended all 1,696 limited cases with the left ring count unchanged (indices 3,580 through 7,159). Of these, 58 still reached a limit. The deeper results replace the original rows by case number. The revised comparison has 340,325 legal pairs, no coverage pass and 3,529 limited cases across the full 10,740. The 328 best cases now supply **76 distinct saved spellings**, all with the original five gaps. None of those 328 cases reached a limit.

The same 15-row segment occurs in all 76 spellings. Its start is row 64 in eight paths, 65 in 38 and 66 in 30. We applied two fixed replacements to each path, checking the actual boundary entries, ring collisions and total score afresh. The shorter segment above leaves the same four gaps on every path. Extending the interval by three rows on each side gives the following substitution.

| Segment | Row spelling |
|---|---|
| Original | `5[213]4664666466636666[4132]5666` |
| Replacement | `6666[4321]666646646666[4321]6666` |

The second substitution gives 76 distinct score-21 paths, including the original nine coverage passes. All have full individual coverage. **All 1,064 path and cycle choices fail the independent tree test**. For each path 12 choices fail by forced steps alone, and the other two require branching. These counts include the nine earlier examples once. The test transfers the two substitutions to the additional paths. It does not enumerate every repair on those paths.

The extension digest is `00eb02f4899338ca867cabe5ce606fe0a69bfe6cb3f6402e627994e22da3bb67`. The combined digest is `9dc5a395a76d0cce20b88434f75f1a6a089ccc2681d26624fc880e0aedea8f36`.

### A shared obstruction for the 76 paths

The 76 score-21 spellings above have 15 different main ring sets. Their intersection has 491 rings and is itself the ring set of one of the 76 paths. Write **A** for these 491 rings. The row spelling defining A is `EXAMPLE` in `forced_core.py`. Write **B** for the following 58 rings, all absent from all 76 paths.

```
59 71 113 141 150 151 154 164 214 224 288 293 300 304 306 307 310 311
334 348 349 352 358 360 361 362 363 364 365 372 373 381 382 410 411
424 432 433 448 450 451 454 455 460 513 550 552 553 592 594 632 660
661 664 670 672 685 712
```

**Necessary condition.** In this orientation, a score-21 main path containing A must visit at least one member of B to admit an ordinary tree closure. We place no conditions on which of the other 171 rings are on the main. We do not claim that B is minimal.

To check this, suppose a main contains A and misses B. Merge only A. Allow any six-ring loop or whole cycle meeting A at most once, ignoring entry conflicts and all other rings on the actual main. This leaves 119 loops and 14 choices for the one required whole cycle. Choose the cycle first. In a tree we can add its pieces in any order, as joining two previously connected vertices would already create a cycle.

During the check require further connections **only for components lying entirely in B**. Each such component must eventually meet an incident loop, since it cannot contain a main ring. Stop requiring it as soon as it meets *any* ring outside B, even if that ring has no connection to A. This last allowance matters because an unspecified ring could be on the actual main. We continue to permit incident loops through those other components. A loop touching the same component twice can never occur in a completion. Leaving some main contacts unmerged only increases the choices.

Choose a required component with the fewest incident loops and branch over every admissible incident loop. A branch fails if this component has none. The check would be inconclusive if a branch connected all required components to outside rings, or if a limit intervened. Instead all 14 choices fail in 294 search states. Ten fail without branching. The other four have maximum branching depths 3, 5, 6 and 6. This gives one obstruction covering all 76 examples and any other main with the stated score and ring conditions. It suggests directing the next edits to remove at least one ring from A or to bring a ring of B onto the main.

### Reducing the 491 required contacts to 151

A smaller subset of A already gives the same obstruction. If a score-21 main contains all **151** rings in `slim_core.CONTACTS`, it must visit at least one ring of B for ordinary closure. There are 511 other rings whose membership on the main is unrestricted. We obtained the subset by trying to remove contacts one at a time, then checked the final set independently with the component test above. We have no minimality claim.

With just these contacts fixed, 504 loops and 25 whole cycles meet the fixed main at most once. All 25 cycle choices fail in 521 search states, 17 without branching. This test can rule out edits that remove many of the original 491 contacts. An edit that visits B evades this particular test but can still fail the next one.

### Can one ring exchange rescue any of the 76 paths?

**No, within ordinary score-21 closure in this orientation.** Even if we ignore all entry conflicts and allow arbitrary changes in the order of the rings, replacing one ring of the main with another cannot suffice. This is a statement about membership in the main ring set. An edit to a single row can change several rings.

The 15 different main sets of the 76 paths have intersection A of size 491. Their union U has 511 rings, consisting of A and

```
19 22 23 29 32 43 56 61 62 97 100 101 159 201 208 209 245 248 259 279
```

Let O be the 209 rings outside U. The following test is independent of the 151-contact test. Partition A into 36 groups as specified in `one_exchange.groups`. We checked each group G under two simultaneous assumptions.

* The main contains every ring of A outside G. Any ring of G and any of the 20 additional rings in U may also be on the main.
* At most one ring in O is on the main.

Every single exchange from any of the 76 paths satisfies these assumptions for some G. If a shared ring is removed, choose its group. Otherwise any group works. A single exchange can introduce at most one ring from O.

For each G, contract the fixed main rings and try every admissible whole cycle first. As before, consider only components lying entirely in O to be required. Such a component must acquire an incident loop **or** it may contain the one permitted main ring in O. Branch on every possible incident loop. Also try joining this component directly to the fixed main once, representing that one permitted contact. This extra choice is available until used. A component ceases to be required as soon as it touches any optional ring. The search would stop as inconclusive if no required components remained.

This covers a real tree because its pieces can be added in any order. For a chosen required component containing an actual main ring, the direct contraction models that contact. Otherwise the component needs some incident loop. Omitting the remaining optional main contacts can only relax the test. A piece meeting a contracted component twice would create a cycle and is permanently discarded.

All 36 groups failed in **123,909 states**. No limit was reached. A surviving ordinary score-21 main must therefore omit shared rings from **at least two different groups** or include **at least two rings outside U**. These are necessary conditions only. This provides a way to screen candidate ring sets before attempting further closure searches. It does not exclude other score-21 paths or settle length 5,904.

### Comparison at score 22

The next 10,740 `near` cases raise the score to 22. Of these, 1,213 hit a limit. The 2,127 legal pairs all exchanged rings and changed the main ring set. No pair passed individual coverage. The 13 best cases finished within their limits and gave 13 distinct saved paths, each with the same 18 gaps.

Each of these 13 paths has just two available whole cycles and needs both. After joining them, many individual loops would touch an already connected component twice. Eliminating those loops leaves **26 gaps on one path and 28 on the other twelve**. This extra check ignores entry conflicts between added pieces. The digest of the initial score-22 rows in index order is `07bfb66c5c1bbaaf783964fdc51c0a174408d7179d2a1a58a75f8f34eafdce8c`.

The `balanced` comparison returns to score 20, keeps the left ring count fixed, and drops one ring on the right. The existing `joint` family always changes the left ring count. Here we vary the right padding from 11 down to 8 and try left starts 20, 21, 19 and 22 for each. The first 14,320 cases keep the left width at 29. The next 14,320 extend it to the last end common to all sources for that padding.

The first 14,320 cases produced 178,622 legal pairs, 171,617 exchanging rings. No pair passed individual coverage. All pairs came from paddings 11 and 10. Paddings 9 and 8 produced none in these placements. In all, 1,085 cases reached a bound, including 14 of the 384 cases with five gaps. Taking the saved best spelling from each of those 384 gives **precisely the same 76 spellings** as the extended score-20 comparison. The ordered digest is `98010e7b1d5c391e8dee0bd790e5a96e88fc2be20f74e554fcbdc069b0f19761`. This motivates trying longer left intervals first with paddings 11 and 10.

We then widened the left interval for paddings 11 and 10 (indices 14,320 through 21,479). All 7,160 cases ran. Of these, 6,042 reached a search bound. All 151,848 legal pairs exchanged rings and changed the main set. No pair passed individual coverage. All 297 best cases came from padding 10. Of these, 75 were limited. Their 49 distinct best spellings have exactly the original five gaps under six-ring loops alone. All 49 already occurred among the 76 best score-20 spellings. The ordered digest for this slice is `300a7870bbd9ccdecddb6c8cd9516d27cbbdb793cb9bf2f65aa64a1a6116aa64`. We count the best spelling saved for each case, so this comparison can miss tied alternatives.

### Testing the same repair beyond the best score-20 paths

We extended all 7,127 limited cases from the 21,480 balanced trials above. Replacing the earlier rows by case number leaves 1,634 limited cases. The 1,337,961 legal pairs all changed the main ring set, with 1,209,762 exchanging rings between intervals. None passed individual coverage. The best 1,570 cases (including 35 limited) give the familiar 76 distinct spellings with five gaps. The ordered digest after replacement is `d732f200a10120e740a0b3ee4e3db18099157a0425ff8cbfcf4cd748da968913`.

What if we also try the successful score-raising repair on paths with **more** gaps? Taking one saved best spelling for every case that produced a pair gave 1,475 distinct inputs. Of these, 1,008 contained the exact wider interval from the previous comparison. We replaced it as follows and checked the two boundary entries.

| Interval | Spelling |
|---|---|
| Old | `5[213]4664666466636666[4132]5666` |
| New | `6666[4321]666646646666[4321]6666` |

The replacement repeated a ring on 242 inputs. The other 766 gave distinct score-21 paths. We rechecked the original gap counts with the same optimistic screen as the paired worker, which includes whole cycles even at score 20. The repaired paths require one whole cycle.

| Original gaps | Legal replacements | All rings individually reachable | Four gaps left | Five gaps left |
|---:|---:|---:|---:|---:|
| 5 | 76 | 76 | 0 | 0 |
| 6 | 150 | 130 | 20 | 0 |
| 7 | 208 | 64 | 144 | 0 |
| 8 | 330 | 110 | 220 | 0 |
| 10 | 2 | 0 | 0 | 2 |
| **Total** | **766** | **380** | **384** | **2** |

This finds **304 additional paths** with individual coverage. Of these, 240 escape both earlier tests based on 151 shared contacts and the 511-ring union. These two tests are necessary conditions, so we still need to check closure. Grouping by main ring set and admissible pieces gives 61 different graphs, one per main set. Each has 14 possible whole cycles. All 854 graph and cycle combinations fail the independent tree test. Counting multiplicities gives 5,320 path and cycle combinations. Forced steps alone reject 4,560. The remaining 760 split equally between maximum branching depths three and four. The digest of the 380 sorted spellings, each followed by LF, is `24061641afd4009d63f122ebdd6304406c0cdf04069d9c6e6eca131fbe36ad2d`.

### Why all 380 still fail

Every main contains the same 491 rings A. The only differences are combinations of six ordinary loops. Each line below gives the loop's single contact in A followed by its five other rings.

```
  5     19  22  23  29 245
 60     32  56  61  62 248
103     43  97 100 101 259
207    159 201 208 209 279
213    161 203 214 215 281
665    353 689 692 693 695
```

**Attachment rule.** Suppose a main consists of A plus disjoint groups of five rings, each coming from a six-ring loop meeting A once. If this main admitted ordinary score-21 tree closure, we could start with A contracted and add the selected loops first. Each joins the main to five previously isolated rings. The resulting components are exactly the components after contracting the proposed larger main. All the remaining pieces of its closing tree could then be added in their original order. That would give a tree for A with one whole cycle, contradicting the earlier obstruction for A. That obstruction ignored entry conflicts, so the added loops need only have the stated ring sets.

This applies well beyond the six loops observed here. Among the 840 loops, 28 meet A once. Join two of these 28 in a conflict graph if they share any ring outside A. Every loop has at least one outside ring unique to it among the 28, so different independent subsets give different unions. Counting the independent subsets of each connected component gives the following product.

| Component size | Number of components | Choices per component, including empty |
|---:|---:|---:|
| 1 | 12 | 2 |
| 2 | 2 | 3 |
| 4 | 2 | 9 |
| 4 | 1 | 8 |

The product is **2¹² × 3² × 9² × 8 = 23,887,872 distinct ring sets** excluded for ordinary score-21 closure, including A. This counts abstract sets. We have no claim that all can be realized as main paths. The proof does not require enumerating that many paths.

### Extending the one-ring exchange test

The 380 paths have a union of 521 rings, namely A and the 30 outside rings in the six lines above. For this union the test has 199 outside rings. Reuse the earlier partition of A, splitting groups 2 and 4 (zero-based) in sorted order into consecutive parts of sizes 7, 8 and 16. The earlier grouping was inconclusive for these two enlarged tests. All 40 resulting groups fail in 211,851 states with the same allowance of one outer main contact.

Consequently **a single ring exchange cannot rescue any of the 380 paths**. This last test concerns the 521-ring union. It makes no such assertion about single exchanges from the full 23,887,872 sets. For the next search it is worth checking whether candidate changes can be undone by ordinary loop attachments before ranking them by their number of gaps.

### When a loop attaches through another loop

The ordinary tree obstruction also survives indirect attachments. Suppose we start with A and successively add six-ring loops meeting the current set in exactly one ring. At each step the other five rings were previously isolated. A closing tree for the final main would give one for A by adding the loops first. This reasoning works for any number of steps and ignores reading conflicts throughout.

We counted distinct sets of rings obtained this way, allowing any number of direct loops and up to two indirect loops. A direct loop meets A once. An indirect loop misses A entirely, so it must attach through another loop. There are 28 direct and 91 indirect choices before checking conflicts.

| Maximum indirect loops | Distinct ring sets, including A |
|---:|---:|
| 0 | 23,887,872 |
| 1 | 554,056,704 |
| 2 | **7,763,654,016** |

The rows are cumulative. The last count includes chains of three loops and separate branches. It counts abstract ring sets in this orientation, without asserting that each set can occur as a path. The single-exchange result above remains confined to the 380 observed paths.

To verify the count, put all direct loops first. Their groups of five new rings must be disjoint, since each already meets A. They can be moved first because the incidence graph of any legal sequence is a tree after contracting A. Adding a subset of its pieces in any order cannot create a cycle.

For a fixed selection of indirect loops, group them into connected components by shared rings. A component of *k* loops on *v* rings has a connected incidence graph with *k + v* vertices and *6k* edges. It is a tree exactly when *v = 5k + 1*. Each such tree must meet the selected direct rings **exactly once**. Two contacts would close a cycle. With no contact the component could never attach. One contact suffices because we can follow the tree outwards from that ring.

The union of all possible direct additions has 126 rings. First group indirect forests by the rings they add outside those 126. Different outside sets cannot produce the same final set. Within one group, process the 17 components of the direct conflict graph in turn. Keep all possible indirect forests and track which of their components already have a contact. Reject a second contact, either in the current block or across blocks. If several choices give the same visible rings in the current block, combine their surviving possibilities before counting the next block. At the end, count the visible set once if any possibility has exactly one contact per indirect component. This removes duplicates across attachment orders, forest choices and loop counts.

An independent calculation added indirect loops in every possible order using the literal one-contact test and merged equal outcomes. All three totals agreed. The regression tests also compare the method with explicit growth on a small example that includes an indirect chain and overlapping choices.

For screening a new ordinary score-21 main containing A, `Extensions.includes(main - A)` checks whether its extra rings belong to the indexed family. A positive answer certifies this obstruction. A negative answer leaves the main undecided.

### Moving one budget unit to the right

The first 10,740 `units` cases keep the overall score at 21. Move one budget unit from the earlier interval to the later one, then adjust the left score by 0, −1 or +1 and compensate on the right. This moves five, six or four rings respectively to the right. Each group tries the four earlier starts 20, 21, 19 and 22 on all 895 sources.

| Rings moved right | Legal pairs | Fewest gaps |
|---:|---:|---:|
| 5 | 29,819 | 24 |
| 6 | 37 | 25 |
| 4 | 12,953 | 23 |

All 42,809 pairs exchanged rings and changed the main ring set. None passed individual coverage. Of the 10,740 cases, 2,639 reached a limit, including 43 of the 94 best cases. Independent checks on their 72 distinct saved spellings confirmed 23 gaps in each. The best cases all started at 19 or 20. The ordered digest is `222e9f70e451b9a767d569faa5d88a172a2ca179ddb7e118ab82339aa04ff6e0`.

### Moving one budget unit to the left

The next 10,740 `units` cases reverse the direction. All 27,696 legal pairs exchanged rings and changed the main set. None passed individual coverage. In total 2,658 cases reached the bound.

| Rings moved left | Legal pairs | Fewest gaps |
|---:|---:|---:|
| 5 | 12,595 | 15 |
| 4 | 979 | 23 |
| 6 | 14,122 | 14 |

All 18 best cases moved six rings left and reached a limit. Their 18 distinct saved spellings each have three whole cycles available and the same 14 gaps.

```
24 30 64 238 322 370 372 380 431 473 477 606 608 693
```

Each of these 18 main sets omits 110 members of A and includes 104 rings outside the 521-ring union. So this transfer does change the common structure, at the cost of losing coverage. For ten of the spellings, removing the shortest interval that restores an individual covering piece for each original gap takes 25 rows. Those ten intervals share start entry `5263417`, target entry `4125367`, budget 27 and local score 5. The other eight spellings each have two shortest intervals of 36 rows.

The digest of the 10,740 original rows is `132f0651fd573376d7fb995613b0c160b93ec5a72dbce7abe1bf987941b42543`. The limits on all 18 best cases motivate extending the 912 limited cases in the six-ring panel before drawing conclusions.

Extending all 912 limited six-ring transfers left two of those 912 at a bound. Replacing the original 912 rows with their extended results gives 58,325 legal pairs across the 10,740 cases, with 1,748 cases still limited. None passed. The ordered digest after replacement is `b861640f4010ea3c361d9dc4096c9378bb86e510f5e90b2fe7b99121b54b8c26`.

The best count stayed at 14 gaps across 46 cases, only one still limited. The 23 distinct saved spellings all have the same gaps, three cycles and the same counts of 110 omitted and 104 added rings. Counting cases, 26 have a shortest interval of 25 rows and 20 have two shortest intervals of 36 rows. The shorter intervals all contain the same sequence between the same entries, even where their offsets differ. Test `test_six_ring_transfer` checks the original example at index 20042, including the two endpoints and the 140 rings in that interval.

### Earlier left starts at score 20

Moving budget between the two intervals changed the main substantially but left more gaps than the score-20 setting. To isolate the effect of position, keep the left count and both budgets fixed, and remove one ring on the right. Keep the left width at 29 and the right padding at 12. The `near` comparison tested starts 19 through 22. The `early` comparison adds starts 0 through 18 on all 895 inputs, giving 17,005 further cases. The right interval starts at row 51 or later in every input.

The initial run gave 58,222 legal pairs with 191 limited cases. The ordered digest was `cc7abac123ffe7b244b5b13df72a9386ee9e99403e322e3b3488966d4e40027e`. All 191 extensions finished below their limits. After substituting the extended rows we have 62,319 legal pairs. All changed the main set and 51,477 exchanged rings across the two intervals. None passed individual coverage. The combined digest is `43581b670811f9075f3bab531069476172bc136bbc7672239e2174ed8fb516ad`.

The 120 best rows give 28 distinct spellings, each missing rings 460, 477, 672, 677, 691 and 693. Across all 875 distinct saved spellings the earlier score-raising repair matches 425 times, including all 28 of these. Every match is legal. The 425 repaired paths all have 14 available whole cycles and the **same four gaps** at score 21.

| Initial gaps | Distinct paths repaired | Gaps after the repair |
|---:|---:|---|
| 6 | 28 | 311, 353, 692, 693 |
| 7 | 177 | 311, 353, 692, 693 |
| 8 | 220 | 311, 353, 692, 693 |

On every repaired path there are two shortest cuts restoring the possibility of individually covering the four gaps. They remove either the row `4` or the following row `6` in `46` starting at entry `3214567`. Freeing a row says nothing yet about whether we can refill it. The digest of the 425 sorted repaired spellings with LF after each is `fa62a5703cd038b34d9e9d5f4269b65d30686892a205ac90661c75f863aae8f1`.

### Can two ring exchanges fix the four gaps?

The 425 paths give 61 distinct main ring sets. Write **C** for their 491-ring intersection and **V** for their 521-ring union in the saved orientation. The counts happen to match the earlier 380 paths. The sets differ. For instance, C contains 26 rings outside A and omits 26 from A. The spelling for C and the 30 rings in V outside C appear in `contact_core.py`.

**Any main admitting ordinary score-21 tree closure must omit at least three rings of C or include at least three rings outside V.** In particular no sequence of up to two single ring exchanges can rescue any of the 425 paths.

Here is the test. Ignore entry conflicts throughout. Suppose the proposed main omits a set D of at most two rings from C and takes at most two rings outside V. Start by fixing C minus D on the main. Each of the four gaps is outside V. Any gap lacking an available piece must itself be added to the main. Every available piece meets the fixed main at most once. For the first test it therefore suffices to inspect pieces with at most three contacts in C.

Of the 120,787 possibilities for D, only four single removals and 1,957 double removals leave at most two of the four gaps without a piece. Now check all rings outside V and all omitted rings in D. Force any uncovered outside rings onto the main and repeat, as this can block further pieces. Reject if this requires a ring from D or more than two outside rings. This leaves 485 cases.

For each case we use the earlier component test, allowing as many further outside contacts as remain of the two. A component containing only required outside rings must either gain a loop or contain a future main ring. The latter branch contracts that component with the main and uses one allowance. We try every legal whole cycle first. We can even forget the ban on rings in D after the forcing step, treating them as optional alongside V minus C. This relaxation still fails in all cases.

| Removed from C | Outside V already forced | Cases | Search states |
|---:|---:|---:|---:|
| 1 | 1 | 2 | 1,645 |
| 1 | 2 | 2 | 176 |
| 2 | 0 | 8 | 32,042 |
| 2 | 1 | 241 | 204,455 |
| 2 | 2 | 232 | 20,642 |
| | **Total** | **485** | **258,960** |

This proof concerns C and V in the ordinary score-21 model. It does not extend the earlier result about A to two exchanges. The next comparison, `widen`, uses starts 14 through 19 with widths 30 through 32. It holds the two budgets and the right padding fixed while changing which rows can be rebuilt around the shared contacts.

### Wider intervals and five new compulsory gaps

In 16,110 trials with left widths 30, 31 and 32 we saw 121,964 legal pairs. All changed the main set and 107,684 exchanged rings across the two intervals. None passed individual coverage. The best nine rows had the same five gaps as before, and two of those rows reached a limit. Altogether 6,269 cases reached a limit. The ordered digest of the initial comparison is `62b1efa6cb8797ce5c042621d5f433d029299e9d7aa76eb677cdfb642dfae9d4`.

Among the 1,398 distinct saved spellings, 534 matched the score-raising repair. All 534 substitutions were legal. Of these, 82 reproduced paths from the earlier 380 with individual coverage, and 424 reproduced paths from the 425 with four gaps. The remaining 28 give four new main sets. All 28 arose in limited cases, two at width 30 and start 18, four at width 30 and start 19, and 22 at width 31 and start 18. We use their actual saved spellings as examples. No inference here requires the initial searches to have finished below their limits.

All 28 have 12 possible whole cycles. Eight leave gaps 329, 335, 692, 693 and 695. The other 20 also miss ring 287. Their four main sets have intersection **D** of size 496 and union **W** of size 521. The 28 sorted spellings with LF after each have digest `f21c57992364d759d50bcb8b1b8ebc91d8ec24b69dca6db2eef1046295e9178e`.

**An ordinary score-21 closing tree in this orientation requires omitting at least four rings of D or taking at least four rings outside W.** This rules out up to three single ring exchanges from any of the 28. It does not assert that four suffice.

To check this, suppose at most three rings of D are omitted and at most three outer rings are taken on the main. Any piece that already touches D five times would retain at least two contacts. It cannot occur in a closing tree. Of 99 pieces containing one or more of the five shared gaps, only 17 remain possible, even ignoring entry conflicts. These 17 touch just 50 rings of D.

Try all 20,876 ways to omit zero through three of those 50 rings. At each choice, any gap without a covering piece must itself be on the main. Discard choices requiring more than three outer rings. Even the survivors force at least one, leaving at most two further outside contacts for the component test.

| Omitted among the 50 | One forced | Two forced | Three forced |
|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 2 |
| 2 | 0 | 15 | 103 |
| 3 | 42 | 686 | 2,582 |

Group the 3,430 survivors by the number of omissions and the exact forced set. Treat the union of the possible omissions in each group as optional. For omissions among the remaining 446 rings of D, partition the sorted rings by index modulo 12 if one omission remains, or modulo 24 if two remain. Free a whole column for each possible omission. Try unordered column pairs with repetition, so both omissions may be in one column. This also covers taking fewer than three omissions.

This gives 415 groups. For each, require the forced contacts, contract the remaining fixed main rings, and test all whole cycles and legal loop choices with the remaining allowance. When a relaxed group survives or reaches a limit, subdivide it and require both halves to fail. Nine groups required subdivision. All 439 final groups fail below the limit, with 200,682 states in those final checks.

A second calculation rechecks each final group by replacing component labels explicitly after each contraction. It breaks ties in the opposite direction and rejects all 439 groups in 223,484 states. This checks the closure calculation using the same groups. It does not assert that four exchanges would work, or place a bound on other families.

### Extending the wider cases

We increased the search limit on all 2,727 limited cases with left widths 30 and 31. Of these, 77 still reached the new bound. After replacing the original 2,727 rows and retaining the initial width-32 rows, the 16,110 cases give 361,219 legal pairs. All change the main set, 318,071 exchange rings across the intervals, and none pass individual coverage. The 276 best rows give 75 spellings with the familiar five gaps. The digest of this intermediate comparison is `58cde5dc52a260dab60ca693ac63cbc3abe655708935478c03d8790840dacc87`.

The 1,564 distinct saved spellings now include 749 matches for the repair. Five produce a ring collision. Of the remaining 744, all 319 paths with individual coverage appeared among the previous 380. The other 425 reproduce the entire four-gap family. The 28 examples used in the three-exchange proof are from the initial trials. After extension the best saved paths no longer include those examples. The proof applies to the original paths regardless of which example each extension saves.

We then extended the other 3,542 limited cases at width 32. Of those, 572 still reached a bound. With all 6,269 initial limited rows replaced, 649 of 16,110 cases remain limited. The resulting 612,923 legal pairs all changed the main set, with 542,801 exchanging rings across the two intervals. None passed individual coverage. The 454 best rows include 25 limited results and give the same 75 distinct five-gap spellings as the intermediate comparison. The combined digest is `39f181d7bb4333b2544f6d9a12773d5d9c0152363b20ee2abff2ca531cba4da4`.

Of 1,361 distinct saved spellings, 834 contain the interval used in the repair. Forty substitutions repeat a ring. The other 794 again fall into the two previously checked families.

| Gaps before the repair | Individual coverage at score 21 | Four gaps at score 21 |
|---:|---:|---:|
| 5 | 75 | 0 |
| 6 | 130 | 28 |
| 7 | 64 | 177 |
| 8 | 100 | 220 |
| **Total** | **369** | **425** |

The 369 are all among the original 380 with individual coverage. The 425 reproduce the entire four-gap family. The digest of all 794 sorted repaired spellings with LF after each is `253ec6ef6e7d028dd875ff81dfb6698da511a369b4f53133db5cea34840df9eb`. These counts describe one saved spelling per successful interval search, after deduplication.

### Moving one budget unit at score 20

The wider left intervals kept producing familiar repaired paths. To vary which rings can move between intervals, repeat the score-21 budget comparison at score 20. Keep the left width at 29, the right padding at 12 and the four starts at 20, 21, 19 and 22. When the earlier interval receives a budget unit, its target grows by five, four or six rings. The later interval must give up six, five or seven respectively. The full `units20` plan also includes the reverse budget direction, starting at index 10740. The total target always drops by one.

The first 10,740 cases gave 47,495 legal pairs. The fewest gaps were six, all with five rings gained on the left. We raised the limit for the 1,521 limited cases of this type. The table uses the extended row in place of the original for each such case. Each row covers 3,580 cases.

| Earlier change | Later change | Legal pairs | Exchanging rings | Cases still limited | Fewest gaps |
|---:|---:|---:|---:|---:|---:|
| +5 | −6 | 225,677 | 161,146 | 58 | 4 |
| +4 | −5 | 27,197 | 27,197 | 1,895 | 14 |
| +6 | −7 | 3,730 | 3,730 | 1,420 | 21 |

All 256,604 legal pairs change the main. None pass individual coverage at score 20. The 71 best cases finished within their bounds. Their 28 distinct saved spellings all miss rings 59, 460, 477 and 672. The initial and combined digests are `5b9388045ab14e61efe5d07bf2abeffb0a07c8d74324d37c2c508df4ba9eaa56` and `9fbf3c4af21f582cd13f3572b2bd99d6dc732559add5dbb938fd7b76dee42cbd`.

The previous repair interval occurs in none of the 2,568 distinct saved spellings. Two variations preserve the end entry while adding six rings and one budget unit, so both raise the score by one. Here X stands for `6666[4321]666646646666[4321]6666`.

| Replace | With | Matches | No repeated ring | Gaps after a legal repair |
|---|---|---:|---:|---|
| `4[312]4664666466636666[4132]5666` | `4` followed by X | 126 | 48 | 311, 353, 692, 693 |
| `5[213]4664666466636666[4312]666` | X | 610 | 206 | None |

The second substitution works on all 28 best spellings. Among its 206 individually covered paths, 204 already appeared among the 380 from the balanced experiment. The other two share a main set absent from those 61 sets. Both start from six gaps. They add the groups at contacts 5, 60 and 665 to A. Both fail all 14 whole-cycle choices. The regression test includes both input paths and a separate example where the substitution would repeat a ring.

### All 64 subsets of the six observed loops occur

We can build examples directly. Split the earlier 380 paths at common row boundaries and tabulate the alternatives between successive shared entries. Four portions vary. The first and last have the same transition up to relabelling. The last has ten observed spellings, including the eight found at the first. Try all ten at both ends.

| Start entry | End entry | Choices tested |
|---|---|---:|
| 1364527 | 4213567 | 10 |
| 3214567 | 6321547 | 2 |
| 3125674 | 4125367 | 3 |
| 5124367 | 4651327 | 10 |

Keeping the intervening rows fixed gives **600 distinct score-21 paths**. All end at 1345267, have no repeated ring and admit individual coverage of every ring. They include the previous 380 and the two additional paths above. The 600 realize every one of the 64 subsets of the six five-ring groups in the table of contacts with A. This gives actual paths for those 64 sets. The much larger attachment counts above still refer to abstract sets.

Directly checking allowed readings gives exactly one graph per set. Each has 14 eligible whole cycles. Of the 896 graph and cycle combinations, 768 fail by forced steps alone. The other 128 fail at maximum branching depths three and four, 64 each. This independently confirms the attachment obstruction on this family. The result concerns ordinary tree closure in the saved orientation. It does not rule out a length of 5,904.

### Moving a budget unit to the right at score 20

Cases 10740 through 21479 in `units20` form the reverse comparison. Each row below represents 3,580 cases. All 43,165 legal pairs change the main set and 37,030 exchange rings. None pass the initial individual coverage screen. The output digest is `37eb6d55e72bb27a8b49020ba65d5e88064ddd08c8c82a980a76526eadf28c7f`.

| Earlier change | Later change | Legal pairs | Limited cases | Fewest gaps |
|---:|---:|---:|---:|---:|
| −5 | +4 | 30,771 | 1,663 | 14 |
| −6 | +5 | 11,136 | 1,852 | 15 |
| −4 | +3 | 1,258 | 3,580 | 26 |

Ten of the 176 best cases reached a limit. The 146 distinct best spellings all miss the same rings under loop-only coverage.

```
169 172 186 228 290 291 310 352 369 487 490 500 578 661
```

On each of these paths, the unique shortest interval whose removal permits individual coverage of these gaps is `66646636664663666`. Extend it by one row at either end. From entry `1352467`, both of the following sequences finish at `4351267`.

| Interval | Rows | Rings | Budget | Score |
|---|---:|---:|---:|---:|
| `2666466366646636662` | 19 | 96 | 19 | 1 |
| `66[4321]666646646666[4321]66` | 16 | 92 | 18 | 2 |

The substitution drops four rings and saves one budget unit. This raises the overall score to 21, allowing a whole cycle. Of the 1,828 distinct saved spellings, 870 accept the substitution. All 870 give different paths without repeated rings.

| Original reported gaps | Repaired paths | Remaining gaps | Available whole cycles |
|---:|---:|---:|---:|
| 14 | 146 | 0 | 14 |
| 15 | 120 | 0 | 14 |
| 16 | 282 | 0 | 14 |
| 17 | 81 | 6 | 13 |
| 18 | 87 | 7 | 13 |
| 21 | 154 | 7 | 13 |

The best original paths lead back to the earlier 600. **All 402 results from the 15- and 16-gap rows belong to a different family.** Keeping paths beyond the best score exposed this alternative.

### A second family with seven independent loops

In the construction for the 600, retain the first and last variable portions. Between the two copies of `FIXED` in `unit_repairs.py`, use either `4[312]6[312]3666` or `3[213]66[312]3666` to get from `3214567` to `2564317`. Any of the ten outer fragments can then reach `4125367`. The product 10 × 2 × 10 × 10 gives **2,000 distinct paths** including the 402 above. Every path admits individual coverage. None of the 2,000 occur among the 600.

Write D for the intersection of the main ring sets in this family. It has 491 rings, of which 462 belong to A. The union contains 526 rings. The 35 rings outside D are the six five-ring additions from the first family and one more group, rings 33, 57, 63, 64 and 249 attached at 65. Every subset occurs. Checking entry compatibility gives one graph per main set and 14 possible whole cycles on every graph.

For **all 128 graphs**, the component search rejects each of the 14 whole cycles. Forced choices alone reject 1,536 of the 1,792 combinations. The other 256 split equally between maximum branching depths six and seven.

There is a stronger obstruction. In this orientation an ordinary score-21 main must omit at least two rings of D or include at least two rings outside the 526-ring union. In particular, one exchange cannot rescue any of these 2,000 paths.

To check this, split sorted D into 16 columns by index modulo 16. Relax a whole column at once by making all its rings optional, along with the 35 possible additions. Contract the rest of D. Use the earlier relaxed component search with one free outside ring, ignoring entry conflicts. Subdivide any surviving or limited column in halves until rejected, requiring a completed rejection for every final block. The 64 final blocks partition D and take 625,217 states in total, excluding superseded probes. This covers every possible single deletion from D and permits one addition outside the union at the same time. The test makes no claim about two exchanges.

### Shortening the earlier interval at score 20

Keep the right padding at 12 and move no budget units. Use 27 rows on the left with exclusive end 50 or 51. For each end and each change in the left ring count, try all 895 sources. The change on the right makes the overall change −1.

| Left end | Left change | Cases reaching a limit | Legal pairs | Fewest gaps |
|---:|---:|---:|---:|---:|
| 50 | −2 | 114 | 0 | — |
| 50 | +2 | 895 | 0 | — |
| 50 | −1 | 238 | 11,383 | 20 |
| 50 | +1 | 285 | 775 | 17 |
| 51 | −2 | 327 | 0 | — |
| 51 | +2 | 832 | 114 | 35 |
| 51 | −1 | 415 | 18,298 | 21 |
| 51 | +1 | 450 | 2,764 | 17 |

All 7,160 cases ran. Of the 33,334 legal pairs, 33,183 exchange rings and all change the main set. None pass individual coverage. Of the 100 best cases, 46 reached a limit. Their 28 distinct saved paths all miss the same 17 rings under loop-only coverage.

```
24 30 61 64 268 314 315 361 364 553 556 570 594 606 608 667 693
```

None of the 267 distinct saved spellings contain any of the four repair intervals used in `balanced_gaps.py`, `unit_repairs.py` and `reverse_audit.py`. The 3,556 cases that reached a limit remain open. The ordered output digest is `8f1a8a9e9c4798364bff86e8e9092b7ed292f92c8d6ca90bf6eab5353879966c`.

### Three edits that depend on one another

The reverse budget transfer had 40 limited cases with 15 gaps at offset 21. We raised the visit bound from 9 million to 40 million in each direction on all 492 limited cases with that offset in the five-ring group. Of these, 11 still reached a bound. After substituting by case ID in the 10,740 reverse cases, the counts become 118,604 legal pairs, 107,847 transfers across intervals, 6,614 limited cases and no passes. The digest is `5c31ddbaa894eecc057b7b2ef2985b5ac584c4ba7f1413c23c896088ae8b0f32`.

The previous 19-row repair applies to 1,007 of the 1,923 distinct saved spellings. It gives 655 paths with individual coverage, all among the two known families, plus 111 with six gaps and 241 with seven.

The best raw result improves from 14 gaps to 13. Nine cases, all within their bounds, give four spellings. Each has the same 13 loop gaps. Comparing common boundary entries with the original family suggests three substitutions. The first two lie next to one another and can be made as one change.

| Edit | From | To | Ring count change | Budget change |
|---|---|---|---:|---:|
| 1 | `6[4312]65[213]` | `6[4321]6` | −5 | −1 |
| 2 | `4626666446664664666466` | `66646646666[4321]6666446663[312]6[312]` | +5 | +1 |
| 3 | `3666446626663664664` | `666[4321]666646646666[4321]6` | −4 | −1 |

For each spelling, edit 1 alone makes coverage worse, increasing the gap count to 15. Edit 2 alone repeats 52 rings and edit 3 alone repeats 24. Every pair of edits also repeats rings, with 44 repeated rings for edits 1 and 2, 24 for 1 and 3, and eight for 2 and 3. **Only the combination of all three raises the score to 21 without a collision.** Each resulting path has individual coverage and belongs to the original 600. These paths fail ordinary closure. The example shows why rejecting an edit whenever immediate coverage gets worse can discard a useful intermediate step.

### All four starts in the five-ring group

Extending the remaining 1,171 limited cases in this group gives 162,690 legal pairs, with 35 cases still limited. Across all 3,580 five-ring cases, including the earlier offset-21 extension, the results are as follows.

| Left offset | Legal pairs | Still limited | Fewest gaps |
|---:|---:|---:|---:|
| 20 | 45,040 | 3 | 13 |
| 21 | 82,518 | 11 | 13 |
| 19 | 15,695 | 0 | 13 |
| 22 | 119,283 | 32 | 14 |

Replacing rows by case ID in the full 10,740-case reverse panel gives 274,930 legal pairs, 251,061 exchanges, 5,478 limited cases and no direct passes. Among 1,793 distinct saved spellings, the earlier 19-row repair applies to 1,194. It gives 793 individually covered paths already present in the two known families. The other 157 and 244 leave six and seven gaps respectively. The ordered digest is `147c2a2da83bad5e734611016ae2dc972bcc6fe9474cb6d3ef9b522e26d69aec`.

**The 19 cases with 13 gaps give ten spellings, all from cases that finished within their bounds.** They split into five pairs. The two choices for the first edit's input are `6[4312]65[213]` and `6[4312]6[312]`. Both connect the same endpoints as `6[4321]6`. The shorter version preserves the ring count. Replacing either input by that same output makes the two members of each pair agree.

In four pairs the three edits above, using the appropriate input, give individual coverage. In the fifth pair they still repeat three rings. A fourth edit, replacing `4[312]6[312]` by `46` immediately before edit 3, preserves both endpoints and the score and clears those collisions. Each of the four edits is necessary **among these choices** for a collision-free score-21 result on the fifth pair. Adjacent edits can be grouped into a single interval change. The ten spellings yield five distinct repaired paths, all in the earlier 600 and therefore all rejected by the ordinary tree check.

### Extending the six-ring group

At the initial bound, moving six rings out of the earlier interval gave 11,136 legal pairs. Extending its 1,852 limited cases gave 347,741 legal pairs on those cases alone. After replacement the six-ring group has **348,655 legal pairs**. All exchange rings. Each of the four offsets reaches 14 gaps, and 53 cases still hit a bound.

The full reverse panel now has 612,449 legal pairs, 588,580 exchanges, 3,679 limited cases and no direct passes. The number of distinct saved spellings rises to 2,088. The 19-row substitution still gives 793 individually covered paths, all known. The best ten spellings with 13 gaps are unchanged. The digest is `a4babbfafe0dabb705c43061840a2957857c40e2e05523253673c1adf21cbe74`. The four-ring group is still at the original bound in this comparison.

### Two short windows restore the options but cannot be refilled differently

In the four-ring transfer at offset 21 all 895 initial cases reached a limit. Extending them raised the legal pair count from 284 to 11,054 and reduced the best observed gap count from 26 to 10. Of these cases, 174 are still limited. The 20 best cases all finished within their bounds. Their ten distinct saved paths have no eligible whole cycle and leave exactly the following ten rings uncovered by ordinary loops.

```
24 30 337 358 557 571 595 606 608 693
```

After replacing those rows in the preceding comparison, the 10,740 reverse cases give 623,219 legal pairs, 599,350 exchanges, 2,958 limited cases and no direct passes. The ordered digest is `1a6941dbefe18ec3de81b1ae083d6366d56b431a2ecb666cad64835ecdf87939`.

**Which rows prevent loops from reaching the ten rings?** Keep the exterior entries fixed. For a loop that could reach a missing ring, remove the rows containing all its current contacts except at most one. The retained contact must permit a reading of the loop that avoids its entry. The question here is which rows to release so that every one of the ten rings has at least one such loop. The choices for different rings need not be mutually compatible.

For each of the ten paths, the unique shortest single interval is [31, 51), with 20 rows. Allowing two intervals cuts that total to **ten rows**. The unique optimum is [27, 33) together with [47, 51). Indices start at zero and omit the upper endpoint. To check minimality, enumerate the first interval. For each possible start of the second interval find the earliest end that offers a loop for each ring, then take the latest of these ends. Check the surviving cuts again using the fixed entries directly.

| Rows | Original | Entry | Next entry | Rings | Score |
|---|---|---|---|---:|---:|
| [27, 33) | `666466` | `1462357` | `3165247` | 34 | 4 |
| [47, 51) | `4664` | `3124567` | `4125367` | 20 | 0 |

**Can different rows use those openings?** Hold both pairs of boundary entries fixed. The rest of the path scores 16. Reaching at least 20 requires the new intervals to contribute at least four points between them. Allow their combined budget to grow from ten units to fifteen, with any split. A row with `d` rings and cost `u` has score `d − 5u`. Its shortfall from one point per unit is `6u − d`, which is nonnegative. The combined shortfall can be at most eleven. Any join of length at least five costs at least three units and would spend at least twelve of that allowance.

Enumerating all permitted three- and four-symbol joins gives 72 left and 23 right candidates per path before pairing. These lists allow the other window at least one budget unit. After requiring disjoint rings, a combined cost at most fifteen and a combined score of at least four, **only the original pair remains** on each path. An independent enumeration reproduced the result. This rules out changing those exact two windows under these bounds. Changing the endpoints, increasing the budget or directly putting some missing rings on the main path in other windows remains open.

### Moving one endpoint by one row

Can we change a refill by adding a neighbouring row to either window? On each of the ten paths, expanding one window while leaving the other unchanged gives the following counts. Both intervals must be nonempty.

| Released intervals | Score required from both | Maximum combined budget | Left candidates | Right candidates | Legal pairs per path |
|---|---:|---:|---:|---:|---:|
| [26, 33) and [47, 51) | 5 | 16 | 173 | 23 | 1 |
| [27, 34) and [47, 51) | 2 | 13 | 21 | 23 | 1 |
| [27, 33) and [46, 51) | 5 | 16 | 72 | 34 | 1 |
| [27, 33) and [47, 52) | 5 | 16 | 72 | 37 | 1 |

The added row costs one unit. Row 33 visits three rings, contributing −2 points. The other three choices each visit six rings, contributing one point. This changes the score needed to keep the full path at 20 or higher. Each budget allows the same maximum shortfall of eleven as before. Candidates in each column respect the fixed exterior and leave at least one budget unit for the other side.

**All 40 checks return only the original two fragments.** A separate enumeration replayed the row orders and confirmed the counts. With these bounds, moving just one of these endpoints out by one row preserves all ten gaps. Larger changes and other placements remain open.

### All four starts in the four-ring group

The remaining 2,685 cases gave 19,217 legal pairs after extension. The best result among them was 12 gaps, at offset 22. All four starts together gave 30,271 legal pairs. Every pair exchanged rings between the two regions.

| Left offset | Legal pairs | Still limited | Fewest gaps |
|---:|---:|---:|---:|
| 19 | 402 | 8 | 29 |
| 20 | 2,506 | 97 | 23 |
| 21 | 11,054 | 174 | 10 |
| 22 | 16,309 | 333 | 12 |

Offset 22 generated the most alternatives. Offset 21 still supplied all ten best spellings. The same ten rings remain uncovered on each one.

After replacing each originally limited row once in the full reverse panel, the 10,740 cases give **641,462 legal pairs, 617,593 exchanges and no direct passes**. Of these cases, 711 still hit a search bound. Across the 2,287 distinct saved spellings, the 19-row repair still gives the same 793 individually covered paths. The ordered digest is `6779233998dbb80e2b03ff3ce3409880a50714edb942b5bdcc5b15867b40c952`.

The earlier offsets offer a different test. At score 20 the five-ring transfer already produced individually covered paths after repair. Moving the left boundary through offsets 0 to 18 keeps that transfer fixed, so any new repairs can be compared directly with the two known families. The left interval loses one budget unit and five rings. The right interval gains one unit and four rings. All 895 exteriors admit every new start without overlapping the right interval.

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

To reproduce the score-20 comparison, use the paired output directory as `NEAR_CACHE_DIR`. The four middle runs share a parent directory under `tail_replay`. Use this parent as `MIDDLE_CACHE_DIR`, one level above `middle-66`. The two audit scripts pin the input, initial comparison and interval digests.

```
python two_regions.py near --count 10740
python middle_gaps.py NEAR_CACHE_DIR
python tail_repair.py --middle 66
python tail_repair.py --middle 63
python tail_repair.py --middle 60
python tail_repair.py --middle 57
python middle_audit.py MIDDLE_CACHE_DIR
```

For each limited `near` case I with 3580 ≤ I < 7160 run `python two_regions.py deep-near --first I --count 1` using the same build. Then run `python middle_extended.py NEAR_CACHE_DIR` to verify the combined results and the two substitutions.

The common obstruction can be checked directly using `python forced_core.py` with the supplied permutation data. Add `--paths NEAR_CACHE_DIR` to verify all 76 applications using the same combined comparison. Run `python slim_core.py` for the 151-contact test and `python one_exchange.py` for the 36 groups. Use `python one_exchange.py --paths NEAR_CACHE_DIR` to check the intersection and union against all 76 paths before testing exchanges. These checks use assertions, so keep Python optimizations off.

To reproduce the score-22 comparison and the variable-padding panels use the same paired cache.

```
python two_regions.py near --first 10740 --count 10740
python cycle_pairs.py NEAR_CACHE_DIR
python two_regions.py balanced --count 14320
python two_regions.py balanced --first 14320 --count 7160
```

To reproduce the extended balanced comparison, run `python two_regions.py deep-balanced --first I --count 1` for each limited `balanced` row with 0 ≤ I < 21480. Use the same executable and cache directory for both. Check the combined rows, repair and 40 exchange groups with `python balanced_gaps.py --paths NEAR_CACHE_DIR --exchanges`. The cache argument names the paired output directory that holds the balanced rows.

Run `python branch_loops.py` for the cumulative indirect-loop counts using just the permutation data. Run `python two_regions.py units --first 0 --count 10740` to reproduce the comparison that moves one budget unit to the right.

For the transfer to the left run `python two_regions.py units --first 10740 --count 10740`. For each limited row I with 17900 ≤ I < 21480 run `python two_regions.py deep-units --first I --count 1`. Substitute each extended row at its original index before computing the combined digest. For the earlier score-20 starts run `python two_regions.py early --count 17005`.

For every limited `early` row I run `python two_regions.py deep-early --first I --count 1`. Use `python contact_core.py --paths NEAR_CACHE_DIR` to check the digests, substitutions, common contacts and proof. To run the proof alone use `python contact_core.py` with the supplied permutation data. The next comparison uses `python two_regions.py widen --count 16110`.

Use `python wider_proof.py --explicit` to run both three-exchange checks. To verify the original paths as well, add `--paths NEAR_CACHE_DIR`. For the intermediate comparison use `python two_regions.py deep-widen --first I --count 1` for each limited `widen` row I with 0 ≤ I < 10740 and substitute those outputs by index.

For the final wider comparison also substitute the extended output for each limited index I with 10740 ≤ I < 16110. Use `python two_regions.py units20 --first 0 --count 10740` for the score-20 transfer to the left.

For each limited `units20` row I below 3580, run `python two_regions.py deep-units20 --first I --count 1`. Run `python unit_repairs.py` to construct and check all 600 paths using only the supplied permutation data. Add `--paths NEAR_CACHE_DIR` to check the left transfer receipts and substitutions. Add `--compare NEAR_CACHE_DIR` as well to compare with the earlier balanced results in that directory. To test the reverse direction run `python two_regions.py units20 --first 10740 --count 10740`.

Use `python reverse_audit.py` to construct the second family and check the 1,792 closures. Add `--exchanges` for the one-ring obstruction and `--paths NEAR_CACHE_DIR` to check the reverse transfer receipts and the 870 substitutions.

For the two later boundaries of the 27-row comparison run `python two_regions.py joint --first 3580 --count 7160`. Check best spellings with `tail_audit.check_spelling` at score 20.

For the offset-21 comparison run `python two_regions.py deep-units20 --first I --count 1` for each limited original row I with 11635 ≤ I < 12530. Replace the corresponding rows of the reverse comparison before hashing. The test `test_three_coupled_substitutions` checks all eight combinations on the four paths without replaying the search.

For all four starts, use the same extended command on each originally limited five-ring row with 10740 ≤ I < 14320. Use the extended receipt once per ID, including offset 21. For the six-ring comparison also replace the originally limited rows with 14320 ≤ I < 17900. The test `test_all_five_ring_minima` reconstructs the ten best spellings and checks every score-raising combination of the stated edits against the known family.

For the four-ring comparison at offset 21, additionally replace the original `units20` rows with indices 18795 ≤ I < 19690 using `python two_regions.py deep-units20 --first I --count 1`. Run `python four_windows.py` for the ten saved examples without rerunning the search. The regression test `test_four_ring_windows_and_refills` checks both budget bounds. `test_four_single_row_extensions` checks the four expansions and rejects budgets that would require considering longer joins.

For the complete reverse panel, replace all originally limited `units20` rows with indices 10740 ≤ I < 21480 by their extended results, including the offset-21 rows exactly once. Run `python two_regions.py early5 --count 17005` to test the earlier five-ring starts separately. The test `test_earlier_five_ring_transfers` checks the indices, offsets, budgets and visit bounds.

The count of 23,887,872 sets can be reproduced directly with `python balanced_gaps.py` using only the supplied permutation data. Add `--exchanges` to check the enlarged single-exchange obstruction without replaying the searches. The regression suite includes a second count using the recurrence that either skips one loop or selects it and removes its neighbors.

For the four individual Windows controls run `python two_regions.py near --first I --count 1` for I equal to 3721, 3839, 4121 and 4239. The regression test in `tests/test_two_regions.py` includes the full input and expected output for case 3721, an independent check of its loop gaps and the shortest release interval.

To reproduce the extended baseline, run `deep-paired --first I --count 1` with the same driver for each index I whose baseline row reports a limit. For the gap intersection run the compiled program with no arguments and feed it `changed.txt` on standard input. For a smaller slice add `--first` and reduce `--count`. The local driver saves each case in a directory keyed by the executable, driver and runtime files. Check for a partial receipt before proceeding. The two input files are rebuilt from sorted path spellings with pinned digests. The first ten reference cases gave identical output on Windows and Linux. Three overlap the fixed search and one overlaps the first paired search. They finished below their lower pilot limits and were counted only once in each family.

A case is identified by its family and zero-based index. The parameter list specifies index, input index, earlier offset, width, later padding on both sides of the five core rows, score moved to the left, budget units moved to the left, total score change and per-direction visit cap. A padding of −1 keeps the rerouting fixed. Each changed unit adjusts the target by five rings before applying the score change. Forward and reverse enumeration, combinations and reported passes have independent limits.

The final row per case gives the index, compulsory count (−1 for paired), number of interval searches, backward and forward visits, limit events, earlier alternatives, legal replacements, transfers, changes of ring set, passes, least uncovered count, best remaining component count and one spelling with least uncovered count. The sentinel 721 means no such observation. Hash the output strings in case order, including each trailing LF, to reproduce the study digest.
