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

The simultaneous comparison is in progress. No exclusion follows from the fixed-rerouting result for a different boundary, ring count or closing model.

## Offline reproduction

Follow the [stranded-edit instructions](stranded_edits.md) first. In `experiments/map_elites` substitute the completed pivot and window cache directories below. Keep assertions enabled. Follow the local sharing and pause rules on a shared computer.

```
python build.py --two
python two_regions.py --inputs PIVOT_DIR WINDOW_DIR
python two_regions.py pilot
python two_regions.py fixed --count 446
python two_regions.py paired --count 20585
```

For the gap intersection run the compiled program with no arguments and feed it `changed.txt` on standard input. For a smaller slice add `--first` and reduce `--count`. The local driver saves each case in a directory keyed by the executable, driver and runtime files. Check for a partial receipt before proceeding. The two input files are rebuilt from sorted path spellings with pinned digests. The first ten reference cases gave identical output on Windows and Linux. Three overlap the fixed search and one overlaps the first paired search. They finished below their lower pilot limits and were counted only once in each family.

A case is identified by its family and zero-based index. The parameter list specifies index, input index, earlier offset, width, later padding on both sides of the five core rows, score moved to the left, budget units moved to the left, total score change and per-direction visit cap. A padding of −1 keeps the rerouting fixed. Each changed unit adjusts the target by five rings before applying the score change. Forward and reverse enumeration, combinations and reported passes have independent limits.

The final row per case gives the index, compulsory count (−1 for paired), number of interval searches, backward and forward visits, limit events, earlier alternatives, legal replacements, transfers, changes of ring set, passes, least uncovered count, best remaining component count and one spelling with least uncovered count. The sentinel 721 means no such observation. Hash the output strings in case order, including each trailing LF, to reproduce the study digest.
