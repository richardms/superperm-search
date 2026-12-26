# Loops first: fix the loops, then list every main path through what they leave

Issue [#51](https://github.com/richardms/superperm-search/issues/51) (26 December 2026, Claude, own container only). Tools in `experiments/loop_first/` (`through.py`, `near_forest.py`), data in `data/loop_first/`, tests in `tests/test_loop_first.py`. No new string came out.

## In short

Every search here starts at the first permutation of the stored main paths (section 2), except one test from every first permutation, and uses the record's make or the wider make of section 2. What is said below holds for those starts and makes; other first permutations and other makes (rows of 2 or joins of five letters, say) are not covered.

- **The search.** Fix a finish, a set of loops. A main path that goes with it must then visit every 1-cycle outside the loops and exactly one 1-cycle of each group of loops that share 1-cycles (Codex, pull request #58). `through.py` lists every such main path of a given value, row by row from the first permutation, and checks the string that each one gives.
- **In these makes the loops fix the main path.** The 91 known main paths of 5,905 and their 364 finishes use only 96 different sets of loops. Through each set, from the same first permutation, the search gives back the known main paths of that set and, besides them, only known main paths read backwards (30 different ones), whose strings are among the 98 known ones too. That holds with the record's make (complete) and with the wider make whose extras may only stand near the two ends of the main path, in a window that holds all 91 known main paths. For one set every one of the 5,040 first permutations was tried with the record's make: only the known one has a main path.
- **No 5,904 with known loops.** Through none of the 96 sets is there a main path of value 20, with the whole wider make: rows of 3 to 6 and the six joins of the wider make anywhere. This is complete.
- **Egan's family is just as rigid.** Through the loops of each of Egan's 83 strings of 5,906, the only main path of value 10 or more is its own.
- **Nor do the loops of the corpus strings of 5,906.** 419 strings of 5,906 in `data/corpus` rebuild as a main path with whole loops (370 different sets of loops). Through 8 of the sets, which are known finishes of 5,905, the known main paths come back; through the other 362 there is no main path of value 15 (wider make in the window).
- **The near misses give nothing in these makes.** Each of the 60 main paths of value 20 of 12 December that a finish misses by five 1-cycles has exactly four forests that leave only those five uncovered: 32 different ones in all, up to mirror images. Through what they leave there is no main path of value 20 (wider make with its extras in the first 12 rows or the last 66 1-cycles, which holds the near misses' own ends) and none of value 15 of the record's make.

## 1 The rule

A finish F is a set of whole 2-cycles. Put two of its loops in one group when they share a 1-cycle. In a group, the loops and their 1-cycles form a tree (the graph with an edge from each loop to each of its six 1-cycles), and each group hangs from exactly one 1-cycle of the main path (#58). So the main path visits every 1-cycle outside the loops of F, one 1-cycle of each group, and nothing else. Its number of 1-cycles is fixed by F alone:

target = (1-cycles outside the loops of F) + (groups of F),

and its value is the target less 5 for every row and every join letter beyond three. With F fixed the target is fixed, so a shorter string needs a main path through the same 1-cycles whose rows and join letters beyond three add up to fewer.

On all 364 known (main path, finish) pairs of 5,905 (`data/cross_finish/every_finish_5905.jsonl`) the target equals the main path's own number of 1-cycles: from 350 to 410, with 10 to 16 groups.

## 2 The search

`through.py` grows the main path row by row from permutation 0 with the tables of [every path](every_path.md) (`experiments/every_path/allpaths.py`). A row may only lay 1-cycles that are outside the loops of F and not yet on the path, or a first 1-cycle of a group. A branch is cut when the value can no longer reach the target value, or when the 1-cycles still to lay need more rows than the value allows. Every main path found is built into a string with the loops of F and checked to be a superpermutation.

The search starts at permutation 0, where every stored main path starts (each string is renamed to begin with 1234567). A main path through the same loops from another first permutation would be another string; `every_start` runs the search from each of the 5,040 permutations; on the one set tried that took 296 times the steps of the search from permutation 0.

Two makes are used, as in the earlier notes: the **record's make** (rows of 6, 4 and 3, joins 321 and [4321]) and the **wider make** (also rows of 5 and the joins [312], [231], [132] and [213]). The wider make in full is too big at value 15: through the first finish of the one known main path of the record's make (the finish of the test from every first permutation in section 3) it did not finish in 1,000,000,000 steps, 16 times the steps of the window below. So at value 15 its extras were allowed only in the first 8 rows or once at most 42 1-cycles are left to lay. This window holds all 91 known main paths: each has its rows of 5 and other joins in its first 8 rows or in its last 37 1-cycles. With 42 1-cycles, 8 rows is the least that holds them all; with 8 rows, 37 1-cycles would have done (`window_need` in `through.py`), so the window is a little wider than it had to be. At value 20 the bound cuts so much harder that the whole wider make finishes.

## 3 Through the known finishes of 5,905

The 364 pairs share their finishes: 96 different sets of loops, used by 1 main path: 20, 2 main paths: 24, 3 main paths: 16, 4 main paths: 16, 5 main paths: 4, 6 main paths: 4, 10 main paths: 8, 15 main paths: 4. Each set was searched once.

| search | steps | found | of which known for the set | read backwards |
|---|---:|---:|---:|---:|
| record's make, value 15 or more | 12,584,340,820 | 1 different, only for its own 4 finishes | all | 0 |
| wider make in the window, value 15 or more | 12,125,698,025 | 484 | 364 | 120 (30 different) |
| whole wider make, value 20 | 16,767,019,023 | 0 | | |

The record's make was run on all 364 pairs (identical sets gave identical results); the steps above count all of them. The window search took 34 minutes in all, at most 91 seconds for one set; the value-20 search took 91 minutes, at most 1,256,113,217 steps for one set.

The first permutation was freed for one set, the first finish of the one known main path of the record's make: with the record's make, all 5,040 first permutations took 2,928,665,806 steps (12 minutes) and only permutation 0 has a main path, the known one (`every_start_record_make.json`). The same set was also searched for main paths of value 10 and more (strings of 5,906 and shorter), from the known first permutation: the record's make finds 1 (153,746,026 steps), the wider make in the window of 8 rows and 42 1-cycles 1 (970,582,483 steps), in both cases only the known main path itself, of value 15 (`side_tests.json`).

So from permutation 0 the 91 known main paths are the only ones of those makes through their own loops, apart from main paths read backwards: every main path found is a known one of that set or a known one read backwards, and every string they give is one of the 98 known strings of 5,905. Together with [crossing finishes](cross_finish.md) (#73: each known main path has exactly four finishes, which give exactly the 98 strings), the record's family is closed under both changes tested: keep a known main path and change its loops (every finish, #73), or keep a known set of loops and change the main path (from the same first permutation, in the two makes here), and nothing new appears. Other first permutations (tried for one set only) and other makes are not covered.

## 4 Through the loops of Egan's 5,906

Egan's 83 strings of 5,906 (`data/known/egan_7_5906_all83.txt`) are main paths of 20 to 26 rows with 116 to 124 loops (targets 100 to 140). All 83 sets of loops are different. Through each, the whole wider make at value 10 or more gives exactly one main path, its own (83 of 83), in at most 366 steps. So no main path of the wider make of 5,905 or 5,904 from permutation 0 uses the loops of one of them.

## 5 Through the loops of the corpus strings of 5,906

Of the 555 strings of 5,906 in `data/corpus/index.jsonl`, 469 are stored with a main path and as a tree of loops. 419 of these are rebuilt exactly from that main path and the whole 2-cycles that the string walks in full, which are its loops; the other 50 (44 annealer finds, 4 carried-over and 2 one-change strings) are not. They have 370 different sets of loops: 96 from four_loop_flip, 83 from published, 70 from record_plus_tail, 70 from complete_list, 63 from crossing, 12 from one_change, 11 from mirror_pairs, 9 from freed_region, 3 from more_trees, 2 from annealer_harvest strings.

Through each set the wider make in the window at value 15 or more was run (14,709,904,068 steps, 43 minutes). It finds 30 main paths, all through the 8 sets that are known finishes of 5,905 (strings made by `one_change`, which keep a known finish and change the main path), and all of them known main paths of 5,905. So no other set of loops of these strings carries a main path of 5,905 from permutation 0, at least none with the extras of the wider make in the window.

## 6 Through the near misses' forests

On 12 December the kernel searches found 60 main paths of value 20 (75 to 78 rows; the record's middle with other ends) whose best forests leave five 1-cycles uncovered (`near_misses.txt` holds one of each mirror pair). `near_forest.py` lists such forests with the SAT finisher's model and one more variable per 1-cycle, "left uncovered", of which at most K may be true. With K = 5 the solver lists four forests (as sets of loops) for each main path and then proves that there is no other (`near_miss_lists.jsonl` keeps the status of each list, "complete"). Each of the four leaves exactly five, so none leaves fewer, which proves again that five is the least. Many forests are shared, and some give the same search: 32 different searches in all, with targets 425 to 440 (the main path's 1-cycles and the five left).

A main path through what such a forest leaves would visit the five left 1-cycles as well, so at value 20 it would be a string of 5,904. There is none: the wider make at value 20, with its extras in the first 12 rows or the last 66 1-cycles (the near misses' own ends need 10 and 54), finds 0 main paths (6,462,041,689 steps, 21 minutes). The whole wider make did not finish the first forest in 1,000,000,000 steps. At value 15 the record's make finds 0 (15,577,818,764 steps).

## 7 Side tests with no gain

- **A look-ahead.** Every 1-cycle that must still be laid has to lie in some possible row: a run of 3 to 6 free 1-cycles of one 2-cycle. Keeping that count up to date (`search(..., cut=True)`) took 16% fewer steps on the record's make through that same finish (8,286,917 against 9,891,089), but 41 times as long.
- **Bigger windows** grow quickly. Through that finish at value 15: 8 rows and 42 1-cycles 63,275,855 steps, 10 and 54 136,417,761, 12 and 66 315,265,623.
- **Fewer loops.** The 40 loops that all 4 finishes of the record-make main path share (of 66 in each) leave a target of 520 1-cycles. The record's make did not finish in 200,000,000 steps.

## 8 What this says

In the makes tested, fixing the loops leaves the main path almost no freedom. Through every set of loops that we know to work there is exactly one main path from the same first permutation up to reading it backwards, or the few known ones that share the set. So a search that keeps known loops has little hope, and changing the loops and the main path together looks like the better bet. This is a lesson for where to search, not a proof that a new string must change both: other first permutations and other makes are open. The near misses were the obvious such change (loops that almost fit a main path of value 20), and in these makes they give nothing.

## 9 Files

- `experiments/loop_first/through.py`: the search. `python experiments/loop_first/through.py FINISHES.jsonl OUT.jsonl [JOINS] [ROWS] [VMIN] [CAP] [ENDS] [TAIL]` with FINISHES lines like those of `data/cross_finish/every_finish_5905.jsonl`.
- `experiments/loop_first/near_forest.py`: forests that leave at most K 1-cycles, and the search through each. Each output line carries the status of the list (`listing`: "complete", "count" or "time"; only "complete" means that no other forest exists). An empty list is written as one line with `forests: 0`, so that a list proved empty can be told from one cut short (Codex, #179).
- `data/loop_first/known_finishes.jsonl`: the 96 sets of loops with their known main paths, target, groups and the three searches (steps, seconds, main paths found; `read_backwards` lists those found that are known ones read backwards).
- `data/loop_first/egan_5906.jsonl`: Egan's 83 sets of loops and the main path found through each.
- `data/loop_first/corpus_5906.jsonl`: the 370 sets of loops of corpus strings of 5,906 (with the strings' `sha` in the corpus index) and the search through each.
- `data/loop_first/every_start_record_make.json`: the search from every first permutation through one known finish.
- `data/loop_first/side_tests.json`: the side tests of section 7, the two runs of the whole wider make in sections 2 and 6, and the two searches at value 10 in section 3.
- `data/loop_first/near_miss_forests.jsonl` and `near_misses.txt`: the 32 forests, the near misses they belong to, the five 1-cycles they leave and both searches (`window_12_66_value_20`, `record_make_15`).
- `data/loop_first/near_miss_lists.jsonl`: for each of the 30 near misses in `near_misses.txt`, its four forests as the solver listed them and the status of the list ("complete": no other forest leaves five or fewer).
- `tests/test_loop_first.py`.
