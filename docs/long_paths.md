# A faster list of long main paths: tests on every partial main path

Issue [#254](https://github.com/richardms/superperm-search/issues/254). Tools in `experiments/long_paths/`, data in `data/long_paths/`, tests in `tests/test_long_paths.py`.

[Every main path](every_path.md) (#109) lists the main paths of the record's make (rows of 6, 4 and 3, joins 321 and [4321]) of value 20, the value a string of 5,904 letters needs, up to 58 rows. Its cost doubles with every row. This note measures where that search spends its steps, adds three tests that are applied to every partial main path, and takes the list to 72 rows.

## In short

- **The same list, about 17 times cheaper at 58 rows.** The new lister returns exactly the 164,070 main paths of #109 with 5.4e8 steps instead of 9.0e9, in 2.5 minutes of one core instead of 44.
- **No string of 5,904 letters on this make through 72 rows.** 1,224,609 more main paths of 59 to 72 rows pass the first test; the exact finisher proves every one dead (half of them within 2 steps, the most 992). Through 64 rows this is a second count, with our own programs, of a part of a published result; 65 to 72 rows are beyond every search we know of. 70 rows is the length of the record's own main path of this make.
- **The passing main paths thin out.** Their number by rows peaks at 64 rows (119,677) and falls to 45,482 at 72 rows, while the search grows 1.72 to 1.8 times a row.
- **The gain is a fixed factor, not a slower growth.** The steps still grow about 1.8 times with every row (2.1 before). Section 2 says why: the search is bounded from below by the number of partial main paths that still have a continuation of value 20, and that number grows as fast as the old search.
- **What it costs to go on** (section 6): 74 rows about 6e12 steps, 1,100 to 1,200 thread-hours of the PC. It is running.

## 1 The search and its three tests

The lister grows a main path row by row from a fixed permutation, as `experiments/every_path/allpaths.py` does, and leaves a branch when its value plus g(rows left) is below 20, where g(m) is the largest value of any main path of m rows. A finished main path is kept if it passes the first test: every 1-cycle off it lies in a whole 2-cycle that holds at most one 1-cycle of it.

Three more tests are applied to every partial main path. Each is a proof that no main path below it can be listed.

**Reach.** Call a 1-cycle off the path *stranded* when each of its seven 2-cycles holds two or more 1-cycles of the path. Rows are only added, so it stays stranded, and a main path that passes the first test must walk it later. Let b(m, c) be the largest value of a continuation of at most m rows that walks the 1-cycle c. If the value so far plus b(rows left, c) is below 20 for some stranded c, the branch is dead. b comes from one list of all continuations of m rows within 2 of the best value g(m), made once from permutation 0 and carried to the current end of the path by the renaming that takes permutation 0 there; for a 1-cycle that no such continuation walks, b = g(m) - 3.

**Window.** The rows after the current one must keep clear of the whole path, in particular of its last six rows. The largest value of a continuation of m rows that keeps clear of those six rows is found exactly by a small search and stored by (last six rows, m). It is never above g(m) and often 1 to 4 below it.

**Direction.** A main path and its mirror image are both main paths of the make, with the same value, and one passes the first test if the other does. For a main path of r rows let A be the value of its first ⌊r/2⌋ rows and B the value of its last ⌊r/2⌋ rows (each as a main path of its own). The mirror image swaps A and B, so it is enough to list the main paths with A ≥ B. Once more than half of the allowed rows are laid, A and the first part of B are known for every possible final length, and the branch is left if no final length can give A ≥ B. A main path with A = B comes out in both directions; `collect.py` keeps one.

Stranded 1-cycles are looked for among the 1-cycles that a row of 4 or 3 leaves over in its own 2-cycle. That finds fewer than all of them, which only makes the reach test cut less; the first test on a finished main path is done in full.

## 2 Where the old search spends its steps

Measured on the list of value 20 up to 50 rows (26,096,960 steps, 144,054 main paths listed, 8,361 pass the first test), with the same tree as `allpaths.py`:

| a step is a partial main path ... | steps | share |
|---|---:|---:|
| all | 26,096,960 | 100% |
| with a main path of value 20 below it | 1,941,560 | 7.4% |
| ... that the reach test has not cut | 931,620 | 3.6% |
| with a main path below it that passes the first test | 147,382 | 0.6% |

- **Nine steps in ten are spent in subtrees that end one unit of value short.** For sampled dead subtrees the best value still within reach was exactly one below what was needed, while g allowed 2 to 4 more. The cause is the path as a whole, which has used the 2-cycles a dense continuation needs. Knowing only the last rows recovers a part of it: with the last 3 rows 26.1 million steps become 8.9 million, with 6 rows 6.8 million, with 12 rows 5.0 million, against 1.9 million for a perfect bound.
- **A main path that fails the first test was lost 10 to 20 rows before its end** (the row at which its first stranded 1-cycle appeared, for the 135,693 failing ones). The reach test acts there.
- **Growth with every row** (from the lists to 46, 48, 50, 52 and 54 rows): all steps 2.1, steps with a main path of value 20 below 2.1, those the reach test leaves 1.95, steps with a passing main path below 1.65, passing main paths 1.4 (falling after 64 rows). A test on partial main paths can at best bring the search down to the third of these numbers unless it foresees the first test many rows ahead. None of the tests tried does.

## 3 Checks

`tests/test_long_paths.py` (12 tests, about 15 seconds; needs `g++` and numba):

- with all tests off the program has the same steps (158,164 at 44 rows) and the same list as `allpaths.py`;
- with each test alone, with reach and window, and with all three, the list at 46 rows is the same after removing mirror images; without the direction test it is the same in both directions;
- the direction test keeps at least one of every mirror pair;
- value 15 to 34 rows, and the wider make (rows of 5 and every join of three letters) to 32 rows with its 677 passing main paths of section 3.4 of [every path](every_path.md);
- the parts of a split run make the whole, with the same steps; the files that parts share change nothing;
- a part file that is cut short, has a line too many or is missing is refused by the collector and run again by the runner.

On the full size: **the list to 58 rows is the stored list of #109**, 164,070 main paths, compared text by text after removing mirror images. The counts by rows of 40 to 58 agree with its table.

The 66-row run was checked part by part after it ended: all 1,024 parts are there, the lines of each agree with its receipt for every number of rows and value class, no main path is listed twice, and its main paths of 59 to 64 rows are the 548,267 of a separate run to 64 rows (256 parts). The receipts say what the lister counted; they do not prove that a part walked its whole tree, which rests on the program being the one that is checked above.

## 4 Results

| rows up to | old lister: steps | new lister: steps | core time | pass the first test, different |
|---|---:|---:|---:|---:|
| 50 | 26,096,960 | 2,124,610 | 1 s | 4,183 |
| 54 | 542,936,996 | 37,422,746 | 9 s | 33,901 |
| 58 | 9,018,702,093 | 537,544,314 | 2.5 min | 164,070 |
| 60 | | 1,945,165,082 | 9 min | 301,861 |
| 64 | | 22,477,766,470 | 1.6 h | 712,337 |
| 66 | | 72,818,548,327 | 4.7 h | 938,687 |
| 68 | | 229,703,553,550 | 22.9 h on the PC | 1,137,496 |
| 70 | | 702,182,965,248 | 66.3 h on the PC | 1,288,654 |
| 72 | | 2,083,360,729,885 | 404 h on the PC | 1,388,679 |

To 66 rows the time is of cores of the cloud machine (4.3 million steps a second); 68 and 70 rows ran on 9 to 22 threads of a 12-core PC (2.8 to 2.9 million steps a thread-second), 72 rows on 6 to 19 threads beside other jobs (1.4 million; it was stopped twice, by a power cut and by a restart of the program that had started it, and went on by parts), with a build for Windows that gives the known steps and passes at 54 rows exactly.

New main paths that pass the first test, and their verdicts (`settle` with 1,000 steps, the SAT finisher was never needed):

| rows | pass the first test, different | palindromes | dead |
|---|---:|---:|---:|
| 59 | 56,785 | 0 | 56,785 |
| 60 | 81,006 | 8 | 81,006 |
| 61 | 82,677 | 0 | 82,677 |
| 62 | 105,570 | 4 | 105,570 |
| 63 | 102,552 | 0 | 102,552 |
| 64 | 119,677 | 2 | 119,677 |
| 65 | 108,964 | 0 | 108,964 |
| 66 | 117,386 | 4 | 117,386 |
| 67 | 99,882 | 0 | 99,882 |
| 68 | 98,927 | 2 | 98,927 |
| 69 | 79,468 | 0 | 79,468 |
| 70 | 71,690 | 1 | 71,690 |
| 71 | 54,543 | 0 | 54,543 |
| 72 | 45,482 | 2 | 45,482 |
| all | 1,224,609 | 23 | 1,224,609 |

**Every one is dead.** Half are dead within 2 steps of the exact finisher, the most 992. 89 of them have value 25, the rest value 20.

The number of passing main paths grows slowly to 64 rows and then falls, while the search keeps growing.

The run to 70 rows (16,384 parts) and the run to 68 rows (4,096 parts) list the same 973,426 main paths of 59 to 68 rows, and the run to 70 rows lists the same 774,617 main paths of 59 to 66 rows as the run to 66 rows. The run to 72 rows (32,768 parts) lists the same 1,124,584 main paths of 59 to 70 rows as the run to 70 rows. So every number of rows up to 70 has two runs with different parts that agree; 71 and 72 rows have one.

## 5 Tried, no gain

- **A count of stranded 1-cycles against the rows left.** On average under four 1-cycles are stranded; the count never binds.
- **A window bound from the value table alone** (the last k rows plus the rest are a main path too, so their values add up to at most g): cuts nothing.
- **The first steps of the finisher on every partial main path** (a left-over 1-cycle with one usable loop forces it, forced loops must not overlap, their 1-cycles become walls for the path): sound on the record's own main path of 70 rows at every prefix, but it removes only a fifth of the main paths that pass the first test, and the growth stays.
- **Two partial main paths with the same 1-cycles and the same end** would have the same continuations. Among millions of partial main paths there is not one such pair.
- **A longer window** (9, 12, 16 rows): fewer steps, but the small searches cost more than they save.
- **Counters kept at every step** (how many 1-cycles of the path each 2-cycle holds): they cost more than the reach test saves. The program counts a 2-cycle from the marks of its six 1-cycles when it is asked for, keeps for every 2-cycle the left-over 1-cycles that rely on it, and applies the direction and window tests before a row is laid.
- **Prices from a linear program**, as in the public proof of 5,902 ([note](price_bound.md)): 1.5 times fewer steps on a hard branch at 74 rows, but making the prices takes about the time they save.

## 6 The cost of longer lists

Steps of the runs: 64 rows 2.25e10, 66 rows 7.28e10, 68 rows 2.30e11, 70 rows 7.02e11, 72 rows 2.08e12. The growth is 1.80, 1.78, 1.75 and 1.72 a row.

| rows up to | steps (estimate) | thread-hours of the PC |
|---|---:|---:|
| 74 | 6e12 | 1,100 to 1,200 |
| 76 | 1.8e13 | 3,000 and more |

The wider make (rows of 5, every join of three letters), which is the make of the ends of the known main paths of 5,905, grows by about 3 a row. The same tests apply to it (section 3), but 66 rows of it are out of reach this way.

## 7 Limits

- One make: rows of 6, 4 and 3, joins 321 and [4321]. Only one of the 91 known main paths of 5,905 is of this make.
- "Dead" is a proof that no set of whole 2-cycles finishes the main path. Finishes of other kinds are not covered.
- One program for the lists above 58 rows. It is checked against the old lister where that reaches, and its tests are proofs, but 59 rows and more have no count by a second program. Runs of this program with different parts agree up to 70 rows.
- The estimate of section 6 assumes that the growth stays as it is.

## 8 Files and commands

- `experiments/long_paths/tables.py JOINS ROWS MMAX OUT`: the tables of a make (`OUT`, `OUT.names`, `OUT.inv`, `OUT.json`).
- `experiments/long_paths/longpaths.cpp`: the lister. `longpaths TABLE INV MMAX VMIN OUT [PART NPARTS [SPLIT]]`; environment `TESTS` (1 reach, 2 window, 4 direction; 7 by default, 0 is the old search), `SLACK`, `W`, `REACH` (file for the reach table; the window bounds go to the same name with `.window`).
- The optional reach and window caches carry a version and exact copies of the table inputs (the reach cache also carries the renaming table). Matching dimensions alone are not sufficient. Legacy, incompatible or truncated caches are misses and are rebuilt. Use a separate cache path for each make and keep the existing cache format with any running older executable.
- `experiments/long_paths/run_parts.sh EXE TABLE MMAX VMIN NPARTS SPLIT OUTDIR PROCS`: the parts not yet finished.
- `experiments/long_paths/run_parts.py`: the same with Python, for any system; it also ends cleanly when the file named by `PCSHARE_REQUEST` appears.
- `experiments/long_paths/collect.py OUT.jsonl COUNTS.json MINROWS PART.txt ...`: one main path of each mirror pair, counts by rows. It takes a run only if every part is there once and the lines of every part agree with the part's receipt (the number of main paths for every number of rows and value class), and it writes one line for each part with its counts and checksum.
- `experiments/long_paths/pack.py NAME OUTDIR DECIDED.jsonl KEPT.jsonl COUNTS.json MINROWS MAXROWS`: the data files, for an explicit range of rows.
- `experiments/long_paths/viz/`: an animated replay of the whole search to 44 rows (`index.html`; `make_trace.py TABLE 44 20 trace.json` records it).
- `data/long_paths/counts_value20_59_to_66_rows.json` and `verdicts_value20_59_to_66_rows.jsonl.gz`: every new main path that passes the first test, with its verdict. `parts_value20_to_66_rows.jsonl`: the 1,024 parts of the run, with what the lister counted in each and the checksum of what it wrote. The same three files for 67 to 70 rows (`..._67_to_70_rows`, `parts_value20_to_70_rows.jsonl`) and for 71 and 72 rows (`..._71_to_72_rows`, `parts_value20_to_72_rows.jsonl`), and for the run to 68 rows its counts and parts (`run_value20_to_68_rows.json`, `parts_value20_to_68_rows.jsonl`).

```
g++ -O3 -march=native -std=c++17 -o longpaths experiments/long_paths/longpaths.cpp
python experiments/long_paths/tables.py 321,4321 643 80 rec.tab
experiments/long_paths/run_parts.sh ./longpaths rec.tab 66 20 1024 12 out66 4
python experiments/long_paths/collect.py kept.jsonl counts.json 59 out66/p*.txt
python experiments/long_palindromes/decide.py decided.jsonl 4 1000 30 kept.jsonl
python experiments/long_paths/pack.py value20_59_to_66_rows data/long_paths decided.jsonl kept.jsonl counts.json 59 66
```
