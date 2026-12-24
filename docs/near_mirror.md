# Finishes that are mirror-symmetric except for a small defect (issue 94)

24 December 2026. Tools in `experiments/near_mirror/`, data in `data/near_mirror/`, tests in
`tests/test_near_mirror.py`. Vocabulary as in `docs/mirror_finish.md`: a main path is rows and joins, a finish
is a set of loops (2-cycles) that brings in every 1-cycle off the main path exactly once and hangs together as
a tree, and the value of a main path fixes the length (value 10: 5,906; 15: 5,905; 20: 5,904).

## Summary

| Question | Answer |
|---|---|
| How far are the known strings of 5,905 from being their own mirror image? | On each of the 26 mirror-symmetric sets of 1-cycles, two finishes have defect 10 and two have defect 26 |
| Can the defect be smaller on those main paths? | No. 8 or 9 unpaired loops: no finish (proved in under a second each); 10: a string of 5,905 |
| Does a search for "mirror-symmetric except for 10 loops" find anything on shorter main paths? | All five tests timed out with and without the counter. Relative speed is undetermined |
| New mirror-symmetric paths with at least one `[4321]` join, up to 55 rows | 50,851 paths, including 9,301 with only a central four-letter join |
| ... of value 20 (would be 5,904) | 10, none has any finish |
| ... of value 15 (would be 5,905) | 15,220, none has any finish |
| ... of value 10 (5,906) | 35,621: none has a finish that is its own mirror image; 35,567 have no finish at all; 54 (36 to 44 rows) ran out of time at one minute |

No new string came out of this. What it adds is a measurement of how the record is built and a larger proved
empty region around it.

## 1. The measurement

`data/cross_finish/every_finish_5905.jsonl` (issue 73) holds every finish of the 91 known main paths of 5,905:
four each, which give exactly the 98 published strings. `measure.py` compares them.

**Between the four finishes of one main path.** Counting the loops of one finish that the other does not
have, the six pairs give 8, 8, 10, 18, 18 and 26 on all 91 main paths. That is the pattern of three places
where a finish has a choice:

- a place A with two fillings that differ in 10 loops;
- a place B with two fillings that differ in 8 loops, open only with the first filling of A;
- a place B' with two fillings that differ in 8 loops, open only with the second filling of A.

So the four finishes are (A1, B1), (A1, B2), (A2, B'1), (A2, B'2), and the distances are 8 and 8 inside a
filling of A, and 10, 18, 18, 26 across.

**Against the mirror.** 26 of the 91 main paths are mirror-symmetric as sets of 1-cycles (13 of them are
palindromes as texts; `mirror_map` in `near.py` finds the map for the others from
`mirror_finish/symmetries.py`). The mirror then takes finishes to finishes. On all 26 it exchanges the four
finishes in two pairs, and the count of loops of a finish whose mirror image is not in the same finish is
10, 10, 26, 26. So the mirror image of one filling of A is the other filling: the record is its own mirror
image everywhere except in A, where the two fillings are mirror images of each other and neither is
symmetric in itself. `data/near_mirror/known_5905_mirror_defect.json` has the numbers per main path.

This fits what issue 70 found from the other side: none of the known mirror-symmetric main paths of 5,905
has a finish that is its own mirror image.

## 2. The tool

`near.py ROUTE [DEFECT 10] [SECONDS 600]` searches a mirror-symmetric main path for every finish in which
at most DEFECT loops have no mirror partner in the finish. It is the model of `sat_finish/satfin.py` for all
finishes (one variable per loop and place where it hangs, exactly one for every 1-cycle off the main path,
rings of two loops excluded, tree cuts added when an answer does not hang together), plus one variable per
loop ("used"), one per mirror pair of loops ("exactly one of the two is used") and a counter that allows at
most DEFECT such pairs. DEFECT 0 is the family of `mirror_finish/mirror.py`; a large DEFECT is every finish.
"dead" is a proof for that DEFECT only. It needs PySAT (`pip install python-sat`), like `satfin.py`.

**On the 26 known main paths** (`known.py`, `data/near_mirror/known_5905_smallest_defect.jsonl`): DEFECT 8
and DEFECT 9 are dead on all 26 with no tree cut, in at most half a second each; DEFECT 10 gives a string of
5,905 with exactly 10 unpaired loops on all 26. On the record's main path of the tests DEFECT 0 is dead too,
and 12 works like 10.

So 10 is the minimum on each of these 26 main paths. Two of the four finishes attain it on each path.

## 3. Does the defect help on shorter main paths?

A search inside the near-symmetric family could have been easier than the search for any finish, as the
mirror pairing is (it is what makes Egan's strings of 5,906 findable). These five trials timed out in both modes.

| Main paths | Limit | Result |
|---|---|---|
| three undecided main paths of value 15 from issue 82 (27, 29 and 31 rows), DEFECT 10 | 120 s | all out of time |
| two main paths of value 10 from the sample below (34 and 36 rows), DEFECT 10 | 60 s | both out of time |

(`data/near_mirror/defect_10_on_shorter_main_paths.jsonl`.) These are five cases only; I stopped the two
passes after them, because the same solver without the counter runs out of time on the same five. A problem
in pairs has half the loops, while here every loop stays, and the solver has to find out where the defect sits.

## 4. A sample of the listed main paths of 5,906 for any finish

The earlier lists hold 33,076 mirror-symmetric main paths of value 10 with up to 40 rows (issue 86), tested
for finishes that are their own mirror image. Do they have finishes of another kind? 120 of them, picked at
random in three bands of rows (40 each of 30 to 32, 34 to 36 and 38 to 40 rows), with the plain search of
`superperm.forest.settle` at 100,000 steps and then the solver for one minute
(`data/near_mirror/sample_value10_any_finish.jsonl`):

| Rows | Main paths | No finish at all | Out of time |
|---|---|---|---|
| 38 to 40 | 40 | 40 (27 by the search, 13 by the solver) | 0 |
| 30 to 36 | 80 | 52 (23 by the search, 29 by the solver) | 28 |

No finish. From about 38 rows on, a listed main path of value 10 without a mirror-symmetric finish has, in
this sample, no finish at all. Of the 80 shorter paths, 28 remain undecided.

## 5. New lists with at least one `[4321]` join

All 91 known main paths of 5,905 have five `[4321]` joins, and here the generator allows
these joins anywhere, including away from the centre:

    python3 experiments/mirror_finish/list_paths.py 27 10 321,4321 OUT 643

The command grows up to 27 rows per half with lengths 6, 4 and 3. It tries a central join or a
central row of 6, 4 or 2 separately. It generated 138,936 palindromes of value at least 10 in 173
seconds (110,298 of value 10, 28,574 of value 15 and 64 of value 20).

Keep the 51,598 route texts containing `[4321]`. Removing the 747 already in the earlier mirror lists
leaves 50,851 in `data/near_mirror/paths_four_letter_joins_to_55_rows.jsonl.gz`, with results in
`verdicts_four_letter_joins.jsonl.gz`. Of these, 9,301 have just one such join, necessarily central,
and 41,550 have one or more away from the centre. A central row of 2 occurs on 842 paths.

| Value | New main paths | Rows | `[4321]` joins | Result |
|---|---|---|---|---|
| 20 (5,904) | 10 | 50 to 54 | 2 | none has any finish (search) |
| 15 (5,905) | 15,220 | 41 to 55 | 1 to 5 | none has any finish (15,191 by the search, 29 by the solver in at most 55 s) |
| 10 (5,906) | 35,621 | 36 to 54 | 2, 4 or 6 | 35,072 have no finish at all (search); the other 549 have no finish in mirror pairs; of these the solver proves 495 without any finish and leaves 54 (36 to 44 rows) out of time at 60 s |

"Search" is `settle` at 100,000 steps; "solver" is `sat_finish/sat_list.py` in mode `full`; the mirror pairs
are `mirror_finish/run_list.py` with no barred symbol at 3 million steps (the longest proof took 2.1
million). All solver proofs here needed no tree cut.

**Earlier entries matter.** Of the 705 earlier value-15 paths matching this filter, the two
`mirror_value15_*any_finish.jsonl.gz` archives in `data/sat_finish/` rule out 703. Two timed out
for unrestricted finishes and are already counted among the 18 open paths in issue 82:

- 32 rows, `6666466646646666[4321]6666466466646666`
- 35 rows, `6666466646666[4321]666646666[4321]6666466646666`

Thus the two passes together rule out 15,923 of 15,925 matching value-15 paths.

For issue 102, require every row, including the centre, to have length 6, 4 or 3. All 842 central twos
are in the new value-15 list. Removing them leaves 14,378 new paths. All 705 earlier entries still qualify,
so **15,081 of 15,083** are ruled out and the two above remain open. All 10 new value-20 paths qualify.
These figures require at least one `[4321]` join. A search that also allows paths with only 321 joins must
account for those separately.

The 70-row
palindrome on the first line of `known_5905_smallest_defect.jsonl` lies beyond the length limit.
It has five `[4321]` joins. The other twelve palindromic texts among the known paths use at least
one other join code. The earlier estimate of about 2.5 times as many paths for each additional
row per half makes enumeration to 70 rows expensive.

These figures say nothing about paths with no `[4321]` join, other join codes, other row choices
or longer halves.

## 6. What it means

1. A defect of 10 is attainable and minimal on the 26 known mirror-symmetric class sets. The five
   timeouts give no general restriction on other paths or verdict on the counter's usefulness.
2. Of the 50,851 new paths, **50,797 have no finish of any kind**, including all 15,230 that
   would equal or beat the record. The remaining 54 are excluded only in mirror pairs. Their
   unrestricted searches timed out.
3. See [issue 95](group_finish.md) for larger symmetry groups on main paths of 5,907.

## Files

| File | Content |
|---|---|
| `experiments/near_mirror/measure.py` | the measurement of section 1 |
| `experiments/near_mirror/near.py` | the finisher with a defect |
| `experiments/near_mirror/known.py` | section 2: the smallest defect on the 26 main paths |
| `data/near_mirror/known_5905_mirror_defect.json` | section 1, per main path |
| `data/near_mirror/known_5905_smallest_defect.jsonl` | section 2: DEFECT 8, 9 and 10 on the 26 main paths |
| `data/near_mirror/defect_10_on_shorter_main_paths.jsonl` | section 3 |
| `data/near_mirror/sample_value10_any_finish.jsonl` | section 4 |
| `data/near_mirror/paths_four_letter_joins_to_55_rows.jsonl.gz` | section 5: the 50,851 new main paths |
| `data/near_mirror/verdicts_four_letter_joins.jsonl.gz` | section 5: one verdict per main path |
