# The price bound: an idea from the 5,902 proof, tried on the long main paths

**In short.** A public [Lean proof](https://github.com/slippylolo/superpermutation-seven) that seven symbols need at least 5,902 letters rules out partial main paths with prices taken from a linear program. We tried the same idea on our 74-row search ([long main paths](long_paths.md)). The bound is sound and it cuts three to five times as many steps in one branch, but the prices cost as much time as they save. The 74-row search stays as it is. Nothing in the list of results changes.

## 1 What carries over from the proof

A string of 5,764 + C letters is a main path with whole 2-cycles ("loops") hung on it, and C = rows + letters of joins beyond three + loops. The proof fixes C at 137 (5,901 letters). Its starts, its budgets and its 1,564,281 cases all use that number, so none of them says anything about 5,902, 5,903 or 5,904. Only the method carries over.

## 2 The bound

Below a partial main path every free 1-cycle must still be covered by a row or a loop. Give each 1-cycle a worth, each state (arrangement) a potential, each 2-cycle a price for its room and each further row a price. If no row and no loop is worth more than it costs, the worths of the free 1-cycles, less the prices, add up to a lower bound on the cost still to come. Two facts make it cheap to use:

- Prices that are valid for one partial main path are valid for everything below it.
- From one row to the next the bound changes by a few table reads (`zat` in `longpaths.cpp`).

`experiments/long_paths/weights.py` solves the program with HiGHS, chooses prices that are best on average at a sample of partial main paths further down, recomputes every inequality, and writes them. `longpaths` reads them with `PRE` and `PRICE`. It cuts where the bound is above 140 (5,904 letters). These options are off by default, and the search without them takes exactly the same steps as before.

## 3 Controls

- The main path of 70 rows of a known string of 5,905 letters costs 141. Prices made at 20 and 40 of its rows reach 141.0 and never more, in Python and in the C++ program (`tests/test_price_bound.py`).
- The list without prices takes the documented 2,124,610 steps at 50 rows.
- Every finished run on the branch below lists the same 82 main paths, with and without prices.

The prices are floating-point numbers checked to 1e-9. That is enough for a trial. A claim that a list is complete would need whole-number prices, as the proof has.

## 4 What it gains

One branch of 20 rows, `6666[4321]6664666466466646`, searched to 74 rows. It is the hard part of a sample: 606 of the 650 million steps of 2,307 branches.

| prices made at | steps | seconds, prices included |
|---|---:|---:|
| none | 606 million | 176 |
| 24 rows | 387 million | 177 |
| 28 rows | not kept | 197 |
| where a branch turns out large | 416 million | 195 |

- Prices made at 20 rows or fewer cut almost nothing (0 to 18% of the steps). At 24 to 32 rows they cut 10 to 90%.
- In one branch of 24 rows the steps fell 3.1 times at 66 rows, 3.6 times at 70 and 4.9 times at 74 (settings differed a little), so the gain grows slowly with the length.
- One set of prices takes 3 to 7 seconds, in which the lister does 10 to 25 million steps.

These are single runs on a shared container, on one branch. They show that there is no large gain at 74 rows. They do not show what happens at 76.

## 5 What is left

Cheaper prices (starting each program from the last solution, or sharing prices between similar branches) could make this pay at 76 rows and more. Expect a fixed factor.

Needs `highspy`, `scipy` and `numba` beside the usual packages.
