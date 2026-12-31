# From the strings of 5,907 inside the gap in M: region re-solves, symbol reinsertion and a middle laid anew

GitHub issue 287 (29 December 2026, Claude, own container only). Tools: `experiments/price_walk/price_walk.py` (issue 140), `experiments/symbol_reinsert/reinsert.py` (issue 182, with `fewer` added here), `experiments/between_ends/mid_relay.py` and `experiments/gap_moves/starts.py` (both new). Data: `data/gap_moves/`. Tests: `tests/test_gap_moves.py`, `tests/test_gap_moves_data.py`.

The walk down from the record's side (issue 277, `docs/gap_walk.md`) and the walk up from the price walks' strings (issue 283, `docs/gap_up.md`) found 55 working main paths of 5,907 with M below 300 (M is the number of 1-cycles on the main path): M 280 to 295, inside the gap in M (200 to 299), where no stored string of 5,906 is: on the record's side the stored strings of 5,906 begin at M 315 (on Egan's side they end at M 160). Three exact moves from one string of each: do they go deeper into the gap at 5,907, or give a string of 5,906 below M 315?

In short: none of these moves found a new string, a 5,907 string with M below 280, or a 5,906 string with M below 315. Symbol reinsertion and the middle re-lay did recover previously stored 5,906 strings. The 116 region searches that ran out of time remain unresolved.

- **Price walks** (exact region re-solves of issue 140) at two prices: 55 walks at D 4, MU 1 (cost 4 L + Y) and 19 at D 1, MU 0 (the length), 14,800 regions in all. 47 of the 55 walks at the first price moved, 70 steps in all, every one at 5,907 and to a lower M; the 17 strings they reached (5,907 at M 280: 1, M 285: 6, M 290: 10) are all stored already, in `data/gap_up` or `data/gap_walk`. At the second price no region gave a shorter string (3,767 "none", 33 out of time).
- **Symbol reinsertion** (issue 182): each of the 7 symbols taken out of each start and put back in the fewest places, 385 cases. 355 already have the fewest copies (proved). 30 can lose one copy (symbol 1: 3, symbol 6: 22, symbol 7: 5): each of them has exactly two such placements (complete lists) and none with two copies fewer (proved). They give 14 different strings of 5,906 (M 315: 2, M 320: 7, M 325: 5), all already in `data/menu`.
- **Middle laid anew** (new): every window of at most 6 rows inside the main path laid anew by 1 to 8 rows one letter shorter, the rows after it laid again: 11,335 main paths laid, 4,582 different (M 275 to 335, 1,201 below M 315). All are dead but 2, which work and are stored already (M 315 in `data/gap_walk` and `data/menu`; M 320 in `data/gap_walk` and `data/menu`).

So from these strings the gap in M stays as it was: 5,907 down to M 280, and 5,906 on the record's side only from M 315.

## The starts

One string of each working main path of 5,907 with M below 300 in `data/gap_walk` and `data/gap_up`: the one its first finish spells, in the canonical form of `region_novel.canon`. Start I is the I-th of them in the order `price_walk.py` reads a file (`family_relink.family`); every file here names the starts by I. The M of each start in the census reading (`gather.main_path_of`, the lower M of the two directions) is the M of its stored main path and of its string in the region model (720 - 5 X).

| M | 280 | 285 | 290 | 295 |
|---|---:|---:|---:|---:|
| Starts | 1 | 3 | 14 | 37 |
| from `data/gap_walk` | 1 | 3 | 13 | 34 |
| from `data/gap_up` | 0 | 0 | 1 | 3 |

## What was run

`python experiments/gap_moves/starts.py starts.txt routes.txt` writes the starts' strings (in the order of the source files) and their stored routes (in the order of I).

**Price walks.** `price_walk.py starts.txt:I 4 1 80 60 200 SEED OUT --loops 82:104 --card kmtotalizer` with SEED 2870 + I, on every start, and the same with `1 0` and SEED 2970 + I on the 18 starts with M up to 290 (and on one more, start 1 at M 295, which ended before the walks were stopped): 200 regions of 80 1-cycles, 60 seconds a region, the loops kept from 82 to 104 (M 200 to 310). A step is taken when a region holds a route at least one cheaper at the walk's price. At the first price a join of k letters costs 4 k + max(0, k - 2), so the cost is 4 L + Y (Y: the letters of joins beyond two), and at the same length one letter of Y fewer is 5 1-cycles fewer on the main path: the walk can go deeper into the gap at 5,907. At the second price the cost is the length, so the walk stands on its start until a region holds a shorter string. From a start at M 295 a string of 5,906 below M 315 has at most 2 more in Y, so it is cheaper at the first price too: while a walk from one of the 37 starts at M 295 stood on its start, no region that held such a string could answer "none". So the second price was meant only for the starts with M up to 290.

| Price | Cost | Starts | Regions | Steps taken | "none" | Out of time | Walks that moved | Lowest end M | Shortest end |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| D 4, MU 1 | 4 L + Y | 55 | 11,000 | 70 | 10,847 | 83 | 47 | 280 | 5,907 |
| D 1, MU 0 | L | 19 | 3,800 | 0 | 3,767 | 33 | 0 | 280 | 5,907 |

Where the walks at the first price ended:

| Start M \ end M | 280 | 290 | 295 |
|---|---:|---:|---:|
| 280 | 1 |  |  |
| 285 | 3 |  |  |
| 290 | 8 | 6 |  |
| 295 | 8 | 28 | 1 |

**Symbol reinsertion.** `reinsert.py fewest START_FILE "" 120` on each start (every symbol, 120 seconds a case; 4,975 seconds in all), then `reinsert.py fewer START_FILE Z 600 20` on each case with a placement of fewer copies, which lists every such placement (normalized: at most one copy in each gap of the string without the symbol) and asks the solver whether one with two copies fewer exists.

| Symbol | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fewest copies already (proved) | 52 | 55 | 55 | 55 | 55 | 33 | 50 |
| One copy fewer | 3 | 0 | 0 | 0 | 0 | 22 | 5 |

**Middle laid anew.** `mid_relay.py routes.txt 6 8 5 all3 10000 60 OUT`: for every window of rows a to b - 1 (b - a at most 6, never the first or the last row), the rows before it are kept, every run of 1 to 8 rows is laid from where they end with the value of the window plus 5 (one letter shorter) and the five joins of three letters, and the rows after the window are laid again from where the new run ends, with their sizes and joins, so that they can visit other 1-cycles. Each main path that lays without meeting a 1-cycle twice is counted once (`extend.ident`) and decided by `settle` (10,000 nodes) and, where that stops, the SAT finisher (60 seconds). Every one was decided: 4,498 dead by `settle`, 82 by the SAT finisher, 1 working by `settle`, 1 by the SAT finisher. Since the rows after the window are laid again as a word, few windows lay away from the ends: of the 11,335 main paths laid, 10,683 differ from their start within 2 rows of an end and 76 only 12 or more rows from both ends.

The different main paths laid, by M:

| M | 275 | 280 | 285 | 290 | 295 | 300 | 305 | 310 | 315 | 320 | 325 | 330 | 335 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Main paths | 4 | 15 | 24 | 40 | 106 | 227 | 329 | 456 | 578 | 693 | 966 | 1,107 | 37 |

## Files

- `gap_moves_summary.json`: the starts by M; the walks (runs, regions, steps, "none", out of time, the shortest and the lowest M any walk visited, the strings reached by length and M and the folders that hold them); the reinsertion (cases, results by symbol, the strings listed by M and the folders that hold them); the middle laid anew (settings, laid, different, below M 315, by M, verdicts, the working ones and the folders that hold them).
- `starts.jsonl`: I, M, length, X, Y, joins of four letters, source folder of each start.
- `walk_runs.jsonl`: each walk: run (`d4_I`, `d1_I`), start I, D, MU, start and end length and M, steps, "found", "none", "time".
- `walks.jsonl.gz`: every line the walks wrote (the settings line and one line a region, as `price_walk.py` writes them, with `run`), without the strings: a step's string is stored in `data/gap_walk` or `data/gap_up`.
- `reinsert.jsonl.gz`: each case (start I, symbol, copies, result, seconds); a case with fewer copies adds the new length, the list's status, how many it listed, their M and whether two copies fewer is possible.
- `mid_relay_runs.jsonl`: for each start, how many main paths were laid from it and their verdicts.

No string is stored here: every string a move reached is in another folder of `data/`, and nothing was added to `data/corpus/`.
