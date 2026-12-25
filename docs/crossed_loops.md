# Loops crossed three times: finishes that are no trees

Issue [#117](https://github.com/richardms/superperm-search/issues/117). Tools in `experiments/crossed_loops/`, data in `data/crossed_loops/`, tests in `tests/test_crossed_loops.py`. State: 11:07 UTC on 25 December 2026.

Every string we have stored is a tree: a main path, and whole 2-cycles (loops) that each hang on one 1-cycle of what is there already. The [chains in place of loops](chain_parts.md) are still trees, with larger parts. This note is about the first structures that are not: a whole 2-cycle that meets the rest in three of its 1-cycles.

## In short

- **The structure is real.** At n = 6 a main path of two rows, one loop crossed three times and 27 ordinary loops give a valid superpermutation of 875 letters (the shortest is 872). 979 of the 5,618 main paths of value 2 with at most 12 rows have such a string (section 2).
- **It costs 12.** A loop crossed three times brings three new 1-cycles for three breaks, where three ordinary loops bring fifteen. The total is T = K − 12, so the main path needs value 22 for a string of 5,906, 27 for 5,905 and 32 for 5,904 (section 1).
- **The walk must meet the three 1-cycles in the order of the loop.** In the other order the walk falls into three closed walks. Most 2-cycles with three 1-cycles on a main path have the wrong order: 150 of the 164 on the 58-row palindrome that is the middle of every known main path of 5,905, all 44 on the shortest palindrome of value 12.
- **No seven-symbol finish found in these runs.** Full lists of the record's make: value 32 to 80 rows, value 27 to 72 rows, value 22 to 50 rows. No case passes: every one fails the first test or is proved dead (section 3). Section 3 also covers the wider form, mirror-symmetric finishes and paths one change away from the record. At 5,908 the short-path run leaves 162 cases open.
- **n = 6 says the same.** There the crossed loop takes 10, and 874 letters would need a main path of value 6: none of the 228 with at most 23 rows has a finish. 873 and 872 would need value 10 and 14, and the largest value for the rows and joins tested in section 2 is 8.

## 1 The accounting

A string walks every 1-cycle in one or more visits. Write b for the number of *breaks* (a 1-cycle walked in k visits adds k − 1), and count the steps of three and of four letters. Then for every string that uses no longer step

    length = n! + (n − 1)! + n − 2 + b + (steps of three letters) + 2 × (steps of four letters),

which at n = 7 is 5,764 + b + R + j4, with R the rows of the main path and of any chains and j4 the joins of four letters. In the units of the other notes, T = 720 − 5 (b + R + j4) and the length is 5,908 − T / 5. A tree of a main path of value K and loops has T = K: every loop brings five new 1-cycles for one break.

Now add a piece that meets what is there already in k 1-cycles:

| piece | meets | brings | breaks | change of T |
|---|---|---|---|---|
| ordinary loop | 1 | 5 1-cycles | 1 | 0 |
| loop that ties a floating chain | 2 (one on each side) | 4 | 2 | −6 |
| **loop crossed three times** | 3 | 3 | 3 | **−12** |
| loop crossed five times | 5 | 1 | 5 | −24 |
| closed chain of value V, floating | 0 | all its 1-cycles | 0 | V |
| closed chain of value V, touching | 1 | all but one | 1 | V − 6 |
| closed chain of value V that shares three 1-cycles | 3 | all but three | 3 | V − 18 |

(The floating chain and the loop that ties it together give V − 6, as in the chain note.) A piece that meets the structure k times ties k points of the walk together, and the result is one walk only for some k and some orders:

- **Twice on one walk** never works: the walk falls into two closed walks. Twice is right when the two 1-cycles lie on two separate walks, which is how a floating chain is tied on.
- **Three times on one walk** works when the walk meets the three 1-cycles in the same order as the loop walks them, and gives three closed walks in the other order. `crossed.crossing_loops` checks it by walking; `tests/test_crossed_loops.py` checks the walk against this rule on four main paths (218 loops).
- In general every piece beyond a tree takes two more meetings, 12 in T.

So with one loop crossed three times T = K − 12, and the number of 1-cycles fits only when K is 2 above a multiple of 5: K = 12 is the 5,908 level, 17 the 5,907 level, 22 the 5,906 level, 27 the 5,905 level, 32 the 5,904 level.

Two refinements:

- **Mirror pairs.** The mirror map of a palindrome keeps no 1-cycle in place, and a crossed loop brings three, so no crossed loop is its own mirror image. On a palindrome they come in pairs: T = K − 24, and K must be 4 above a multiple of 5.
- **The wider form.** The three 1-cycles that the loop does not bring need not be on the main path. Ordinary loops may bring them. The finish problem is then the ordinary one with the three new 1-cycles on the structure, and a cover that the solver finds has to be walked to see whether it is one walk.

## 2 n = 6: the structure exists

At n = 6 a 2-cycle has five 1-cycles, a loop brings four, and a tree of value T has 872 + (4 − T) / 4 letters. A loop crossed three times brings two 1-cycles for three breaks and takes 10: T = K − 10. `cross_small.py` lists every main path of one value (rows of 5, 4 and 3, every join of three and four letters) and tries every loop that crosses it three times.

| value of the main path | letters | main paths | 2-cycles with three 1-cycles on the path | not one walk | fail the first test | dead | work |
|---|---|---|---|---|---|---|---|
| 2, to 4 rows | 875 | 10 | 56 | 40 | | | 16, on 7 main paths |
| 2, to 12 rows | 875 | 5,618 | 125,702 | 107,004 | 9,970 | 6,730 | 1,998, on 979 main paths |
| 6, to 23 rows | 874 | 228 | 5,422 | 4,880 | 540 | 2 | 0 |
| 10 | 873 | none exists | | | | | |
| 14 | 872 | none exists | | | | | |

The smallest example is the main path `55` (two rows of five 1-cycles), one loop crossed three times and 27 ordinary loops: 875 letters. The seven strings on main paths of up to four rows are in `data/crossed_loops/strings_n6.jsonl`. They pass the evaluator, and read without the tools that built them they are no main path with loops: counted in the string itself there are 30 breaks for 28 whole 2-cycles (every ordinary loop one, the crossed loop three), the length is the formula of section 1, and `read_back.py` does not find the excursions of four 1-cycles that a tree of loops has.

The limit at n = 6 is the main path. The largest value of any main path there is 8 (one main path, `5553553555[4321]5553553555`, 20 rows); there is none of value 9 with up to 27 rows, and it cannot have more rows. Values 5 and 6 need 7 and 10 rows. So a crossed loop cannot give 873 or 872 at n = 6, whatever the finish, and at 874 the 228 main paths of value 6 with up to 23 rows all fail (a main path of value 6 can have up to 28 rows; 24 to 28 are not listed).

## 3 n = 7: nothing

All lists are of the record's make (rows of 6, 4 and 3, joins 321 and [4321]), from `cross_lister.py`: every main path of the value, kept when a crossed loop could complete it, that is when at most three 1-cycles off the path are stranded (they lie in no 2-cycle that could be an ordinary loop) and one 2-cycle with exactly three 1-cycles on the path holds them all (for the wider form: at most three). Main paths are listed in both reading directions.

| value | level | rows up to | main paths | with no stranded 1-cycle / with one to three | kept | crossing loops in one walk | fail the first test | dead | work |
|---|---|---|---|---|---|---|---|---|---|
| 32 | 5,904 | 80 | 3,428 | 0 / 0 | 0 | | | | |
| 27 | 5,905 | 72 | 791,998 | 2 / 224 | 18 | 328 | 304 | 24 | 0 |
| 22 | 5,906 | 50 | 1,373 | 107 / 522 | 267 | 2,510 | 1,652 | 858 | 0 |
| 12 | 5,908 | 24 | 117 | 111 / 6 | 115 | 170 | 6 | 2 | 0; 162 open |

Of the 164 value-12 cases passing the first test, two fail after one and two search steps. The other 162 remain open. The archive records the initial search stopping at 200,001 steps for each. The reported retries with 2e7 steps and 40 seconds of the SAT finisher did not decide those cases either. See [short main paths](path_pieces.md).

The wider form (`crossed.py wider`), one case for every 2-cycle with at most three 1-cycles on the path and every choice of its three new 1-cycles that holds the stranded ones:

| value | rows up to | main paths kept | cases | fail the first test | dead | covers found |
|---|---|---|---|---|---|---|
| 27 | 72 | 26 | 6,610 | 3,112 | 3,498 | 0 |
| 22 | 50 | 325 | 655,966 | 121,972 | 533,994 | 0 |

Mirror pairs of crossed loops on palindromes, finished in mirror pairs (`cross_pairs.py`): the 685 palindromes of value 14 and 19 with 26 to 45 rows that have a pair (651 of value 14, the 5,910 level, and 34 of value 19, the 5,909 level). 3,296 pairs in one walk; 2,828 fail the first test and 468 have no mirror-symmetric finish. The archive retains the original run key ending in `to_44_rows`, but one of the 468 verdicts has 45 rows (value 19, loops 267 and 702). These results apply only to finishes in mirror pairs.

Near the record: the main paths one change away from the 91 known main paths of 5,905 ([chain note](chain_parts.md), section 3.11), at the two values that fit.

| value | level | main paths | crossing loops in one walk | fail the first test | dead | wider form |
|---|---|---|---|---|---|---|
| 17 | 5,907 | 130 | 2,880 | 2,880 | | no case: every main path strands more than three 1-cycles |
| 12 | 5,908 | 182 | 4,183 | 3,934 | 249 | 49,209 cases: 11,391 fail the first test, 37,818 dead |

## 4 Reading of the results

- **The price is too high for what the piece repairs.** A crossed loop takes 12, so the main path needs a value of 22 or more. Such main paths are long and close to the largest value their length allows, and there the first test is what fails: of 791,998 main paths of value 27 only 226 strand at most three 1-cycles, and a crossed loop can bring at most three. Of the 3,428 of value 32 none does.
- **The order rule removes most of the rest.** A 2-cycle that has three 1-cycles on a main path usually meets them against the direction of the walk.
- **n = 6 agrees.** The structure exists there, three letters above the shortest string, and the 874-letter test leaves rows 24 to 28 unchecked.
- What is not excluded: two or more crossed loops, a closed chain that shares three 1-cycles (V − 18, which gains for the chains of value 24 and 32 of the larger catalogue), and the 162 unresolved short-path cases.

## 5 Tools

| tool | what it does |
|---|---|
| `crossed.py strict IN OUT CAP SAT_SECONDS` | every loop that crosses a main path three times in one walk, then the ordinary finish (first test, search, SAT finisher); `crossing_loops`, `problem`, `strict` for any n |
| `crossed.py wider IN OUT CAP SAT_SECONDS` | the wider form: `wider_cases`, `wider_problem`, `wider` |
| `cross_lister.py MMAX VMIN JOINS ROWS OUT [PART NPARTS] [wider]` | every main path of the fitting values that a crossed loop could complete (compiled; the search of `experiments/every_path/allpaths.py`) |
| `cross_pairs.py IN OUT CAP SEEDS BARS` | a mirror pair of crossed loops on palindromes, with the mirror-pair search |
| `cross_small.py N K MMAX [wide\|record]` | every main path of value K at small n and its crossed loops; strings are checked by the evaluator |

## 6 Data

- `counts.json`: every run with its counts (`listing`: the main paths of the value, those kept, by stranded 1-cycles; `results`: the outcomes).
- `verdicts.jsonl.gz`: one line a case for the strict runs and the pairs, one line a main path (with its counts) for the wider runs; 11,244 lines, each with its `run`.
- `strings_n6.jsonl`: the seven strings of 875 letters at n = 6 on main paths of up to four rows, with the crossed loop and the loops.

## 7 Not done

- A closed chain that shares three 1-cycles with the main path, and two or more crossed loops.
- Loops crossed five times (T = K − 24).
- Main paths of value 22 with more than 50 rows, of value 27 with more than 72, of value 32 with more than 80; other makes (rows of 5, other joins).
- At n = 6 the main paths of value 6 with 24 to 28 rows.
- A seven-symbol example at any length. The 162 open cases above remain candidates.
