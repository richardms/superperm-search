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

### Positive control for transferring three rings

In the ongoing focused comparison, case 18,908 uses source 238 at offset 21. Give the earlier interval three extra rings, requiring three fewer on the right. Exactly one left alternative survives, and two new right spellings compose with it. Both change the ring set and transfer rings across intervals. The better pair leaves **11 uncovered rings**. This case finished without a limit. It was reproduced independently on Windows. It is a useful test case for the method and is still short of the necessary coverage.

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
```

For the gap intersection run the compiled program with no arguments and feed it `changed.txt` on standard input. For a smaller slice add `--first` and reduce `--count`. The local driver saves each case in a directory keyed by the executable, driver and runtime files. Check for a partial receipt before proceeding. The two input files are rebuilt from sorted path spellings with pinned digests. The first ten reference cases gave identical output on Windows and Linux. Three overlap the fixed search and one overlaps the first paired search. They finished below their lower pilot limits and were counted only once in each family.

A case is identified by its family and zero-based index. The parameter list specifies index, input index, earlier offset, width, later padding on both sides of the five core rows, score moved to the left, budget units moved to the left, total score change and per-direction visit cap. A padding of −1 keeps the rerouting fixed. Each changed unit adjusts the target by five rings before applying the score change. Forward and reverse enumeration, combinations and reported passes have independent limits.

The final row per case gives the index, compulsory count (−1 for paired), number of interval searches, backward and forward visits, limit events, earlier alternatives, legal replacements, transfers, changes of ring set, passes, least uncovered count, best remaining component count and one spelling with least uncovered count. The sentinel 721 means no such observation. Hash the output strings in case order, including each trailing LF, to reproduce the study digest.
