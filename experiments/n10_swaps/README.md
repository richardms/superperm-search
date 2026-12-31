# Swap and re-join at n = 10 (issue 342)

Goal: a string on 10 symbols shorter than 4,034,842 letters (W-0483, Bruno Bucciotti, 29 December 2026). **Not reached.**

## The model
Jay Pantone's construction: each of the 5,040 cyclic orders of eight letters gets a row (a start and a length v, cost 8 - v) or none, and the
rows form closed walks. The length is

    4,032,007 + Q + J        Q: cost of the rows, J: letters spent on joining the pieces that are left, at least (pieces - 1)

Pieces are counted as connected parts of the graph whose arcs are the slices and whose points are their seven-letter overlaps. `chk.py` counts
them from the slices themselves, and the fast counters in the C++ programs are compared with a full count while they run.

## What the record is
Read back from the string (hash and all 3,628,800 permutations checked): Q 2,832, 4 pieces, J 3. A new record needs Q + J of 2,834 or less.
Undoing its local changes gives the symmetric plan it was built from: 52 closed walks (36 of 112 rows, 16 of 63), Q 2,688, 48 symmetries.
Against it the record has 16 separate joins: 12 that cost nothing, two of 16 and two of 56, together 144.
(Andrei Teodorescu's note on W-0479 describes the same symmetric plan.)

## Searches
| search | result |
|---|---|
| up to three small swaps at once on the record (82 million combinations, swaps from the list `data/tpl.xz`) | none shorter |
| annealing with small swaps from the record | none shorter |
| choosing joins on the symmetric plan (`units.cpp`), join lists of 192 to 2,902 | every logged run comes back to Q 2,832 with 4 pieces, usually in seconds, none goes lower |
| the same with a list of 21,574 | none lower than Q + pieces = 2,836; a 40-second repeat stopped at 2,838 |
| the same with lists of 12,439 joins or more that hold many expensive ones | too crowded: runs stop at Q + pieces = 2,859 to 2,897 (record 2,836), so they say nothing |
| every cheap join that cuts each walk at most once (`dfs.cpp`, average cost per cut up to 3.4, joins that replace two rows at a time) | the record's kind (17 walks for 56) and one more (15 walks for 48); the second does not lead to a better total |
| one closed walk through everything, exact solver (`cps.py`) | Q 2,840 is the least for the rows of the known plans; wider row lists not settled |
| other symmetric starting plans from nothing (39 groups, 1,197 runs) | no better start than the record's was joined successfully. Re-finds Jakub Halfar's plan (Q 2,352, 350 pieces after joining); a new one with Q 1,680 and 1,344 pieces only got to Q + pieces = 2,968 here (corrected: 2,849 to 2,853 with a repaired trip finder, see [`../n10_map_elites`](../n10_map_elites/README.md)). Two more (Q 2,520) were joined later and stay far from the record |

Limits: these are searches in a model, not proofs. The search from nothing did not re-find the record's own symmetric plan, so it can miss
good starting plans; that plan also has reversal symmetry, which `plan.cpp` cannot use; `../n10_map_elites` can.

Control: at n = 8 `plan.cpp` finds the record's plan (Q 64, 16 pieces) from nothing in a few seconds.

## Files
`plan.cpp` symmetric plans from nothing. `swap.cpp`, `deep.cpp` small swaps. `units.cpp` choice of joins. `dfs.cpp`, `dfs2.cpp` lists of joins.
`undetour.py`, `extract.py` string to plan. `sym.py`, `base.py` symmetries and the symmetric plan. Programs expect the files of `data/` beside them
(unpack the `.xz` ones). Plans under `data/` come from Almanac strings W-0479, W-0482 and W-0483 (CC BY 4.0).
