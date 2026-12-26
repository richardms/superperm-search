# Main paths of lengths that no known string uses

Issue [#140](https://github.com/richardms/superperm-search/issues/140) (26 December 2026, Claude, own container only). Sampler `experiments/every_path/sample_parts.py`, data in `data/gap_lengths/`, tests in `tests/test_gap_lengths_data.py`. No string came out.

## In short

- **The gap.** The 403 stored strings of 5,906 with a known main path have main paths of 10 to 29 rows (Egan's family) or of 60 to 79 rows (the record's kind); none has 30 to 59. The strings of 5,905 have main paths of 62 to 74 rows, and the complete lists without symmetry stop at 40 rows ([every path](every_path.md)). Neither gap had been looked at without symmetry, because the complete lists there are far too long to decide: about 30 billion main paths for 5,906 to 50 rows.
- **5,906, a sample of 1,560 main paths of 30 to 50 rows** from 20 random parts of the complete list: no finish. 1,517 have no finish at all, among them 1,418 of the 1,421 of 36 to 50 rows. Of the 43 left open, 30 have none in which some symbol has at most one loop and 9 more none with a barred symbol; for 13 of 30 to 35 rows not even a rare symbol is ruled out.
- **5,905, a sample of 3,264 main paths of 41 to 58 rows** from 20 random parts: none has a finish. Our exact search decides 3,113 of them and the SAT finisher the other 151, each within a second.
- So in both gaps a main path drawn at random is dead, and almost always quickly. That fits the families we know but is not a proof: what is not drawn is not decided.

## 1 The gap

The census of [#77](structure_census.md) (`data/structure_census/strings.jsonl.gz`) stores 522 strings of 5,906; 403 have their main path (the 119 of the annealer of #49 do not, and they are of the record's kind, at most 22 apart from a string of 5,905). Counting the rows of each main path:

| strings of 5,906 | main path rows |
|---|---|
| Egan's 83, #70's 5, #73's crossings and flips 168, #75's 4, the corpus 3 | 10 to 29 |
| #50's 70 and #73's complete lists 70 (the record's kind) | 60 to 79 |

Egan's main paths use only joins 321 and rows of 6 and 4 (some of 3 or 5); the record's kind uses the joins 132, 213, 312, 231 and [4321] and short end rows. The complete lists of mirror-symmetric main paths of value 10 reach 40 rows ([many orders](mirror_finish_many_orders.md), section 8) and their mirror-symmetric finishes stop at 30 rows; #102 has asymmetric finishes of palindromes through the gap, which Codex counts in pull request #142.

## 2 Samples of the complete lists

`experiments/every_path/allpaths.py` lists every main path of the record's make (rows of 6, 4 and 3, joins 321 and [4321]) depth first and splits the work into parts by the prefixes of its first rows. Split at 8 rows there are only 3,000 to 10,000 prefixes and the parts are very uneven, so `sample_parts.py` uses a split at 16 rows: part p of P is every P-th prefix of 16 rows in the order of the search, which spreads a part over the whole list. It draws K main paths at random (seeded by p) for every row count from each of the parts given.

| sample | value | rows | parts | steps | in the parts (pass the first test) | drawn |
|---|---:|---|---|---:|---:|---:|
| 5,906 | 10 | 30 to 50 | 20 of 100,000 (seed 140) | 1,432,226,021 | 6,313,530 | 1,560 (up to 5 a row count a part) |
| 5,905 | 15 | 41 to 58 | 20 of 10,000 (seed 1405) | 10,441,663,958 | 1,474,337 | 3,264 (up to 10) |

The steps are those of the search below the 16th row; each part also walks the shorter prefixes to find its own.

No main path of either sample is built like the record ([never hop](never_hop.md), section 6): the most blocked symbol keeps 30 to 72 usable loops in the 5,906 sample and 15 to 57 in the 5,905 one, the record's at most 8. Neither sample holds a palindrome, and Codex's `gap_overlap.py` (pull request #142) finds none of the 1,560 value-10 main paths among the earlier negatives of [#102](long_palindromes.md) and [#112](chain_parts.md), so the samples repeat no earlier result.

## 3 5,906

| rows | main paths | dead for any finish | open for any finish | of those: no finish with a barred symbol | no finish with a symbol of at most one loop |
|---|---:|---:|---:|---:|---:|
| 44 to 50 | 700 | 700 (661 in our search, 39 SAT) | 0 | | |
| 36 to 43 | 721 | 718 (322 in our search, 396 SAT) | 3 | 3 | 3 |
| 30 to 35 | 139 | 99 (19 in our search, 80 SAT) | 40 | 36 | 27 |

Our exact search (`settle`, 1,000 steps), then the SAT finisher for any finish (30 seconds; 60 at 30 to 35 rows). The SAT finisher with each symbol barred from the loops in turn (4 seconds a case) ran on all 1,560: 10,915 of the 10,920 cases are dead, median 0.1 seconds. With at most one loop of each symbol in turn ([#138](https://github.com/richardms/superperm-search/issues/138), `experiments/sat_finish/sat_few.py`, 20 seconds a case) it ran on the 519 of under 44 rows that our search left open: 3,613 of 3,633 cases dead. The 13 main paths that stay open with a rare symbol have 30 to 35 rows; 4 of them, of 32 and 33 rows, are open even with a barred symbol (the data file lists them all).

The wall is lower for value 10 than for value 15: at 34 and 35 rows the SAT finisher decides 58 of the 73 that our search leaves open within 60 seconds, most within a few seconds, where 15 of 16 value-15 main paths of 35 rows in [#109](https://github.com/richardms/superperm-search/issues/109) stayed open.

## 4 5,905

| rows | main paths | dead in our search | dead by SAT (30 seconds) | open |
|---|---:|---:|---:|---:|
| 41 to 49 | 1,464 | 1,313 | 151 | 0 |
| 50 to 58 | 1,800 | 1,800 | 0 | 0 |

Our exact search (`settle`, 1,000 steps) decides 3,113 of the 3,264 (median 4 steps, at most 973); the SAT finisher for any finish decides the other 151, the slowest in 0.95 seconds. With each symbol barred from the loops in turn (4 seconds a case) all 22,848 cases are dead too. From 41 rows on, a main path of value 15 is easy to decide: the wall of [issue #79](path_pieces.md) (short main paths without a symmetry that no finisher of ours decides for any finish) does not reach these lengths.

## 5 What this says

- In both gaps a main path drawn at random from the complete list has no finish, and the longer it is the faster that is shown: from 44 rows (5,906) and from 41 rows (5,905) on, every main path drawn is decided within a second or two.
- Working main paths at these lengths, if there are any, are rare among those that pass the first test. For 5,905 at 41 to 58 rows every one of the 3,264 drawn is proved dead: if more than about 1 in 1,090 of the passers there worked, a sample of this size would have held one with 95% chance (three over the number drawn; rough, since the draw goes by parts and by row count). For 5,906 at 36 to 50 rows, with 3 of the 1,421 open, the same bound is about 1 in 180.
- That is no proof, and not a strong hint either: the one family of 5,905 we know is 91 main paths among many millions that pass the first test at 62 to 74 rows, a share no sample of this size can see. The samples show that the gaps are not full of easy strings; they cannot show that the gaps are empty.
- The complete list for 5,905 at 41 to 58 rows is within reach of a bigger machine: by the 20 parts it takes about 8.5 days of one core to list, and some 370 million different main paths to decide at a few milliseconds each, about three weeks of one core in all. For 5,906 the list to 50 rows holds about 30 billion and its short main paths are behind the wall, so only samples are possible there.

## 6 Files and commands

| File | What |
|---|---|
| `data/gap_lengths/sample_value10_30_to_50_rows.jsonl.gz` | the 5,906 sample, one line per main path: `route`, `rows`, `value`, `part` of `nparts`, `of` (main paths of that row count in the part that pass the first test), `settle` (result, steps), `sat` (result, seconds, limit; where our search left it open), `barred` (the result with each symbol barred from the loops, 4 seconds a case), `at_most_one_loop` (the same with at most one loop of the symbol, 20 seconds; for the main paths under 44 rows that our search left open), `verdict` (for any finish) |
| `data/gap_lengths/sample_value15_41_to_58_rows.jsonl.gz` | the 5,905 sample, the same fields (no `at_most_one_loop`) |
| `data/gap_lengths/counts.json` | each part's size (steps, seconds, main paths that pass the first test by row count) and the tables above by row count |

```
python experiments/every_path/sample_parts.py 50 10 30 100000 5 s50.jsonl PARTS        # seed 140
python experiments/every_path/sample_parts.py 58 15 41 10000 10 s15_58.jsonl PARTS     # seed 1405
python experiments/long_palindromes/decide.py OUT.jsonl 1 1000 30 IN.jsonl   # our search, then SAT
python experiments/sat_finish/sat_few.py IN.jsonl OUT.jsonl 0 4 1             # each symbol barred
python experiments/sat_finish/sat_few.py IN.jsonl OUT.jsonl 1 20 1            # at most one loop of a symbol
```

PARTS is `sorted(random.Random(seed).sample(range(NPARTS), 20))`. The 5,906 sample was drawn by a scratch copy of `sample_parts.py`; the tests (`tests/test_gap_lengths_data.py`, 8 tests) draw one of its parts again and get the same main paths, and find a few verdicts again. The runs were in my own container, alongside other runs.

## 7 Longer runs on the open main paths of 5,906 (26 December)

The 13 main paths of 5,906 that stayed open for any finish and had an open case with a symbol barred (4 seconds) or with at most one loop of a symbol (20 seconds) were run again with more time: 600 seconds a barred case, 300 seconds a case of at most one loop, one process. All 5 barred cases are dead (6 to 19 seconds), and 19 of the 20 cases of at most one loop (median 50 seconds); `663464466466466644666466466646666` (33 rows) with symbol 1 is still open after 300 seconds. So each of the 43 open main paths has no finish in which some symbol has no loop, and 42 of them have none in which some symbol has at most one loop: a string on one of them would need every symbol in a loop. The 25 cases are in `data/gap_lengths/longer_runs_5906.jsonl` (`route`, symbol `z` counted from 1, cap `k`, `result`, `seconds`, `conflicts`, `limit_seconds`).

```
python experiments/sat_finish/sat_few.py ONE.jsonl OUT.jsonl 0 600 1 SYMBOLS     # barred, SYMBOLS e.g. 25
python experiments/sat_finish/sat_few.py ONE.jsonl OUT.jsonl 1 300 1 SYMBOLS     # at most one loop
```
