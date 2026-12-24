# The clause-learning finisher with minutes instead of seconds (issues 82, 48, 70, 75, 79)

24 December 2026. Continues `docs/sat_finish.md`, which compared the finisher on a clause-learning solver
(`experiments/sat_finish/satfin.py`, PySAT with CaDiCaL 1.9.5) with our own search at 20 to 30 seconds a case
and found them about equal. This second pass gives the solver 2 to 15 minutes a case and runs it over the
cases that our own searches left undecided. New tools: `experiments/sat_finish/sat_list.py` (runs a list,
appends one line per main path, can be started again) and `sat_bars.py` (the same with each symbol barred from
hopping in turn). Data: `data/sat_finish/`. Tests: `tests/test_sat_second_pass.py`. Section 7 adds a side
test with its own tool, `experiments/mirror_finish/symmetries.py`.

Words as in the earlier write-ups. A main path of value V gives a string of 5908 - V/5 symbols once it is
finished with loops: value 10 a 5,906, value 15 a 5,905.

- **Dead** from the solver is a proof that the model has no answer, in the family that was asked for: "full"
  asks for any finish, "pairs" only for finishes that are their own mirror image (the half-size problem of
  `docs/mirror_finish.md`), and a barred symbol only for finishes in which that symbol never hops.
- **No added cut** means that the solver proved it on the model it starts with: every 1-cycle off the path is
  brought in exactly once, and no two loops hang on each other. No further ring constraints were needed.
  This alone does not rule out an exact cover that allows two-loop rings (see `docs/sat_finish.md`).
- **Open** means the run reached its time or step limit without a verdict. Up to seven of these runs shared four cores, so the seconds
  are rough and the number of conflicts in the data files is the better measure of work.

## Summary

**No new string.** Every new verdict is "no finish", apart from three main paths that were already known to
have one. What the pass adds is exclusions. The last column says what was not run:

| section | cases that our own searches had left open | family | dead | finish | out of time | not run |
|---|---|---|---:|---:|---:|---:|
| 1 | the 2 undecided two-fold chains of issue 48 | any finish | 2 | 0 | 0 | 0 |
| 2 | 238 mirror-symmetric main paths of value 15, open in the plain search at 100,000 steps | any finish | 220 | 0 | 18 | 0 |
| 2 | the 24 hardest of these, each symbol barred in turn: 122 cases | that symbol never hops | 122 | 0 | 0 | 0 |
| 3 | 46 mirror-symmetric main paths of value 10, open in mirror pairs at 100 million steps (39 different problems) | mirror pairs | 14 | 3 | 29 | 0 |
| 4 | 12 mirror-symmetric main paths of value 15 with rows of 2, new to the lists | any finish | 9 | 0 | 3 | 0 |
| 5 | the 118 undecided step-up main paths of issue 75 (value 15) | any finish | 37 | 0 | 3 | 78 |
| 5 | the 81 without a negative result in the step-up pass, each symbol barred in turn: 561 cases | that symbol never hops | 561 | 0 | 0 | 0 |
| 6 | the 251 undecided pieces of issue 79 (value 10), each symbol barred in turn: 1,757 cases | that symbol never hops | 725 | 0 | 0 | 1,032 |

- **Where the solver wins.** Main paths of about 33 rows and more, and problems made smaller by the mirror
  pairing or by a barred symbol. There it proves in seconds to minutes what our own search left open after
  millions of steps: both chains of issue 48, 102 of 102 barred pieces that our search had left open, 37 of 40
  step-ups and all 561 barred step-ups.
- **Where it does not.** Main paths of value 15 with 27 to about 35 rows and nothing barred stay open at 10 to
  15 minutes. And it is poor at *finding* finishes: on Egan's 26-row main path, which has two published
  finishes, it runs out of time at 10 minutes both in mirror pairs and for any finish. A barred symbol does
  not make it a finder either (section 8).
- **What this changes in `docs/sat_finish.md`.** Its verdict "not a breakthrough" was drawn at 20 to 30
  seconds a case. It stands for finding strings. For proofs that a main path has no finish the solver with
  minutes of time is the strongest tool we have.
- **The picture at 5,905.** Of the 9,781 value-15 paths in section 2, 9,763 have no finish and
  the remaining 18 would require every symbol to hop. This conclusion covers the section 2 lists only.
  In the separate short-row supplement (section 4), three more paths remain undecided for any finish. None of the 118 step-up main
  paths has a finish in which a symbol never hops either (section 5). The known main paths of 5,905 are of
  another kind: 62 to 74 rows with five four-letter joins, far beyond these lists.

## 1. The two undecided two-fold chains of issue 48: both dead

Issue 48 listed 6,803 closed chains with rotational symmetry that could give 5,904 to 5,906. None has a
symmetric finish, and 6,801 were proved to have no finish at all. Two stayed undecided after 25 minutes of
CP-SAT each, and later after 300 million steps of our own search and with each single symbol barred:

| chain | as a main path | rows | value |
|---|---|---|---|
| `364666466646666[4321]6666` twice | `6666364666466646666[4321]6666364666466646666` (cut at a four-letter join) | 38 | 15 |
| `4446664666446664666` twice | `44466646664466646664446664666446664666` | 38 | 10 |

A finish of the first would have been a string of 5,905 on a 38-row main path, far from the record's
construction. The solver settles both:

| main path | CaDiCaL 1.9.5 | Glucose 4 |
|---|---|---|
| `6666364666466646666[4321]6666364666466646666` | dead, 167 s, 1.89 million conflicts | dead, 354 s, 1.88 million conflicts |
| `44466646664466646664446664666446664666` | dead, 84 s, 1.16 million conflicts | dead, 223 s, 1.23 million conflicts |

Both solvers rejected the initial formula for each path. Beyond the exact-cover clauses, it contains
1,032 distinct two-loop exclusions on the first path and 940 on the second. These exclusions are
necessary for a tree. Thus **all 6,803 listed chains of issue 48 are dead**, and there is no
5,905 on that 38-row main path. For comparison, the plain search `superperm.forest.settle` with 120 random
orders at 2 million steps each (8 minutes a chain) decided neither. File `two_fold_chains.jsonl`.

Cutting the first chain just after row 15 starts the path at row 16. With this starting permutation,
the chain and path visit the same 210 classes and forbid the same loops. The second chain already
starts at the cut. Both closed values are 10. Removing a four-letter join raises the first open
value to 15, while removing a three-letter join leaves the second at 10.

## 2. Mirror-symmetric main paths of value 15: any finish, and one barred symbol

The record of 5,905 was found on a main path that is its own mirror image, with a finish that is not: as we
read Teodorescu's account, he re-tested long palindromic kernels without the symmetry condition on the finish. `docs/mirror_finish.md`
lists the mirror-symmetric main paths of value 15 with up to 41 rows (rows of 3 to 6 with 2 also allowed at the centre; three-letter joins, with
`[4321]` allowed as the centre join, up to 41 rows; all 28 joins up to 39 rows): 882 main paths of 27 to 41
rows, none with a mirror-symmetric finish.
This section asks the 882 for any finish. The generator retains the mirror filters.
For instance, `list_paths.py` skips mirrors fixing a 1-cycle. That condition on a mirror finish
does not rule out an asymmetric finish on an omitted path.

| step | main paths | dead | out of time |
|---|---:|---:|---:|
| plain search `settle`, 100,000 steps | 882 | 644 | 238 |
| solver, any finish, 600 seconds (900 for nine of them) | 238 | 220 | 18 |

So **864 of the 882 have no finish of any kind**, and 18 are undecided. The solver's 220 proofs took a median
of 0.3 seconds (149 under a second, 211 under a minute, the longest 433 seconds) on main paths of 31 to 41
rows, and none added a cut. The 18 undecided have 27 to 37 rows (one each of 27, 29 and 37 rows, four of 31,
two of 32, six of 33, three of 35). Each of them ran out of time, twelve at 600 seconds and six at 900.

**One barred symbol.** In every published string of 5,905 one symbol never hops (`docs/never_hop.md`). For
the 24 main paths that were hardest (the 18 above and six that the solver proved dead late), `sat_bars.py`
bars each symbol in turn. The mirror renaming swaps symbols in pairs, and the two symbols of a pair give the
same case read backwards, so one of each pair is run: 122 cases.

| cases | dead | out of time |
|---:|---:|---:|
| 122 | 122 | 0 |

101 of the proofs take under a second, and none added a cut. The slowest by far is the shortest main path of
value 15 in the list, `666646664664666466466646666` (27 rows), with symbol 3 barred, one of the three symbols
that its mirror renaming keeps: out of time at 10 minutes, then **dead after 52 minutes** (3,107 seconds, 11.4
million conflicts) in a run of its own. The next slowest: 238 seconds (symbol 4 on the same main path), 57 and
34 seconds.

Together with the first table: **none of the 882 listed main paths has a finish in which some symbol never
hops.**

**The list continued to 47 rows.** `list_paths.py K 15 all3` with K = 21, 22 and 23 (4, 11 and 26 minutes)
continues the list with three-letter joins from 41 to 47 rows: 8,901 more main paths (218 of 42 rows, 932 of
43, 512 of 44, 2,082 of 45, 1,082 of 46, 4,075 of 47; 1,810 of them have `[4321]` as their centre join). Two
of the 46-row ones have value 20 and would give 5,904; they are the two shortest of the value-20 list in
`docs/mirror_finish.md`. The other 8,899 have value 15. **All 8,901 have no finish of any kind:** the plain
search at 100,000 steps proves 8,818 dead in under two minutes, and the solver the other 83 in 32 seconds
together, without an added cut. Files `data/mirror_finish/paths_value15_42_to_47_rows.jsonl.gz` and
`mirror_value15_42_to_47_rows_any_finish.jsonl.gz` (each line has its `value`).

These lists do not reach the known strings. All 91 written main paths of the published strings of 5,905 have
62 to 74 rows and five four-letter joins `[4321]` (`data/never_hop/known_5905_paths.jsonl`); a main path with at
most one four-letter join is of another kind at any length, and a finish on one would be a second family.

Files `mirror_value15_any_finish.jsonl.gz` (one line per main path: `tool` is `search` or `solver`) and
`mirror_value15_one_bar.jsonl`.

## 3. The mirror-symmetric main paths of value 10 that the pair search left open

For value 10 (5,906) the original mirror list with three-letter joins reaches 40
rows: 33,076 main paths (`docs/mirror_finish_many_orders.md`, section 8). In mirror pairs our own search
proved 33,027 dead, found finishes on 3 and reached its limit of 100 million steps on 46. Nine of the 46 are
known to have a finish from other sources (Egan's seven main paths and two other spellings of his 26-row main
path), so 37 were without a verdict.

Seven of the 46 are a second spelling of another one: the same 1-cycles walked with other joins, for example
`...3[213]66[132]3...` and `...4[312]55[312]4...`. They pose the same pair problem, so there are **39
different problems**.

The solver in pairs mode with 600 seconds a problem:

| verdict | main paths | different problems |
|---|---:|---:|
| dead | 14 | 12 |
| finish | 3 | 2 |
| out of time | 29 | 25 |

- **Dead:** 14 main paths of 22 to 30 rows, in 26 to 566 seconds (0.5 to 4.2 million conflicts); one proof
  added 2 cuts, the others none. Our pair search had given each of them 100 million steps.
- **Finish:** all three on main paths known to have one. Egan's 24-row `666366466646646664663666` (230
  seconds; his one published string there is 0 apart in the structure census), and the two spellings of the
  28-row main path `6646646646663[213]66[132]3666466466466` that walks the 1-cycles of Egan's 26-row main path
  with its middle changed (423 and 441 seconds; 0 apart from a string of Egan's).
- **Out of time:** 29 main paths of 18 to 26 rows (two of 18 rows, five of 20, four of 22, twelve of 24,
  six of 26). Among them are six of Egan's seven main paths, each with published finishes, such as his 26-row
  `66466466466644666466466466`. So "out of time" on these short main paths says little: the solver decides
  nothing below 22 rows, and above that only proofs come easily.

The 14 negative verdicts are all outside the nine known witnesses. Of the 37 previously undecided
route texts, **23 remain undecided**, representing 19 pair problems.
Two spellings inherit verdicts via `same_problem_as`. The other pairs have separate records.

File `mirror_value10_pairs.jsonl`.

## 4. Main paths with rows of 2 and 1: 385 more mirror-symmetric main paths

The lists so far used rows of 3 to 6 (a row of 2 only as the middle row). `list_paths.py 18 15 all3 OUT 654321`
and `list_paths.py 16 10 all3 OUT 654321` allow rows of 2 and 1 anywhere: value 15 up to 37 rows and value 10
up to 32 rows. They give 385 main paths that no earlier list has: 373 of value 10 (26 to 32 rows; 334 with
rows of 2, 39 with two rows of 1) and 12 of value 15 (35 and 37 rows, two rows of 2 each).

| search | value 10 (373) | value 15 (12) |
|---|---|---|
| our mirror-pair search, 3 million steps | 336 dead, 37 open | 12 dead |
| the same with one barred symbol (1,119 and 36 cases) | 1,114 dead, 5 open | 36 dead |
| solver, any finish, 300 seconds | not run | 9 dead, 3 out of time |

No finish. Files `data/mirror_finish/paths_rows_of_2.jsonl` and `verdicts_rows_of_2.jsonl.gz`; the solver's
lines for the 12 are in `mirror_value15_any_finish.jsonl.gz` with `row_of_2`.

## 5. The step-up main paths of issue 75

Issue 75 changed one end of a known main path of 5,906 so that the value rises to 15: 193 main paths of 29 to
39 rows, none with a finish carried over, 118 undecided by the plain search at 100,000 steps
(`data/carry_finish/step_up_5906.jsonl`). The solver, any finish, 300 to 600 seconds, on the 40 longest (36 to
39 rows): **37 dead**, with a median of 9 seconds and at most 366, no cut added; 3 out of time, all of 36 rows
(`666466466644666466466646663[312]646646666` at 600 seconds, and two with the end `...664[132]5[312]46666`
or `...664[312]6[132]36666` at 300). The other 78 (29 to 36 rows) were not run in this solver pass. File `step_up.jsonl`.

**One barred symbol.** `sat_bars.py` with 120 seconds a case on the 81 still open in this pass (78 with
seven symbols to bar, 3 that are their own mirror image with five): **all 561 cases dead** in 6.5 minutes
together, 524 of them in under a second, the slowest in 103, none with an added cut. With the 37 that are
dead outright: none of the 118 step-up main paths has a finish in which some symbol never hops, which is how
every known string of 5,905 is built. File `step_up_one_bar.jsonl.gz`.

**Overlap with section 2.** Three of the 81 route texts occur in the mirror list. Two 31-row paths,
`5666466646646664666466466646665` and `6666466644666466646664466646666`, have full negative verdicts
there. The 29-row path is still open. Thus **39 of 118 are excluded and 79 remain undecided** across
both archives. The two lists share one undecided path, so their 18 and 79 give 96 distinct undecided
route texts before the section 4 supplement.

## 6. The pieces of the record's main paths, with one barred symbol

Issue 79 cut pieces out of the record's main paths. 251 pieces of value 10 (23 to 54 rows) stayed undecided,
and with each of the seven symbols barred our own search left 721 of the 1,757 cases open at 3 million steps.
The solver with 120 seconds a case, longest pieces first, has run 725 cases (104 pieces of 44 to 54 rows, 103
of them with all seven symbols): **all 725 dead**, 723 without an added cut. Of these, 102 were open in our
own search; the solver needed a median of 0.6 seconds and at most 47 for them. In the other 623 cases the two
tools agree. Of the 1,032 outside the solver pass, **619 individual barred cases remain open** across both searches. File `pieces_value10_one_bar.jsonl.gz`.

## 7. Side test: symmetries of a main path beyond the mirror

A finish depends only on the set of 1-cycles that the main path visits. `symmetries.py` lists, for a main
path, which of the 10,080 maps (5,040 renamings, each with and without reversal) keep that set. A finish that
shares a symmetry is a smaller problem, and so far we asked only for the mirror (issue 70) and for the
rotations of closed chains (issue 48). The saved census covers 42,400 distinct route texts (5 minutes). For the extension in section 2
it includes the 1,150 paths of 42 and 43 rows only:

| symmetries of the set | main paths |
|---|---:|
| none | 986 |
| the mirror only | 41,395 |
| more (4 to 48 maps) | 19 |

- Of the 19, five have value 10 or 15: closed chains with two-, three- or five-fold symmetry, cut open. All
  five are proved to have no finish of any kind (plain search or solver, at most 109 seconds). This settles the five with extra symmetries.
  The ordinary mirror-pair questions in sections 3 and 4 remain separate.
- The other 14 have value 5: main paths of whole 3-cycles (`66666` has 20 maps, the corpus's main path and
  its three other spellings 48) and a few more. Finishes that share more than the mirror with such a main path
  would be highly symmetric strings of 5,907; not searched here.
- 13 of the 91 written main paths of 5,905 and 12 pieces of issue 79 are not palindromes as texts, but their
  set of 1-cycles is mirror-symmetric: they are other spellings of mirror-symmetric main paths. All 12 pieces
  have value 15 and are dead.

The other 7,751 paths of 44 to 47 rows add four with extra symmetries (three of order 4 and one
of order 6), giving **23 of 50,151** when included. To reproduce, run `symmetries.py` on
`paths_value15_42_to_47_rows.jsonl.gz` and keep only rows 44 to 47. All four are already counted
among the section 2 exclusions.

For the order-four example in issue 95, the corpus path visits 120 of 720 classes. Before any
forced choices, a group acting freely on the classes gives 600 / 4 = 150 off-path orbits.
A chosen loop has a unique parent class, so its stabiliser in that group is trivial as well.
Each orbit of four loops must bring in five class orbits. An invariant finish therefore needs
30 loop orbits. The test checks an example generated by swapping 6 and 7 and by swapping 2 and 4
with reversal.

Files `data/mirror_finish/set_symmetries.jsonl` (the 19) and `set_symmetries_summary.json`.

## 8. Does a barred symbol make the solver a finder?  No

Every string of Egan's has a symbol that never hops, and his main paths have known finishes, so they make a
test: can a tool find one of those finishes when it is told the symbol but not the mirror?

- The solver, any finish with one symbol barred, 240 seconds a case, on Egan's 24-row main path
  `666646646636636646646666` (his 8 strings there have symbol 5 never hopping): out of time with symbol 5
  barred (2.25 million conflicts), and with 1 and 3; dead with 2 and 7 (and so with 4 and 6, their partners
  under the mirror renaming). File `egan_24_rows_one_bar.jsonl`.
- Our own search without the mirror pairing (`never_hop/whole.py`), symbol 2 barred, on Egan's 18-row main
  path `666466646646664666`: 60 random orders of a million steps each, none ends.

Mirror pairing helped find these finishes. The limits reached without pairing give no exclusion
and do not bound the difficulty of other main paths of these lengths.

## Checks of the tool

- Egan's 24-row main path `666366466646646664663666` has one published string. The solver in mirror pairs
  finds a finish in 230 seconds, and the structure census puts its string 0 apart from Egan's.
- The two finishes of section 3 on 28-row main paths are 0 apart from a string of Egan's as well.
- Two solvers agree on both chains of section 1.
- Wherever our own search had a verdict for the same case (623 barred pieces), the solver's verdict is the
  same.

## Files (`data/sat_finish/`)

| file | what |
|---|---|
| `two_fold_chains.jsonl` | section 1: one line per main path and solver |
| `mirror_value15_any_finish.jsonl.gz` | section 2: the 882 main paths and the 12 of section 4, one line each |
| `mirror_value15_one_bar.jsonl` | section 2: one line per main path and barred symbol |
| `mirror_value15_42_to_47_rows_any_finish.jsonl.gz` | section 2: the 8,901 main paths of 42 to 47 rows |
| `mirror_value10_pairs.jsonl` | section 3: one line per main path |
| `step_up.jsonl`, `step_up_one_bar.jsonl.gz` | section 5: any finish, and one line per main path and barred symbol |
| `pieces_value10_one_bar.jsonl.gz` | section 6 |
| `egan_24_rows_one_bar.jsonl` | section 8 |

Fields: `route` (the main path), `rows`, `value`, `tool`, `result`, `seconds`, `conflicts`, `cuts`,
`limit_seconds`, `never_hop` (the barred symbol, counted from 1), and for a finish `loops`, `length`, `string`.

The solver needs `pip install python-sat` (MIT licence). Nothing else in the repository depends on it, and the
tests of this write-up that call it are skipped without it. Do not ask PySAT's Kissat for these runs: it stops
the whole program, because it cannot be called again after a limit on conflicts.
