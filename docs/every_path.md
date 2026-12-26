# Every main path of the record's make, with no symmetry asked for

Issue [#109](https://github.com/richardms/superperm-search/issues/109). Tools in `experiments/every_path/`, data in `data/every_path/`, tests in `tests/test_every_path.py`.

The lists of [long palindromes](long_palindromes.md), [closed chains with a turn](long_rings.md) and [repeated units](powers.md) reach 74 or 75 rows by imposing symmetry or repetition. This note assumes none. It lists every main path of the record's make (rows of 6, 4 and 3 consecutive 1-cycles, joins 321 and [4321]) as far as a full list is practical, and reports which main paths were tested.

## In short

- **A full list is practical where main paths of high value are rare.** The shortest main path of value 15 has 27 rows, the shortest of value 20 has 40. Up to 40 rows there are 603,328 main paths of value 15 or more, up to 58 rows 49,138,234 of value 20 or more (both reading directions counted).
- **No whole-2-cycle finish giving 5,904 letters on a listed path through 58 rows.** 164,070 different main paths of value 20 or 25 pass the first test; the exact finishers prove every one dead, 97 in 100 within ten steps. For this make it is a second count, with separate programs, of a part of a published result (section 4).
- **Value 15, 38 to 40 rows remains open.** Of 92,617 representatives of value 15, this run ruled out 92,433 and timed out on 184. Three timeouts have earlier negative verdicts (section 3.2). At 34 to 37 rows the run tried 954 of 11,735 representatives, ruling out 810 and leaving 144 open.
- **Value 15, 27 to 33 rows stays open for the general finish:** 438 main paths pass the first test. At least ten already have unrestricted negative verdicts (section 3.3). Of the 438, 435 have no finish in which one symbol never hops, which is the build of every known string of 5,905.
- **Later passes (section 7).** Of the 11,547 main paths of value 15 that this run left open or untried, 9,681 are now dead for any finish (verdicts of other runs of this repository and longer SAT runs) and none works. Of the 1,866 still open, 1,863 have no finish in which some symbol has no loop and 1,799 none in which some symbol has at most one loop. [The wall](wall.md) (#151) later proved 1,208 of the 1,866 dead; 658 stay undecided and none works.
- **A wider make gains nothing in value.** With every join of three letters and rows of 5 allowed as well, the largest value for a given number of rows is the same at every length tried (to 48 rows); only the number of main paths grows.

## 1 What is listed

A main path starts at a fixed permutation and is a row, a join, a row, and so on. A row is 6, 4 or 3 consecutive 1-cycles of one 2-cycle; a join is 321 (three letters, free) or [4321] (four letters). No 1-cycle may be met twice. The value is the number of 1-cycles less 5 for every row and 5 more for every [4321]. A main path of value 15 whose other 1-cycles can be brought in by whole 2-cycles gives a string of 5,905 letters; value 20 gives 5,904.

Nothing else is asked. In particular the main path need not be its own mirror image, so the list contains both reading directions. A palindrome occurs once. For two distinct mirror texts, `canon.py` keeps the smaller one.

## 2 The lister and its bound

`allpaths.py` grows the main path row by row, depth first, in compiled code. The only cut is by value:

> A main path of m more rows adds at most g(m) to the value, where g(m) is the largest value of any main path of this make with m rows or fewer.

Proof: the rows after a join are a main path of their own, with the same rows and joins, and the join in front of them costs 0 or 5. So a branch is left as soon as its value plus g(rows left) is below the value asked for.

g itself comes from the same search: g(k) is the largest v for which a main path of at most k rows and value v exists, and g(a + b) ≤ g(a) + g(b) gives the first guess. The numbers, for the record's make:

| rows | 5 | 9 | 13 | 16 | 20 | 24 | 27 | 30 | 31 | 34 | 38 | 40 | 43 | 46 | 49 | 51 | 54 | 56 | 59 | 62 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| largest value | 5 | 7 | 9 | 10 | 12 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 |

(The table gives the fewest rows for each value from 15 up, and a few values below; the whole table to 58 rows is the field `gain` of the counts file.) The known main paths of 5,905 have 62 to 74 rows for value 15, so they are far from the densest main paths of this make: main paths of value 28 exist with 62 rows.

The first test is applied to every listed main path: every 1-cycle off the main path must lie in a whole 2-cycle that has at most one 1-cycle on the main path. The lists count only values divisible by 5, as required for a whole-2-cycle finish. Only main paths that pass are written by default.

Checks (`tests/test_every_path.py`): the list equals a plain enumeration with `superperm.routes.lay` for short main paths, in this make and in a wider one; the parts of a split run make the whole; the bound is met and never passed; through 36 rows the 34 passing palindromes match the first list of issue #102 after removing its seven passes with a central row of 2. At value 20 or more through 58 rows all 19 passing palindromes match.

## 3 Results

### 3.1 Value 20 or more, up to 58 rows

The list took 9,018,702,093 steps of the search (16 parts, 44 minutes of one core in all). It holds 49,138,234 main paths: 49,137,031 of value 20 and 1,203 of value 25. 328,121 pass the first test. They are 164,070 different main paths, 19 of them palindromes.

| rows | listed | pass the first test | different |
|---|---|---|---|
| 40 | 6 | 4 | 2 |
| 41 | 6 | 2 | 1 |
| 42 | 36 | 18 | 9 |
| 43 | 136 | 10 | 5 |
| 44 | 358 | 72 | 36 |
| 45 | 914 | 84 | 42 |
| 46 | 2,640 | 341 | 171 |
| 47 | 5,702 | 438 | 219 |
| 48 | 16,398 | 1,353 | 678 |
| 49 | 31,832 | 1,654 | 827 |
| 50 | 86,026 | 4,385 | 2,193 |
| 51 | 164,654 | 5,270 | 2,635 |
| 52 | 395,642 | 11,781 | 5,892 |
| 53 | 754,306 | 13,802 | 6,901 |
| 54 | 1,678,090 | 28,578 | 14,290 |
| 55 | 3,165,464 | 32,852 | 16,426 |
| 56 | 6,590,883 | 57,756 | 28,881 |
| 57 | 12,176,546 | 66,404 | 33,202 |
| 58 | 24,068,595 | 103,317 | 51,660 |

**Every one of the 164,070 is dead.** `settle` proves 164,029 dead within 1,000 steps (half of them within 3 steps, 97 in 100 within 10, the most 987); the SAT finisher proves the other 41 dead. One main path of value 25 passes the first test (57 rows); it is dead as well.

The share that passes the first test falls from two in three at 40 rows to 8% at 48 rows, 3% at 52 and 0.4% at 58.

### 3.2 Value 15 or more, up to 40 rows

26,878,188 steps, 603,328 main paths listed, 209,448 pass the first test: 104,792 different main paths, 136 of them palindromes. At 40 rows, six listed texts have value 20. Four pass and form two mirror pairs, both already ruled out in section 3.1. Thus value 15 alone accounts for 603,322 listed texts, 209,444 passes and 104,790 representatives.

| rows | listed | pass the first test | different | verdicts |
|---|---|---|---|---|
| 27 | 5 | 5 | 3 | see 3.3 |
| 28 | 0 | 0 | 0 | |
| 29 | 21 | 21 | 11 | see 3.3 |
| 30 | 32 | 20 | 10 | see 3.3 |
| 31 | 116 | 94 | 49 | see 3.3 |
| 32 | 333 | 184 | 93 | see 3.3 |
| 33 | 794 | 537 | 272 | see 3.3 |
| 34 | 2,212 | 1,160 | 580 | 459 dead, 121 open (60 s) |
| 35 | 5,228 | 2,955 | 1,484 | 374 tried: 351 dead, 23 open (60 s) |
| 36 | 12,395 | 5,608 | 2,807 | not tried |
| 37 | 30,091 | 13,702 | 6,864 | not tried |
| 38 | 65,906 | 24,774 | 12,393 | 12,306 dead, 87 open (30 s) |
| 39 | 155,162 | 57,001 | 28,518 | 28,467 dead, 51 open (30 s) |
| 40 | 331,033 | 103,387 | 51,708 | 51,662 dead, 46 open (30 s) |

Verdicts: `settle` with 1,000 steps, then the SAT finisher with the time limit in brackets. **This run ruled out 93,245 representatives across both values** (43,956 by `settle`, 49,289 by the SAT finisher), **328 were tried and are open, 11,219 were not tried.** At 38 to 40 rows a main path takes a fifth to one second of one core and 2 in 1,000 stay open; the machine was shared with other runs, so the 30 seconds were often less. At 34 and 35 rows a proof takes about 10 seconds and 144 of 954 stay open at 60 seconds, which is the wall of [issue #79](path_pieces.md) from above; the 36- and 37-row main paths (9,671) would take about 40 hours of one core and were left. `data/every_path/verdicts_value15_to_40_rows.jsonl.gz` has a line for every main path (`tool` is `none` where it was not tried).

For value 15 alone the run ruled out 93,243 paths. Compare the 11,547 other paths by route up to reversal against the unrestricted whole-loop verdicts for [palindromes](long_palindromes.md) and [powers](powers.md). **54 already have negative verdicts** (50 untried here and four timeouts, one at 35 rows and three at 38). This leaves 11,493 without a decision in these lists, including 181 at 38 to 40 rows. These are overlaps with earlier work. The table and archived verdicts above describe this run alone.

### 3.3 The shortest ones with one symbol barred

The 438 representatives of 27 to 33 rows include at least ten already ruled out for any whole-2-cycle finish. Five occur in the first list of [#102](long_palindromes.md) and six in the higher powers of [#105](powers.md), with one in both (compare texts up to reversal). The general search remains incomplete. The separate test below bars one symbol from hopping, as in every known string of 5,905 ([issue #72](never_hop.md)). It allows 20 seconds per case.

After a second pass with 400 seconds for the cases the first left open, 3,035 of the 3,038 cases are dead. **435 of the 438 main paths have no finish in which a symbol never hops.** Three cases stay open: `666466646664664666466646666` with symbol 4 barred, `666646664664666466466646666` with symbol 3 and `66664666466466644666466646666` with symbol 3 (27, 27 and 29 rows). The verdicts are in `data/every_path/verdicts_value15_27_to_33_rows_one_symbol_barred.jsonl.gz`.

### 3.4 A wider make

Rows of 6, 5, 4 and 3 and the joins 321, 312, 231, 132, 213 and [4321], counted only (both reading directions):

| | record's make: listed | pass | wider make: listed | pass |
|---|---|---|---|---|
| value 15 or more, up to 32 rows | 507 | 324 | 962 | 677 |
| up to 36 rows | 21,136 | 10,584 | 84,000 | 44,885 |
| up to 38 rows | | | 673,038 | 302,000 |
| value 20 or more, up to 44 rows | 542 | 106 | 896 | 228 |
| up to 48 rows | 26,196 | 2,322 | 80,381 | 8,890 |

The largest value for every number of rows up to 48 is the same in both makes (the table of section 2). The wider list grows by about 3 for every row, the record's make by about 2.3 (value 15) and 2.0 (value 20). Issue #109 counted the wider lists without running the finishers on them.

**Palindrome coverage for [#135](https://github.com/richardms/superperm-search/issues/135).** The [#102 lists](long_palindromes.md) cover only part of this family. Section 3.2 confines extra three-letter joins to end parts of at most 12 rows per half. Section 9 allows rows of 5 throughout with joins 321 and [4321] only. A palindrome can therefore pass here and have no earlier verdict in those lists.

| value | row limit | pass, both directions | mirror representatives | palindromes | dead in #102 | open in #102 | absent from #102 |
|---|---|---|---|---|---|---|---|
| 15 | 36 | 44,885 | 22,470 | 55 | 24 | 12 | 19 |
| 15 | 38 | 302,000 | 151,069 | 138 | 79 | 13 | 46 |
| 20 | 50 | 47,041 | 23,527 | 13 | 6 | 0 | 7 |

Run `python allpaths.py LIMIT VALUE all3,4321 6543 paths.jsonl` then `python canon.py kept.jsonl paths.jsonl` in `experiments/every_path`. For each line with `palindrome` true, look up its `route` in the union of `verdicts_pure.jsonl.gz`, `verdicts_ends.jsonl.gz` and `verdicts_rows_of_5.jsonl.gz` under `data/long_palindromes`. The limits are cumulative. Only matching dead verdicts establish exclusions from these archives.

### 3.5 Two sharper cuts that do not pay

- **A stranded 1-cycle.** A 1-cycle off the main path whose 2-cycles all hold two or more 1-cycles of the main path must be met by the main path later, so a branch that cannot reach it any more can be left. The cut is sound and gave the same lists at 44, 48 and 52 rows. It halves the steps and costs about five times more for each step.
- **A bound that looks at the last rows.** g(m) for main paths that start after a given last 7 rows is only about half a unit of value tighter on average.

## 4 What this says

- **5,904.** The published direct search that our notes record found no string of 5,904 on any main path of up to 64 rows; it was done with one program. For the record's make the list here repeats that up to 58 rows with programs of our own, and agrees. Each row more doubles the work: 64 rows would take about 50 hours of one core, 66 rows about 200.
- **Long main paths of high value are easy to refute.** Fewer and fewer pass the first test, and what passes dies within a few steps of the exact finisher. The limit of a full list is the size of the list, not the finishers.
- **5,905.** No finish was found in the completed cases. The unfinished verdicts in section 3.2 and the restricted test in section 3.3 do not exclude a second family.
- **Comparison with other lists.** The row and join limits apply to the entire path. For example, the two 58-row value-20 squares with a [312] connector in [#105](powers.md) are outside this search.

## 5 Limits

- One make: rows of 6, 4 and 3, joins 321 and [4321]. No rows of 5, 2 or 1 and no other joins. Most of the known main paths of 5,905 have an end part with another three-letter join or a row of 5 ([long palindromes](long_palindromes.md), section 3.2); only their middle and the plain ends are of this make.
- Value 20 to 58 rows and value 15 to 40 rows. The known main paths of 5,905 have 62 to 74 rows. A full list of value 15 grows by about 2.3 for every row, so at 62 rows it would take about a hundred million times the work of the 40-row list, and its main paths would have to be decided one by one.
- The one-symbol test at 27 to 33 rows is incomplete. Its negative verdicts alone do not rule out finishes in which all seven symbols hop.
- "Dead" is a proof that no set of whole 2-cycles finishes the main path. Finishes of other kinds (a closed chain of rows hung on the main path) are not covered.

## 6 Files and commands

- `experiments/every_path/allpaths.py MMAX VMIN JOINS ROWS OUT.jsonl [PART NPARTS] [all]`: the list (main paths that pass the first test; `all` writes every listed one) and `OUT.jsonl.counts.json`. JOINS as in `experiments/powers/powers.py` (`321,4321`, `all3`, `all4`).
- `experiments/every_path/canon.py OUT.jsonl PART.jsonl ...`: one main path of each mirror pair.
- `experiments/long_palindromes/decide.py OUT.jsonl PROCS CAP SAT_SECONDS IN.jsonl`: the verdicts (`settle`, then the SAT finisher, which needs PySAT).
- `experiments/every_path/collect.py NAME data/every_path DECIDED[,MORE] KEPT.jsonl COUNTS.json ...`: the data files.
- `data/every_path/counts_value20_to_58_rows.json` and `verdicts_value20_to_58_rows.jsonl.gz`: the list of section 3.1, one line for every different main path that passes the first test.

```
python experiments/every_path/allpaths.py 58 20 321,4321 643 v20_p0.jsonl 0 16      # and parts 1 to 15
python experiments/every_path/canon.py v20.jsonl v20_p*.jsonl
python experiments/long_palindromes/decide.py v20_decided.jsonl 4 1000 30 v20.jsonl
python experiments/every_path/collect.py value20_to_58_rows data/every_path v20_decided.jsonl v20.jsonl v20_p*.jsonl.counts.json
```

## 7 Later passes on the value-15 list (25 and 26 December)

Section 3.2 left 11,547 main paths of value 15 (27 to 40 rows) without a verdict here: open after the SAT finisher, or not tried. Some have verdicts in other runs of this repository: as palindromes ([#102](long_palindromes.md)), units walked several times ([#103, #105](powers.md)), closed chains of rows cut open ([#112](chain_parts.md), section 3.16; Codex found the same link in pull request #125) and the direct search one step up from 5,906 of [#75](carry_finish.md) (Codex, #125). `experiments/every_path/state15.py` compares all of them by text, a main path and its mirror image as one, and adds later passes of the SAT finisher. Only verdicts for any finish with whole 2-cycles count there.

The later passes, on my container only:

- **36 and 37 rows, any finish, 60 seconds** (never tried in section 3.2): 9,613 main paths, 9,430 dead, 183 open.
- **35 rows, any finish, 60 seconds:** stopped after 16, of which 15 stayed open. This is the wall of [#79](path_pieces.md).
- **38 to 40 rows, any finish, 300 seconds** on the 181 left open at 30 seconds (the other 3 of the 184 had verdicts elsewhere): 162 dead, 19 open.
- **One symbol barred from the loops** (`experiments/sat_finish/sat_bars.py`, 20 seconds a case; for a main path with a mirror symmetry one symbol of each pair that it swaps) on the 11,109 main paths of 34 to 40 rows that were open at the time: 77,679 cases, 77,678 dead. The open case is `6664666466646666[4321]6666364666466646666` with symbol 1. With section 3.3 every main path of 27 to 40 rows is covered.
- **At most one loop of a symbol** ([loop counts](loop_counts.md), `experiments/sat_finish/sat_few.py`, 30 seconds a case) on the 1,866 main paths still open for any finish: 13,062 cases, 12,961 dead; 1,799 main paths dead for every symbol.

| rows | main paths | dead for any finish | open | of the open: no finish with a symbol that has no loop | no finish with a symbol of at most one loop |
|---|---:|---:|---:|---:|---:|
| 27 | 3 | 0 | 3 | 2 | 0 |
| 29 | 11 | 0 | 11 | 10 | 7 |
| 30 | 10 | 0 | 10 | 10 | 4 |
| 31 | 49 | 1 | 48 | 48 | 34 |
| 32 | 93 | 7 | 86 | 86 | 79 |
| 33 | 272 | 8 | 264 | 264 | 247 |
| 34 | 121 | 0 | 121 | 121 | 114 |
| 35 | 1,133 | 12 | 1,121 | 1,120 | 1,116 |
| 36 | 2,807 | 2,695 | 112 | 112 | 111 |
| 37 | 6,864 | 6,793 | 71 | 71 | 71 |
| 38 | 87 | 75 | 12 | 12 | 10 |
| 39 | 51 | 48 | 3 | 3 | 2 |
| 40 | 46 | 42 | 4 | 4 | 4 |
| all | 11,547 | 9,681 | 1,866 | 1,863 | 1,799 |

"No finish with a symbol that has no loop" is the bar of section 3.3. It implies that no finish leaves a symbol without hops, the build of every known string of 5,905 ([never hop](never_hop.md)), but a symbol can also hop on the main path itself, so the bar says more than that (Codex, #139). "At most one loop" allows one loop of the symbol on top of the hops of the main path.

So of the 11,547 main paths, 9,681 are dead for any finish and none works. Of the 1,866 that stay open, 1,863 have no finish in which some symbol has no loop and 1,799 have none in which some symbol has one loop or none: a string on one of those would need every symbol in at least two loops. The three main paths open even with a symbol barred are `666466646664664666466646666` (27 rows), `66664666466466644666466646666` (29 rows) and `6664666466646666[4321]6666364666466646666` (35 rows). A fourth, the palindrome `666646664664666466466646666` (27 rows), is open with symbol 3 barred in the 20-second pass but was proved dead that way in 52 minutes in #70 (`data/sat_finish/mirror_value15_one_bar.jsonl`; Codex pointed this out in #125). Every decided main path is in `data/every_path/state_value15_27_to_40_rows.jsonl.gz` (its result and the sources that decide it, and for the open ones the fields `barred` and `at_most_one_loop`), the totals in `state_value15_27_to_40_rows.json`, the three later passes in `sat_passes_value15_35_to_40_rows.jsonl.gz`, the barred cases of 34 to 40 rows in `verdicts_value15_34_to_40_rows_one_symbol_barred.jsonl.gz` and the cases of at most one loop in `data/loop_counts/at_most_k_loops.jsonl.gz`.

Later, [the wall](wall.md) (#151) estimated the size of each of these 1,866 searches and proved 1,208 of them dead (our exact search with 100,000 steps, Codex's runs in other search orders, and the SAT finisher for 60 seconds in the order of the estimate); 658 stay undecided, and none works.

```
python experiments/long_palindromes/decide.py pass.jsonl 1 1000 60 OPEN_36_37.jsonl        # 300 for 38 to 40 rows
python experiments/sat_finish/sat_bars.py OPEN.jsonl BARRED.jsonl 20 1
python experiments/sat_finish/sat_few.py OPEN.jsonl FEW.jsonl 1 30 1
python experiments/every_path/state15.py state.jsonl.gz state.json data/every_path/sat_passes_value15_35_to_40_rows.jsonl.gz \
    bars=data/every_path/verdicts_value15_27_to_33_rows_one_symbol_barred.jsonl.gz \
    bars=data/every_path/verdicts_value15_34_to_40_rows_one_symbol_barred.jsonl.gz \
    bars=data/sat_finish/mirror_value15_one_bar.jsonl few=data/loop_counts/at_most_k_loops.jsonl.gz
```
