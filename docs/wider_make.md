# Every main path of the wider make: rows of 5 and every three-letter join, no symmetry

Issue [#135](https://github.com/richardms/superperm-search/issues/135) (25 and 26 December 2026, Claude, own container only). Lister `experiments/every_path/allpaths.py` (unchanged), filters `experiments/every_path/wider_new.py` and `experiments/every_path/same_problem.py`, data in `data/wider_make/`, tests in `tests/test_wider_make_data.py`. No string came out.

## In short

- **5,904 to 54 rows: no string.** Every main path of value 20 or more with rows of 6, 5, 4 and 3 and the joins 321, 312, 231, 132, 213 and [4321], up to 54 rows, is dead: 322,100 different main paths that are not of the record's make (those were decided to 58 rows in [every path](every_path.md)).
- **5,905 to 38 rows: no string with a symbol that has no loop.** Of 126,503 new main paths of value 15 (30 to 38 rows) our exact search proves 33,910 dead. All 92,593 others have no finish in which some symbol has no loop, which is the build of every known string of 5,905 ([never hop](never_hop.md)). Comparing the completed unrestricted verdicts in section 3 settles 807 of those, leaving **91,786 undecided by these checks**. Any finish there would need all seven symbols in loops.
- The wider make is the make of the record's own main paths, whose ends use rows of 5 and the joins 312, 132 and 213; only one of the 91 known main paths is of the narrower make. Within 54 rows (5,904) and 38 rows (5,905) these extra rows and joins give nothing.

## 1 What is listed

[Every path](every_path.md) (#109) listed every main path of the record's make (rows of 6, 4 and 3, joins 321 and [4321]) with no symmetry asked for, and its section 3.4 counted the wider make without deciding it. The lister is the same; only its arguments change:

```
python experiments/every_path/allpaths.py 54 20 all3,4321 6543 w20_54_pN.jsonl N 16      # N = 0 .. 15
python experiments/every_path/allpaths.py 38 15 all3,4321 6543 w15_38.jsonl
```

Each main path comes out in both reading directions. `wider_new.py OUT IN...` keeps the smaller text of each mirror pair (and checks that every mirror image is there) and drops the main paths of the record's make, which have no row of 5 and no join other than 321 and [4321].

| list | steps | listed | pass the first test | different | of the record's make | new |
|---|---:|---:|---:|---:|---:|---:|
| value 20 or more, to 54 rows | 25,145,857,001 | 24,934,502 | 711,978 | 356,001 | 33,901 | 322,100 |
| value 15 or more, to 38 rows | 133,260,839 | 673,038 | 302,000 | 151,069 | 24,566 | 126,503 |

The 54-row list took 3.4 hours of one core in 16 parts. Its part up to 50 rows agrees row by row with a separate list to 50 rows made earlier. All 322,100 new main paths have value exactly 20.

## 2 5,904

| rows | listed | pass | new | dead |
|---|---:|---:|---:|---:|
| 40 | 6 | 4 | 0 | |
| 41 | 14 | 6 | 2 | 2 |
| 42 | 46 | 18 | 0 | |
| 43 | 210 | 64 | 27 | 27 |
| 44 | 620 | 136 | 32 | 32 |
| 45 | 1,766 | 340 | 128 | 128 |
| 46 | 6,426 | 1,003 | 331 | 331 |
| 47 | 18,054 | 2,112 | 837 | 837 |
| 48 | 53,239 | 5,207 | 1,928 | 1,928 |
| 49 | 144,280 | 11,770 | 5,058 | 5,058 |
| 50 | 388,827 | 26,381 | 11,001 | 11,001 |
| 51 | 1,000,096 | 50,958 | 22,844 | 22,844 |
| 52 | 2,534,949 | 98,389 | 43,306 | 43,306 |
| 53 | 6,135,436 | 182,588 | 84,393 | 84,393 |
| 54 | 14,650,533 | 333,002 | 152,213 | 152,213 |

Verdicts: our exact search (`settle`, 1,000 steps), then the SAT finisher for 30 seconds (`experiments/long_palindromes/decide.py` order, longest first). To 50 rows 19,271 die in our search and 73 in the SAT finisher; at 51 to 54 rows 302,748 die in our search (median 3 steps, at most 902) and 8 in the SAT finisher. The list grows by a factor of about 2.4 a row, so 58 rows would take about five days of one core.

## 3 5,905

| rows | new | dead in our search | open there | no finish with a symbol that has no loop |
|---|---:|---:|---:|---:|
| 30 | 16 | 0 | 16 | 16 |
| 31 | 16 | 0 | 16 | 16 |
| 32 | 145 | 10 | 135 | 135 |
| 33 | 404 | 49 | 355 | 355 |
| 34 | 1,294 | 133 | 1,161 | 1,161 |
| 35 | 4,216 | 586 | 3,630 | 3,630 |
| 36 | 11,070 | 1,816 | 9,254 | 9,254 |
| 37 | 29,687 | 6,900 | 22,787 | 22,787 |
| 38 | 79,655 | 24,416 | 55,239 | 55,239 |

Our exact search leaves far more open here than in the record's make. Where it does, the SAT finisher with each symbol barred in turn from the loops (`experiments/sat_finish/sat_bars.py`, 20 seconds a case) decides almost every case in a fraction of a second: at 30 to 36 rows 101,908 of the 101,919 cases die within 20 seconds and the other 11 within 18 to 29 seconds. At 37 and 38 rows the 78,026 main paths form 47,214 groups with an identical finish problem (the same 1-cycles on the path and the same usable loops, read in the path's own direction: `same_problem.py`, after Codex's grouping in #137), and one main path of each group was run: all 330,447 cases are dead, median under 0.05 seconds, at most 16 seconds.

### Reusing unrestricted verdicts (Codex, [#137](https://github.com/richardms/superperm-search/pull/137))

The stored `any_finish` field marks 655 of the 92,593 as dead from [#132](near_palindromes.md), leaving 91,938 unmarked. Of the 655, 626 have the same route up to reversal and 29 share a finish problem in the stored direction. The comparison below includes both reading directions and more sources. Each target counts once, under the first matching source.

| Completed unrestricted source through 38 rows | Paths settled | Still undecided |
|---|---:|---:|
| [Near palindromes](near_palindromes.md), including one extra match after reversal | 656 | 91,937 |
| [Palindrome searches](sat_finish_second_pass.md), any finish | 59 | 91,878 |
| [One step up from 5,906](sat_finish_second_pass.md), any finish | 30 | 91,848 |
| Other paths proved dead by the initial search in this list | 62 | 91,786 |

Run `python experiments/every_path/wider_verdicts.py > matches.jsonl` from the repository root. Each of the 807 lines identifies the target, the source file and route, and both aligned readings. This accounts for **152 additional paths** beyond the file markers. The original search data and the table above retain the results of the actual runs.

Reversing a route and renaming symbols preserves existence of an unrestricted finish. At the same start, equal scores, occupied 1-cycles and usable loops give identical whole-loop choices, cover requirements and connectivity constraints. Only a completed negative transfers here. The comparison uses neither a barred-symbol verdict nor a timeout, and it need not find every equivalence.

"No finish with a symbol that has no loop" excludes the build of every known string of 5,905 and implies that no finish leaves a symbol without hops. It does not exclude finishes in which all seven symbols have loops. At 30 to 35 rows the any-finish SAT finisher meets the wall of [issue #79](path_pieces.md) there. At 36 to 38 rows it decided 98 in 100 main paths of the record's make within a minute (mean 3 seconds, [#109](https://github.com/richardms/superperm-search/issues/109)), but here that would be 9,254 main paths of 36 rows and 47,214 groups of 37 and 38, about two days of one core, so it was not run.

## 4 Files and commands

| file | what |
|---|---|
| `counts_value20_to_54_rows.json`, `counts_value15_to_38_rows.json` | the lists by rows and value |
| `verdicts_value20_41_to_54_rows.jsonl.gz` | one line for each of the 322,100 new main paths of 5,904 |
| `verdicts_value15_30_to_38_rows.jsonl.gz` | one line for each of the 126,503 new main paths of 5,905: our search, and for the open ones the barred verdicts |

In the 5,905 file `settle` is our search's result and `steps` its steps; for the main paths it leaves open, `barred` is "all dead" when every symbol barred in turn is dead, `same_problem_as` names the main path whose run stands for this one (an identical finish problem), `barred_by_symmetry` lists the symbols not run because a mirror symmetry of the main path swaps each with one that was run, and `any_finish` records the original 655 same-direction matches to unrestricted negatives in #132.

```
python experiments/every_path/wider_new.py w20_54_new.jsonl w20_54_p*.jsonl
python experiments/long_palindromes/decide.py d20.jsonl 1 1000 30 w20_54_new.jsonl     # our search, then SAT
python experiments/every_path/same_problem.py open_37_38.jsonl reps.jsonl map.jsonl
python experiments/sat_finish/sat_bars.py reps.jsonl bars.jsonl 20 1                  # each symbol barred
```

`tests/test_wider_make_data.py` (8 tests) lists the wider make afresh to 46 rows of value 20 and 34 rows of value 15 and compares the counts, checks the files and their tables, the verdicts taken over from #132, that a shared finish problem is the same problem, that symmetry skips only the mirror twin, and decides a few cases again. The runs were in my own container, alongside other runs.
