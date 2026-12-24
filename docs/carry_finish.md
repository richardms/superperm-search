# Carrying a finish to a main path with one end changed (issue 75)

24 December 2026. Tools: `experiments/carry_finish/`. Data: `data/carry_finish/`. Tests:
`tests/test_carry_finish.py`. Words as in `docs/cross_finish.md`: a string is a main path (rows and joins) and a
finish (loops); a loop hangs from one 1-cycle and brings in five more.

## Summary

Issue 73 changed the finish and kept the main path. Here the main path is changed, at one end, and as much of
a known finish as possible is kept: every loop that still fits stays, the loops around the change are freed,
and the exact search of `every.py` lists every way to complete the rest.

| test | result |
|---|---|
| known ground: between known main paths of 5,905 that differ at the right end | all four finishes found in 303 of 303 cases |
| the 10 short main paths of 5,906, one end changed, same value | 87 changed main paths, 2 get a finish, both are re-readings |
| the 27 short main paths of 5,907 (counting both directions), same value | 744 changed main paths, 8 get a finish, all re-readings |
| 5,906 to 5,905: an end changed so that the value rises by 5 | 193 changed main paths, no finish carried; plain search: 75 dead, 118 not decided |

So the method works where a finish exists next door, and on the short main paths there is next to nothing next
door. The only neighbours found are **re-readings**: the same rows and loops, with one to three loops at the
end of the main path walked as rows, or the other way round. They give 28 strings that are new as strings
(4 of 5,906, 24 of 5,907) and not new in substance.

Together with issue 50 (the long main paths of 5,905 do not extend) and issue 73 (free a third of the loops of
a finish and nothing else fits) the picture is: every known string near the record is a rigid object. Local
moves, on the loops or on the ends of the main path, do not lead from one to a really different one.

## 1. The carry

Let F be a finish of the main path A, and B a main path that agrees with A except for its last rows.

- 1-cycles that B visits and A does not: the loops of F that brought them in are dropped.
- 1-cycles that A visits and B does not: they must now be brought in by loops.
- Loops of F that the new rows of B forbid are dropped.

Every other loop of F is kept. The kept loops can never close a ring with the new main path (each dropped loop
was the only link of its 1-cycles towards the main path), so the kept set is always a legal start. `carry`
then calls `every(B, keep=...)`, which lists every finish of B that contains the kept loops, and can first free
about `extra` more loops of F around the change. The list is proved complete for the kept set; "nothing" is not
a proof that B has no finish.

Changes at the left end are changes at the right end of the main path read backwards (`backwards`).

`end_changes(text, cut, add, gain)` lists the changed main paths: the last `cut` rows or fewer are replaced by
up to `add` rows with any three-letter joins, the value changes by `gain`, no 1-cycle is met twice, and each
different set of 1-cycles is listed once. The lists are short, because a row of 6 next to rows of 6 nearly
always meets a 1-cycle of the main path again: Egan's 18 rows `666466646646664666` have 8 changes of the same
value with (cut 2, add 3), 17 with (3, 4) and 47 with (4, 5).

## 2. Known ground

The 91 written main paths of 5,905 are 24 different sets of 1-cycles when laid from the same start. For each
written main path, the right-end changes with (cut 6, add 7) contain other known main paths: 303 pairs in all.
In every pair the four finishes of the first, carried over with nothing extra freed, give exactly the four
finishes of the second.

## 3. Short main paths, same value

`run.py` takes every main path of 5,906 and 5,907 with at most 40 rows and a stored finish (the pool of issue
73: Egan's seven, the three of issue 70, the 27 of 5,907), in both directions, changes the right end with
(cut 3, add 4), and carries every known finish, first as it is and then with about 20 more loops freed.

| length | main paths | changed main paths | searches | changed main paths with a finish | new strings |
|---|---|---|---|---|---|
| 5,906 | 10 | 87 | 12,332 | 2 | 4 |
| 5,907 | 27 | 744 | 7,018 | 8 | 24 |

All searches ended, most at once: the kept loops and the new rows leave some 1-cycle that no loop can bring in.

More freedom does not help. On Egan's 18 rows, 12 finishes and all 17 changes: with about 48 loops freed and
with about 68 freed still only the re-reading below gets a finish (median 6 and 2,148 steps; with 68 freed, 15
of the 204 searches were cut off at 2 million steps). With about 83 freed, 116 of 204 searches no longer end.

### Re-readings

A loop costs one letter more than plain walking (it splits the 1-cycle it hangs from), and so does a row of 5
with its three-letter join. So if a loop hangs in the right place next to the end of the main path, it can be
walked as a last row of 5 instead, with the same length, and a last row of 5 can be walked as a loop. The
permutations come in a different order, so it is a different string, but the same rows and loops.

- `666466646646664666` (18 rows) with a row of 5 added: 4 finishes, each a known finish less one loop.
- Egan's 20 rows `56664666466466646665` are his 18 rows with such a row of 5 at each end. His two strings on
  the 20 rows are re-readings of strings he lists on the 18 rows: put the two loops back and both directions
  land on finishes among his 52 there.
- 5,907: eight changed main paths, among them `66366636666[4321]66663666` (the last rows `366` walked as three
  loops).

The table of all ten is in `data/carry_finish/summary.md`.

## 4. One step up

A row adds at most 1 to the value, and rows of 6 next to each other mostly meet the main path again, so a
change that raises the value by 5 makes the main path much longer. With (cut 4, add 14) the ten short main
paths of 5,906 have 193 such changes; they are 7 to 14 rows longer than the main path they come from, and none
has fewer than 29 rows. Carried finishes (three per main path, 494 searches): every search ends at once without a finish. The
plain exact search with a limit of 100,000 steps proves 75 of the 193 dead and leaves 118 undecided
(`data/carry_finish/step_up_5906.jsonl`). These are short main paths of value 15, the kind that earlier work
(12 December) could only decide with minutes of CP-SAT each. Nothing here says that one of them works.

## 5. What this does not show

- Only one end is changed at a time, by a few rows, with three-letter joins.
- A changed main path whose finishes share little with the known finishes is not found.
- New strings are compared with the strings stored in this repository, not with public collections.

## Files

| file | content |
|---|---|
| `experiments/carry_finish/carry.py` | `end_changes`, `carry`, `backwards` |
| `experiments/carry_finish/pool.py` | the known finishes of the short main paths |
| `experiments/carry_finish/run.py` | rebuilds `data/carry_finish/` in about 5 minutes |
| `data/carry_finish/strings_carry.jsonl.gz` | the 28 re-read strings: length, main path, the known main path it came from, loops added and dropped, loops, string |
| `data/carry_finish/step_up_5906.jsonl` | the 193 changed main paths of value 15 with the verdict of the plain search |
| `data/carry_finish/summary.md` | the tables |
