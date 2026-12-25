# Finishes that are mirror-symmetric except for a small defect (issue 94)

24 December 2026. Tools in `experiments/near_mirror/`, data in `data/near_mirror/`, tests in
`tests/test_near_mirror.py`. Vocabulary as in `docs/mirror_finish.md`: a main path is rows and joins, a finish
is a set of loops (2-cycles) that brings in every 1-cycle off the main path exactly once and hangs together as
a tree, and the value of a main path fixes the length (value 10: 5,906; 15: 5,905; 20: 5,904).

## Summary

| Question | Answer |
|---|---|
| How far are the known strings of 5,905 from being their own mirror image? | On the 26 known main paths that are mirror-symmetric as sets of 1-cycles: 10 loops of 62 to 74 |
| Can the defect be smaller on those main paths? | No. 8 or 9 unpaired loops: no finish (proved in under a second each); 10: a string of 5,905 |
| Does a search for "mirror-symmetric except for 10 loops" find anything on shorter main paths? | No. The solver is not faster with the defect than without it (5 of 5 test cases out of time) |
| New lists in the record's family: mirror-symmetric main paths with `[4321]` joins away from the centre, up to 55 rows | 50,851 main paths that no earlier list had |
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

So 10 is the smallest defect these main paths allow, and the known strings have it.

## 3. Does the defect help on shorter main paths? No

A search inside the near-symmetric family could have been easier than the search for any finish, as the
mirror pairing is (it is what makes Egan's strings of 5,906 findable). It is not.

| Main paths | Limit | Result |
|---|---|---|
| three undecided main paths of value 15 from issue 82 (27, 29 and 31 rows), DEFECT 10 | 120 s | all out of time |
| two main paths of value 10 from the sample below (34 and 36 rows), DEFECT 10 | 60 s | both out of time |

(`data/near_mirror/defect_10_on_shorter_main_paths.jsonl`.) These are five cases only; I stopped the two
passes after them, because the same solver without the counter runs out of time on the same five. The
counter does not cut the problem down the way pairing does: a problem in pairs has half the loops, while
here every loop stays, and the solver has to find out where the defect sits.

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
this sample, no finish at all. Below that the solver cannot say.

## 5. New lists: `[4321]` joins away from the centre

All 91 known main paths of 5,905 have five `[4321]` joins, and the earlier lists of mirror-symmetric main
paths allowed a four-letter join only at the centre. So I listed the family with them anywhere:

    python3 experiments/mirror_finish/list_paths.py 27 10 321,4321 OUT 643

Rows of 6, 4 and 3, joins 321 and `[4321]`, palindromes with up to 27 rows in a half (up to 55 rows), value
10 or more: 138,936 main paths in 173 seconds (value 10: 110,298; value 15: 28,574; value 20: 64). Of them
50,851 are in no earlier list (`data/near_mirror/paths_four_letter_joins_to_55_rows.jsonl.gz`); the verdicts
are in `verdicts_four_letter_joins.jsonl.gz`.

| Value | New main paths | Rows | `[4321]` joins | Result |
|---|---|---|---|---|
| 20 (5,904) | 10 | 50 to 54 | 2 | none has any finish (search) |
| 15 (5,905) | 15,220 | 41 to 55 | 1 to 5 | none has any finish (15,191 by the search, 29 by the solver in at most 55 s) |
| 10 (5,906) | 35,621 | 36 to 54 | 2, 4 or 6 | 35,072 have no finish at all (search); the other 549 have no finish in mirror pairs; of these the solver proves 495 without any finish and leaves 54 (36 to 44 rows) out of time at 60 s |

"Search" is `settle` at 100,000 steps; "solver" is `sat_finish/sat_list.py` in mode `full`; the mirror pairs
are `mirror_finish/run_list.py` with no barred symbol at 3 million steps (the longest proof took 2.1
million). All solver proofs here needed no tree cut.

The limits of this list are the ones in the command: other rows (5, 2, 1), other joins (312, 231, the other
four-letter joins, the `[213]` and `[132]` of the record's ends) and longer halves are outside. The known
main paths of 5,905 are outside as well: they have 62 to 74 rows. One of them is of exactly this family, a
palindrome of 70 rows with rows of 6, 4 and 3 and five `[4321]` joins (the first line of
`known_5905_smallest_defect.jsonl`); the other twelve palindromes among them have joins `[213]`, `[132]` or
312 and rows of 5 as well. So this does not rule out a relative of the record in general. It says that the
record's own simple family is empty at 5,904 and 5,905 up to 55 rows, 15 rows short of its known member.
Listing it to 70 rows is out of reach here (the list grows about 2.5 times per extra row of the half), and
long palindromic main paths are what the published search behind the record covered (Teodorescu: 20 million
palindromic kernels of 29 to 81 rows).

## 6. What it means

1. The record is a mirror-symmetric object with one asymmetric place of 10 loops, and that is the least
   its main paths allow. A search for new strings of 5,905 should not ask for full mirror symmetry of the
   finish (issue 70 showed there is none) and gains nothing from asking for a small defect (section 3).
2. The proved empty region around the record is larger by 50,851 main paths, 15,230 of them at values that
   would equal or beat it.
3. For variety the positive result of the day is elsewhere: finishes with a larger symmetry group on
   symmetric main paths of 5,907 (`docs/group_finish.md`, issue 95).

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
