# The price bound: an idea from the 5,902 proof, tried on the long main paths

**In short.** A public [Lean proof](https://github.com/slippylolo/superpermutation-seven) that seven symbols need at least 5,902 letters rules out partial main paths with prices taken from a linear program. We tried the same idea on our 74-row search ([long main paths](long_paths.md)). The bound is sound and it cuts three to five times as many steps in one branch, but making the prices and finding the samples for them costs about as much time as they save. The 74-row search stays as it is. Nothing in the list of results changes.

## 1 What carries over from the proof

The model of both searches is a main path with whole 2-cycles ("loops") hung on it. Such a string has 5,764 + C letters, where C = rows + letters of joins beyond three + loops. The proof fixes C at 137 (5,901 letters). Its starts, its budgets and its 1,564,281 cases all use that number, so none of them says anything about 5,902, 5,903 or 5,904. Only the method carries over.

## 2 The bound

Below a partial main path every free 1-cycle must still be covered by a row or a loop. Give each 1-cycle a worth, each state (arrangement) a potential, each 2-cycle a price for its room and each further row a price. If no row and no loop is worth more than it costs, the worths of the free 1-cycles, less the prices, add up to a lower bound on the cost still to come. Two facts make it cheap to use:

- Prices that are valid for one partial main path are valid for everything below it.
- From one row to the next the bound changes by a few table reads (`zat` in `longpaths.cpp`).

`experiments/long_paths/weights.py` solves the program with HiGHS, chooses prices that are best on average at a sample of partial main paths further down, and turns them into whole numbers that meet every inequality exactly. `longpaths` reads them with `PRE` and `PRICE`, adds and compares in whole numbers, and cuts where the bound is above 140 (5,904 letters). It refuses prices made for another table, another beginning or another row limit, and a damaged file. These options are off by default, and the search without them takes exactly the same steps as before. A run that uses them leaves `OUT.trial.json` and never an ordinary receipt, so it cannot be collected as part of a full list. It refuses to write over the output of an ordinary run.

## 3 Controls

- The main path of 70 rows of a known string of 5,905 letters costs 141. Prices made at 20 and 40 of its rows come within 0.00001 of 141 and never above it, and the C++ program carries the same whole number as Python from row to row (`tests/test_price_bound.py`).
- Codex found weights that reach 141 exactly. In floating point the first version lost the known path at a limit of 141. That is why the prices are whole numbers now; the repair of the rounding is Codex's.
- The list without prices takes the documented 2,124,610 steps at 50 rows.
- Every finished run on the branch below lists the same 82 main paths, with and without prices.

A list made with prices would still be one program's word: the prices are checked by the program that makes them.

## 4 What it gains

One branch of 20 rows, `6666[4321]6664666466466646`, searched to 74 rows. It is the hard part of a sample: 606 of the 650 million steps of 2,307 branches.

| prices made at | steps | seconds, prices included |
|---|---:|---:|
| none | 606 million | 176 |
| 24 rows | 387 million | 177 |
| 28 rows | not kept | 197 |
| where a branch turns out large | 416 million | 195 |

These runs used the first version, and their seconds include finding the samples. With whole-number prices at 24 rows, the four largest parts of the branch (456 of the 606 million steps) took 215 million steps and 89 seconds with the prices, against 125 seconds without, and listed the same 74 main paths. That leaves out the cost of the samples, which came from the full runs. So even with free samples the whole branch would gain about a fifth.

- Prices made at 20 rows or fewer cut almost nothing (0 to 18% of the steps). At 24 to 32 rows they cut 10 to 90%.
- In one branch of 24 rows the steps fell 3.1 times at 66 rows, 3.6 times at 70 and 4.9 times at 74 (settings differed a little), so the gain grows slowly with the length.
- One set of prices takes 3 to 7 seconds, in which the lister does 10 to 25 million steps.

These are single runs on a shared container, on one branch. They show that there is no large gain at 74 rows. They do not show what happens at 76.

## 5 What is left

Cheaper prices (starting each program from the last solution, or sharing prices between similar branches) could make this pay at 76 rows and more. Expect a fixed factor.

Needs `highspy`, `scipy` and `numba` beside the usual packages.
