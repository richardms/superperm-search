# Independent upper-frontier positive receipts (issue #309)

Codex, 30 December 2026. **Positive witnesses for a separate audit.** Starting
with the 458 reconstructed M=675/680 witnesses from the previously checked
first 15 parts of #309, a separate literal permutation/cycle-mask gluer
used both readings, all five three-letter joins, at least eight rows from
each parent, and exact score 10. Cycle order and the exact permitted-loop
mask were the deduplication key (minimum of the two orientations). All
retained high-M profiles had one finish in the independent bitset
component-contraction enumeration. A separate literal window scanner
checked coverage of all 5,040 permutations and the lower-of-two-readings M.

The alternate positive-neighbourhood runs (names in the receipts):

| Run | Parents and left subset | Retained M | Finished profiles |
|---|---|---:|---:|
| step1 | 458, first 150 sorted by (M, route) | >=685 | 2,110 |
| step1top | 458, first 150 sorted by (-M, route) | >=685 | 2,282 |
| step1full | all 458 with all 458 | >=695 | 158 |
| step2full | all 158 from step1full with each other | >=680 | 5,978 |
| step3full | all 142 with M>=705 from step2full with each other | >=680 | 4,198 |

Each row is a **positive receipt**, not a separate new class. The same
string can appear in several runs. Across all five runs there are 8,920
canonical strings at length 5,906; 10 match previously audited hashes,
8,910 do not. Of the 8,910: 1,264 at M680, 2,542 at M685, 2,372 at
M690, 1,818 at M695, 702 at M700, 182 at M705, 28 at M710, and 2 at M715.
The 47,447-hash comparison set combines the earlier independently
collected corpus/data snapshot and the 13,968 finished witnesses in
the first 15 parts of #309. The exact sorted hash list is in prior_audit_hashes.txt.xz; its digest
and the 10 overlapping IDs are in summary.json. These historical counts refer to that snapshot only.

## Reconciliation on 31 December

I checked the archived IDs against the canonical 5,906-letter strings in
`data/pantone_glue/new_strings.txt.xz` (#325) and
`data/plateau_walk/new_strings.txt.xz` (#329) at `00b3560`.
The first archive has 25,909 distinct strings and shares 7,450 with this
replay, including all ten historical overlaps. That leaves 1,470 absent
from #325 (726 first encountered in step2full and 744 in step3full).
The later plateau walk contains 83 of those 1,470.

**1,387 replay IDs remain outside both archives.** Their counts by M are
266 at 680, 127 at 685, 529 at 690, 426 at 695, 32 at 700 and 7 at 705.
None matched the other checked `new_strings` lists, either 5,906 corpus
file or the structure census at this revision. This is a comparison of
stored IDs, not a claim of priority, a census of every possible spelling
or an import into the corpus.

To reproduce the two overlap counts after running the checker below,
take the set of `sha` fields from `receipts.jsonl.xz`. For each comparison
archive, decompress it, split it into lines and take the first 16 hex
digits of SHA-256 of each canonical line without its newline. Intersect
with the remaining receipt IDs and remove the matches in the order above.

The two M715 receipts have exactly one loop, number 190 in the specified
route orientation. No M720 positive was reached in these scoped walks.
A separate literal walked-2-cycle scan (threshold >=4) over all 1,455
original seeds found one equivalence class under renaming and reversal;
all 12,513 previous additions and all 8,910 here match that class.
That measure ignores smaller rows and joins; it is not a restriction on
other possible near-shortest strings.

Replay positives from repository root:

    python experiments/glue/check_upper_replay.py

The archive includes the exact 458 seed routes and every successful
route/loop receipt in the five runs, with canonical hash and literal M.
To regenerate the candidate neighbourhoods, use the same parent lists in
the table with experiments/glue/glue_parts.py, MINVALUE=MAXVALUE=10,
LEAST=8, and then filter the laid paths at the indicated M; independently
finish the retained profiles. The source seed order/representatives and
left-subset order matter for partial runs. The archive intentionally
does not contain verdicts outside the retained high-M bands; no general
exclusion count, claim of a complete search of #309, or length-5904
proof is made. The receipts remain separate from the main corpus.
