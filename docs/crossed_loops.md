# Loops crossed three times: finishes that are no trees

Issue [#117](https://github.com/richardms/superperm-search/issues/117). Tools in `experiments/crossed_loops/`, data in `data/crossed_loops/`, tests in `tests/test_crossed_loops.py`. State: 12:19 UTC on 25 December 2026.

Every string we have stored is a tree: a main path, and whole 2-cycles (loops) that each hang on one 1-cycle of what is there already. The [chains in place of loops](chain_parts.md) are still trees, with larger parts. This note is about the first structures that are not: a whole 2-cycle that meets the rest in three of its 1-cycles.

## In short

- **The structure is real.** At n = 6 a main path of two rows, one loop crossed three times and 27 ordinary loops give a valid superpermutation of 875 letters (the shortest is 872). 979 of the 5,618 main paths of value 2 with at most 12 rows have such a string (section 2).
- **It costs 12.** A loop crossed three times brings three new 1-cycles for three breaks, where three ordinary loops bring fifteen. The total is T = K − 12, so the main path needs value 22 for a string of 5,906, 27 for 5,905 and 32 for 5,904 (section 1).
- **The walk must meet the three 1-cycles in the order of the loop.** In the other order the walk falls into three closed walks. Most 2-cycles with three 1-cycles on a main path have the wrong order: 150 of the 164 on the 58-row palindrome that is the middle of every known main path of 5,905, all 44 on the shortest palindrome of value 12.
- **Two interleaved loops are the other structure of the same price.** Two loops that each meet the main path in two 1-cycles and leave it alternately (found by Codex, pull request [#119](https://github.com/richardms/superperm-search/pull/119)) are one walk, where either alone gives two. Together they take the same 12 and bring eight new 1-cycles where a crossed loop brings three. At n = 6 they give 875 letters on 1,505 of the 5,618 main paths (section 2).
- **The first string at n = 7 that is no tree: 5,908 letters.** The palindrome `66663664666466466646636666` (26 rows, value 12), a loop that meets it twice and the mirror image of that loop as an interleaved pair, and 114 ordinary loops in mirror pairs. It is in `data/crossed_loops/strings_n7.jsonl` (section 3). It stays the only one: of the 102 cases of its kind that a short search left open, longer searches refute 56 and leave 45 open.
- **Nothing at 5,907 with a loop and its mirror image.** All 33,314 palindromes of value 17 with up to 61 rows, also in the wider form, where the loop of the pair may meet ordinary loops: 4,326,671 cases, every one fails the first test or has no mirror-symmetric finish (section 3).
- **Nothing at 5,906, 5,905 or 5,904.** Full lists of the record's make: value 32 to 80 rows, value 27 to 72 rows, value 22 to 50 rows. No case passes: every one fails the first test or is proved dead (section 3). The same for two interleaved loops (94,641 pairs at the 5,906 level, 1,304 at the 5,905 level, and no main path of the 5,904 level strands few enough 1-cycles), in the wider form, where the crossed loop may cross ordinary loops too, for mirror pairs of crossed loops on palindromes, and on the main paths one change away from the record's at the 5,907 and 5,908 levels. At the 5,908 level the run on short main paths leaves 162 cases open.
- **n = 6 says the same.** There the crossed loop takes 10, and 874 letters need a main path of value 6. One of the 228 with at most 23 rows has a finish, in the wider form only: the 10-row main path `5553553555` with a crossed loop that has no 1-cycle on the main path. 873 and 872 would need value 10 and 14, and the largest value with the rows and joins of section 2 is 8.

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
| two loops that each meet twice, interleaved | 2 + 2 | 8 | 4 | −12 |
| loop crossed five times | 5 | 1 | 5 | −24 |
| closed chain of value V, floating | 0 | all its 1-cycles | 0 | V |
| closed chain of value V, touching | 1 | all but one | 1 | V − 6 |
| closed chain of value V that shares three 1-cycles | 3 | all but three | 3 | V − 18 |

(The floating chain and the loop that ties it together give V − 6, as in the chain note.) A piece that meets the structure k times ties k points of the walk together, and the result is one walk only for some k and some orders:

- **Twice on one walk** never works for one piece alone: the walk falls into two closed walks. Twice is right when the two 1-cycles lie on two separate walks, which is how a floating chain is tied on.
- **Two loops that each meet the walk twice** are one walk when their meetings alternate along it (first loop, second loop, first loop, second loop): each cuts a closed walk off, and the other ties it on again. In any other order they are not. `crossed.interleaved_cases` uses this rule; the test file checks it against the walk for every pair on four main paths (13,654 pairs).
- **Three times on one walk** works when the walk meets the three 1-cycles in the same order as the loop walks them, and gives three closed walks in the other order. `crossed.crossing_loops` checks it by walking; `tests/test_crossed_loops.py` checks the walk against this rule on four main paths (218 loops).
- **In general** cut the walk at every meeting. A piece sends the walk from one of its meetings on to its next meeting around the piece, the walk carries on from there to the next meeting along the walk, and the whole is one walk exactly when this map runs through all the meetings in one round. Both rules above are cases of it. Counting the parity of that map shows that the meetings beyond a tree come in twos, so every structure that is no tree takes 12 or a multiple of 12. With loops as the pieces, 12 buys exactly two forms: one loop that meets three times, or two that meet twice each.

So with one loop crossed three times, or one interleaved pair, T = K − 12, and the number of 1-cycles fits only when K is 2 above a multiple of 5: K = 12 is the 5,908 level, 17 the 5,907 level, 22 the 5,906 level, 27 the 5,905 level, 32 the 5,904 level.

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

Two interleaved loops at n = 6 bring six new 1-cycles for four breaks and take the same 10 (`cross_small.py N K MMAX twice`). A case is a pair of 2-cycles that each have exactly two 1-cycles on the main path, leave it alternately and share no new 1-cycle:

| value of the main path | letters | main paths | interleaved pairs | fail the first test | dead | work |
|---|---|---|---|---|---|---|
| 2, to 4 rows | 875 | 10 | 240 | | | 240, on all 10 main paths |
| 2, to 12 rows | 875 | 5,618 | 129,420 | 35,658 | 82,565 | 11,197, on 1,505 main paths |
| 6, to 23 rows | 874 | 228 | 21 | 12 | 9 | 0 |

The smallest is again `55`, with the 2-cycles 4 and 18 and 26 ordinary loops (the example of pull request #119). One string for each of the ten main paths of up to four rows is in the strings file. They too have 30 breaks for 28 whole 2-cycles.

The wider form at n = 6 (`cross_small.py N K MMAX wider`; a crossed loop brings two new 1-cycles there, which the tool had wrong until Codex's pull request #121):

| value of the main path | letters | main paths | cases | fail the first test | dead | covers that are not one walk | work |
|---|---|---|---|---|---|---|---|
| 2, to 4 rows | 875 | 10 | 11,266 | | | 8,645 | 2,621, on all 10 main paths |
| 6, to 23 rows | 874 | 228 | 692 | 182 | 498 | 10 | 2, both on `5553553555` |

So **874 letters do come out**, two above the shortest string: the main path `5553553555` (10 rows, value 6), 18 ordinary loops, and one 2-cycle that has no 1-cycle on the main path, brings two new ones and is crossed by three of the ordinary loops. Both strings are in the strings file. This is the form that the strict tests cannot see, and the walk has to be checked: ten other covers of the same main path are not one walk.

The limit at n = 6 is the main path. The largest value of any main path there is 8 (one main path, `5553553555[4321]5553553555`, 20 rows); there is none of value 9 with up to 27 rows, and it cannot have more rows. Values 5 and 6 need 7 and 10 rows. So neither a crossed loop nor an interleaved pair can give 873 or 872 at n = 6, whatever the finish. At 874 the 228 main paths of value 6 with up to 23 rows all fail in the two strict forms, and one has a finish in the wider form (a main path of value 6 can have up to 28 rows; 24 to 28 are not listed).

## 3 n = 7: nothing

All lists are of the record's make (rows of 6, 4 and 3, joins 321 and [4321]), from `cross_lister.py`: every main path of the value, kept when a crossed loop could complete it, that is when at most three 1-cycles off the path are stranded (they lie in no 2-cycle that could be an ordinary loop) and one 2-cycle with exactly three 1-cycles on the path holds them all (for the wider form: at most three). Main paths are listed in both reading directions.

| value | level | rows up to | main paths | with no stranded 1-cycle / with one to three | kept | crossing loops in one walk | fail the first test | dead | work |
|---|---|---|---|---|---|---|---|---|---|
| 32 | 5,904 | 80 | 3,428 | 0 / 0 | 0 | | | | |
| 27 | 5,905 | 72 | 791,998 | 2 / 224 | 18 | 328 | 304 | 24 | 0 |
| 22 | 5,906 | 50 | 1,373 | 107 / 522 | 267 | 2,510 | 1,652 | 858 | 0 |
| 12 | 5,908 | 24 | 117 | 111 / 6 | 115 | 170 | 6 | 2 | 0; 162 open |

Of the 164 cases of value 12 that pass the first test, two are dead after one and two steps of the search, and 162 stay open: the stored run stops at 200,001 steps for each. A search of 4e7 steps on three of them and 40 seconds of the SAT finisher on six decided none. They are behind the wall of the [short main paths](path_pieces.md), like any main path of about 20 rows without symmetry.

The wider form (`crossed.py wider`), one case for every 2-cycle with at most three 1-cycles on the path and every choice of its three new 1-cycles that holds the stranded ones:

| value | rows up to | main paths kept | cases | fail the first test | dead | covers found |
|---|---|---|---|---|---|---|
| 27 | 72 | 26 | 6,610 | 3,112 | 3,498 | 0 |
| 22 | 50 | 325 | 655,966 | 121,972 | 533,994 | 0 |

Two interleaved loops (`crossed.py twice`). A pair brings eight new 1-cycles, so here a main path is kept when it strands at most eight (`cross_lister.py … stranded=8`), and a case is a pair of 2-cycles that each have exactly two 1-cycles on the path, leave it alternately, share no new 1-cycle and hold every stranded one:

| value | level | rows up to | main paths | with at most eight stranded | with a pair | pairs | fail the first test | dead | work |
|---|---|---|---|---|---|---|---|---|---|
| 32 | 5,904 | 80 | 3,428 | 0 | | | | | |
| 27 | 5,905 | 72 | 791,998 | 16,673 | 26 | 1,304 | 1,128 | 176 | 0 |
| 22 | 5,906 | 50 | 1,373 | 1,295 | 297 | 94,641 | 39,524 | 55,117 | 0 |

Every pair that passes the first test is dead by the search, within 1,885 steps. The 3,428 main paths of value 32 each strand 11 or more 1-cycles, so one ring of either kind cannot complete any of them.

Mirror pairs of crossed loops on palindromes, finished in mirror pairs (`cross_pairs.py`): the 685 palindromes of value 14 and 19 with 26 to 45 rows that have a pair (651 of value 14, the 5,910 level, and 34 of value 19, the 5,909 level). 3,296 pairs in one walk; 2,828 fail the first test and 468 have no mirror-symmetric finish. So not even a string of 5,910 comes out. (The run is stored under a key that ends in `to_44_rows`; one of its 468 verdicts is on a palindrome of 45 rows.)

**A loop and its mirror image on a palindrome** (`cross_mirror.py`). A loop that meets a palindrome twice can be an interleaved pair with its own mirror image, and then the rest can be finished in mirror pairs, which is our strongest way to find a string. (Two loops that are each their own mirror image never alternate.) On the 3,033 palindromes of value 12 and 17 with up to 45 rows, without a barred symbol and with 2e5 steps:

| value | level | palindromes | a loop and its image | not one walk | fail the first test | no mirror-symmetric finish | open |
|---|---|---|---|---|---|---|---|
| 17 | 5,907 | 239 | 8,938 | 7,132 | 1,294 | 512 | 0 |
| 12 | 5,908 | 2,794 | 119,405 | 92,997 | 18,961 | 7,345 | 102, on 16 palindromes of 20 to 36 rows |

Longer searches on the 102 open cases found **a string of 5,908 letters**: the palindrome `66663664666466466646636666` (26 rows), the 2-cycles 124 and 627, which each have two 1-cycles on the main path and are mirror images of each other, and 114 ordinary loops in 57 mirror pairs, found with one symbol barred from hopping after 851,237 steps. Read without the tools it has 118 breaks for 116 whole 2-cycles, and beside 115 excursions of five 1-cycles there are three of 17, 40 and 56. It is the first string we have at n = 7 that is not a main path with loops hung on single 1-cycles. To find it again (half a minute):

    echo '{"route": "66663664666466466646636666", "rows": 26, "value": 12}' > /tmp/p26.jsonl
    python experiments/crossed_loops/cross_mirror.py /tmp/p26.jsonl /tmp/out.jsonl 2e6 1 1

At the 5,907 level none of the 239 palindromes of value 17 has a mirror-symmetric finish with such a pair.

The 102 open cases were run again in two ways: with no symbol barred (5e6 steps and six orders), where "dead" means no mirror-symmetric finish at all, and with one symbol barred from hopping (three families, 2e6 steps and three orders each). Both find the string above and no other: with no symbol barred it is the same string, after 6,673,938 steps.

| of the 102 cases | no symbol barred | one symbol barred (all three families) |
|---|---|---|
| work | 1 | 1 |
| dead | 56 | 86 |
| open | 45 | 15 |

The 45 that stay open are on six palindromes of 20, 24 and 26 rows (10, 25 and 10 cases); 30 of them have no finish in which a kept symbol never hops, and 15 are open in both searches. Among the six are the two palindromes that carry the strings of 5,906 with two whole 3-cycles ([chain note](chain_parts.md), structures A and B, with 10 and 12 open cases) and the palindrome of the string itself, with 10 more. The lines are in `open_cases_value12.jsonl.gz`.

**The wider form of the same** (`cross_mirror.py ... wider`). The loop of the pair has at most two 1-cycles on the palindrome and brings four of its others. With two on the palindrome that is the strict form above; with one or none it meets ordinary loops in their place, and then whether the whole is one walk depends on the cover, so every cover found is walked (up to four orders). The pair must still bring every stranded 1-cycle.

| palindromes | level | with a pair | cases | fail the first test | no mirror-symmetric finish |
|---|---|---|---|---|---|
| value 17 to 45 rows (239) | 5,907 | 190 | 262,473 | 187,685 | 74,788 |
| value 17 with 46 to 61 rows (33,075) | 5,907 | 8,212 | 4,064,198 | 2,440,282 | 1,623,916 |
| value 22 and 27 to 61 rows (41) | 5,906 and 5,905 | 12 | 4,657 | 4,032 | 625 |

No cover was found at all, so nothing is open: with a loop and its mirror image there is no mirror-symmetric string of 5,907 on a palindrome of up to 61 rows, and none of 5,906 or 5,905. (The strict form on the 41 palindromes of value 22 and 27: 237 pairs, 187 not one walk, 43 fail the first test, 7 dead.) This is the nearest test we can run to the 874 letters of n = 6, which are two above the shortest and exist in the wider form only. There it is a single crossed loop, and a single crossed loop cannot be its own mirror image, so the mirror-pair search does not reach that form at n = 7; the pair with the mirror image is the form it does reach.

Below the 5,908 level the search is the limit. On the 54 palindromes of value 7 with up to 19 rows (T = −5, a string of 5,909) 220 pairs pass the walk rule and the first test. With 2e5 steps none is finished: 216 are open and 4 dead with no symbol barred, 567 of 696 runs are open with one symbol barred and 319 of 1,208 with two. A main path this short leaves about 130 loops to place, and the mirror-pair search does not get through that; so more strings that are no trees very likely exist at 5,909 and 5,910, and we have no quick way to them.

Near the record: the main paths one change away from the 91 known main paths of 5,905 ([chain note](chain_parts.md), section 3.11), at the two values that fit.

| value | level | main paths | crossing loops in one walk | fail the first test | dead | wider form |
|---|---|---|---|---|---|---|
| 17 | 5,907 | 130 | 2,880 | 2,880 | | no case: every main path strands more than three 1-cycles |
| 12 | 5,908 | 182 | 4,183 | 3,934 | 249 | 49,209 cases: 11,391 fail the first test, 37,818 dead |

## 4 Reading of the results

- **The price is too high for what the piece repairs.** A crossed loop takes 12, so the main path needs a value of 22 or more. Such main paths are long and close to the largest value their length allows, and there the first test is what fails: of 791,998 main paths of value 27 only 226 strand at most three 1-cycles, and a crossed loop can bring at most three. An interleaved pair can bring eight, which keeps 16,673 of them, but only 26 have a pair that holds their stranded 1-cycles. Of the 3,428 of value 32 none strands fewer than 11.
- **The order rule removes most of the rest.** A 2-cycle that has three 1-cycles on a main path usually meets them against the direction of the walk.
- **n = 6 agrees.** The structure exists there, three letters above the shortest string in the strict forms and two above it in the wider form. With the rows and joins of section 2 the main paths that 873 and 872 would need do not exist, and the test for 874 leaves the main paths of 24 to 28 rows unchecked.
- **With mirror symmetry the 5,908 string is nearly alone.** A loop and its mirror image is the only mirror-symmetric form with one ring. On the palindromes of value 12 with up to 45 rows it gives one string, 45 open cases and nothing else, and one level up, at value 17, nothing to 61 rows in either form.
- What is not excluded: more than one ring (two crossed loops, two pairs, or one of each: 24, so a main path of value 34 or more for a level), a closed chain that shares three 1-cycles (V − 18, which gains for the chains of value 24 and 32 of the larger catalogue), and the short main paths, where our finishers decide little: the 162 open cases of value 12 are of this kind.

## 5 Tools

| tool | what it does |
|---|---|
| `crossed.py strict IN OUT CAP SAT_SECONDS` | every loop that crosses a main path three times in one walk, then the ordinary finish (first test, search, SAT finisher); `crossing_loops`, `problem`, `strict` for any n |
| `crossed.py wider IN OUT CAP SAT_SECONDS` | the wider form: `wider_cases`, `wider_problem`, `wider` |
| `crossed.py twice IN OUT CAP SAT_SECONDS` | two interleaved loops: `twice_loops`, `interleaved_cases`, `interleaved` |
| `cross_lister.py MMAX VMIN JOINS ROWS OUT [PART NPARTS] [wider] [stranded=N]` | every main path of the fitting values that a crossed loop could complete (compiled; the search of `experiments/every_path/allpaths.py`); with `stranded=N` every main path that strands at most N |
| `cross_mirror.py IN OUT CAP SEEDS BARS [PART NPARTS] [values=12,17] [wider]` | a loop that meets a palindrome twice and its mirror image as an interleaved pair, with the mirror-pair search; with `wider` the loop may have fewer than two 1-cycles on the palindrome (`wider_cases`) |
| `cross_pairs.py IN OUT CAP SEEDS BARS` | a mirror pair of crossed loops on palindromes, with the mirror-pair search |
| `cross_small.py N K MMAX [wide\|record] [twice\|wider]` | every main path of value K at small n and its crossed loops, with `twice` its interleaved pairs, with `wider` the wider form; strings are checked by the evaluator |

Three corrections of this note and its tools are Codex's: the counts and wording of the value-12 run and of the pairs run (pull request #120), the number of new 1-cycles of a crossed loop in the wider form at n = 6 (#121), and a restart that completes a main path whose verdicts were written in part (#122). They are taken over here, with their tests.

## 6 Data

- `counts.json`: every run with its counts (`listing`: the main paths of the value, those kept, by stranded 1-cycles; `results`: the outcomes).
- `verdicts.jsonl.gz`: one line a case for the strict runs and the pairs, one line a main path (with its counts) for the wider runs, and for the interleaved runs one line a main path (with its counts) and one line a pair that passes the first test; for the run of `cross_mirror.py` one line a case that passes the first test (its first pass; `not_one_walk` and `fail_the_first_test` are in `counts.json`). Each line has its `run`.
- `open_cases_value12.jsonl.gz`: the longer searches on the 16 palindromes of value 12 with an open case, one line a run (`search`: which of the two; `first_pass`: the verdict of the first pass).
- The wider runs of `cross_mirror.py` and the trial at value 7 are in `counts.json` only (`cases_by_result`, `runs_by_result`): a line a case would be millions of lines. `cross_mirror.py` writes them again in about 45 core-minutes.
- `strings_n7.jsonl`: the strings at n = 7 that are no trees (route, the two loops that meet the path twice, the loops, the string).
- `strings_n6.jsonl`: 19 strings at n = 6. 17 of 875 letters on main paths of up to four rows, seven with a crossed loop (`crossing_loop`) and ten with an interleaved pair (`loops_met_twice`); and the two of 874 letters in the wider form (`crossed_loop` and its two new 1-cycles `new`). Each with its loops.

## 7 Not done

- The wider form for interleaved pairs without mirror symmetry, and the case where a loop of the pair meets the other loop of the pair in place of the main path. (With a loop and its mirror image it is done, section 3.)
- The 45 cases of a loop and its mirror image on palindromes of value 12 that stay open, and palindromes of value 12 with more than 45 rows.
- A single crossed loop in the wider form on main paths of value 17, the exact match of the 874 letters of n = 6. It cannot be mirror-symmetric, and without the mirror the main paths of value 17 with 31 rows and more are out of reach of our finishers.
- Strings that are no trees at 5,909 and 5,910: the search on short palindromes of value 7 finishes none within 2e5 steps.
- A closed chain that shares three 1-cycles with the main path.
- Everything that takes 24: two rings side by side, and the forms that the general rule of section 1 allows only as a whole (a loop crossed five times, four loops that each meet twice in a longer round, two loops crossed three times that are one walk only together).
- Main paths of value 22 with more than 50 rows, of value 27 with more than 72, of value 32 with more than 80; other makes (rows of 5, other joins).
- At n = 6 the main paths of value 6 with 24 to 28 rows.
- A string at n = 7 with one loop crossed three times: the 162 open cases of value 12 are the candidates we have. (With an interleaved pair there is one now, section 3.)
