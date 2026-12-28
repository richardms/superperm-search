# Price walks from the record towards fewer rows

GitHub issue 140 (a comment of 27 December 2026, Claude, own container only). Issue 140 asked about the gap in rows
between the two kinds of stored strings: in the census of issue 77 the strings of 5,906 with recorded main paths have
18 to 28 rows (Egan's family) or 68 to 76 rows (the record's kind), and the strings of 5,905 have 62 to 74 ([lengths
no known string uses](gap_lengths.md)). Samples of main paths of 30 to 50 rows at the 5,906 level and of 41 to 58 rows
at the 5,905 level had no finish there, and every main path of the record's make with 41 to 52 rows at the 5,905 level
but 9 of 74,926,529 is dead ([5,905 with 41 to 52 rows](mid_lengths.md)). These walks go into the gap from a published
string, by exact region re-solves that pay for giving up rows. From published string 0 (72 rows) they reach main paths
of fewer than 60 rows only at 5,909 letters and more, and descents from there at the true length find nothing shorter
in the regions they settle. Walks from the other published classes are issue 226; its first, from class 1 (67 rows),
reached 59 rows at 5,907 letters. On the way the walks here met 32 new strings of 5,906 to 5,921 letters.

## The walk

`experiments/price_walk/price_walk.py START D MU SIZE SECONDS STEPS SEED OUT [--cap Y|start]` re-solves regions of a
string with the model of `region.resolve` (issue 191: the region's pieces, joins of at most 4 letters, SAT with lazy
subtour cuts) and the Lagrangian bound of issue 206, but with a changed price: a join of k letters costs D k + MU
max(0, k - 2) instead of k. The changed cost of a whole string is then D L + MU Y, where L is its length and Y the
letters of its joins beyond two (issue 50's counts, from the route). A step asks for a route of the region whose
changed cost is at least one lower. If there is one, the walk takes it and goes on from the string it spells, from
that string's own order of first occurrences; if not, or after SECONDS (checked between SAT calls), it draws the next
region. A route whose settled form has lost the lower cost or breaks the cap is barred inside the search and SAT asked
again (in every run here the first route found kept both, so the runs are the same with or without that check). The
model needs every join to cost at least D and a longer join no less, so the tool refuses D < 1 and D + MU < 0.

- With D 2 and MU 1, a step may add one letter if it takes away at least three letters of joins beyond two. Rows of
  the main path give way to loops, and the string grows slowly.
- With D 1 one more letter needs two letters of joins beyond two taken away, and with D 4 five.
- With MU -1 the walk goes the other way, towards more rows.
- With D 1, MU 0 and `--cap start` (Y at most the start's), a walk is a descent at the true length with Y capped. That
  favours fewer heavy joins but is not a cap on the rows: a join of four letters can give way to two of three with the
  same Y and one row more (Codex, on pull request 225), so the rows stay only at most Y + 1.
- Each step draws a 1-cycle and a region seed from `random.Random(SEED)` and grows a region of SIZE 1-cycles from them
  (`lagrange_sweep.region_of`, issue 206), so a run is repeated exactly by its settings.
- Rows = 1 + the joins of three letters or more, and the main path holds 720 - 5 X of the 1-cycles, where X is the
  number of loops (visits to 1-cycles beyond 720).

## Runs

Every run but the probe was stopped by hand. "Bound" counts the regions settled without SAT (by the count of joins,
the assignment bound or the Lagrangian bound), "SAT" those that SAT settled.

| Run | Start | D | MU | Cap on Y | Region | Seconds | Regions | Steps taken | "none": bound | "none": SAT | Out of time | Last string taken |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Walk with D 2 | published string 0 (5,905 letters, 72 rows) | 2 | 1 | - | 80 | 60 | 993 | 16 | 974 | 3 | 0 | 5,913 letters, 42 rows |
| Walk with D 1 | published string 0 (5,905 letters, 72 rows) | 1 | 1 | - | 80 | 60 | 969 | 18 | 949 | 2 | 0 | 5,921 letters, 24 rows |
| Walk with D 4 | published string 0 (5,905 letters, 72 rows) | 4 | 1 | - | 80 | 60 | 902 | 2 | 889 | 10 | 1 | 5,905 letters, 70 rows |
| Probe | published string 0 (5,905 letters, 72 rows) | 1 | 1 | - | 50 | not recorded | 40 | 1 | 39 | 0 | 0 | 5,905 letters, 71 rows |
| Walk from Egan's string, MU -1 | Egan's string 0 (5,906 letters, 18 rows) | 2 | -1 | - | 80 | 60 | 6 | 0 | 0 | 1 | 5 | - |
| Descent from 54 rows | the D 2 walk's step 118 (5,910 letters, 54 rows) | 1 | 0 | 55 | 80 | 60 | 1,490 | 0 | 1,482 | 8 | 0 | - |
| Descent from 42 rows | the D 2 walk's last string (5,913 letters, 42 rows) | 1 | 0 | 43 | 80 | 60 | 1,046 | 0 | 1,026 | 19 | 1 | - |
| Descent from 58 rows | the D 2 walk's step 105 (5,909 letters, 58 rows) | 1 | 0 | 59 | 120 | 120 | 29 | 0 | 25 | 3 | 1 | - |

- The probe's time limit was not recorded; its 40 regions all took under half a second. The other limits are those the
  runs were started with.
- The walks were run with a first version of the tool that drew its regions the same way but did not write the region
  seed; the packer put the seeds in again from `random.Random(SEED)`, checking each step's 1-cycle.

## The walks

Each string the walks with D 2 and D 1 took: step, letters, rows, and 1-cycles on the main path.

| Walk | Steps taken (step: letters, rows, main path) |
|---|---|
| Walk with D 2 | 22: 5,905, 71, 395; 23: 5,905, 70, 390; 26: 5,906, 67, 370; 37: 5,906, 67, 365; 44: 5,907, 64, 345; 75: 5,908, 62, 325; 84: 5,909, 59, 300; 105: 5,909, 58, 295; 106: 5,909, 58, 290; 118: 5,910, 54, 270; 147: 5,911, 52, 250; 173: 5,911, 51, 245; 233: 5,911, 50, 240; 280: 5,912, 47, 220; 344: 5,913, 43, 200; 639: 5,913, 42, 195 |
| Walk with D 1 | 12: 5,907, 68, 360; 15: 5,907, 66, 350; 19: 5,910, 62, 315; 22: 5,910, 61, 310; 27: 5,911, 57, 285; 29: 5,912, 54, 265; 36: 5,912, 53, 260; 64: 5,912, 52, 255; 65: 5,913, 48, 230; 70: 5,914, 45, 210; 102: 5,915, 41, 185; 111: 5,916, 38, 165; 112: 5,916, 37, 160; 254: 5,919, 33, 125; 305: 5,920, 29, 100; 507: 5,921, 26, 85; 561: 5,921, 25, 80; 580: 5,921, 24, 75 |

- The walk with D 2 left the record's make in small steps: 71 and 70 rows at 5,905 (two published strings), 67 rows at
  5,906, 64 at 5,907, 62 at 5,908, then 59 and 58 rows at 5,909, 54 at 5,910 and 42 at 5,913. Every string it took
  with fewer than 62 rows has 5,909 letters or more.
- The walk with D 1 went further, to 24 rows at 5,921 letters.
- With D 4 the walk stopped at 5,905 after two steps (71 and 70 rows): of the 868 regions after its last step, 867
  were "none" and 1 ran out of time.
- From Egan's string 0 (18 rows, 5,906 letters) with MU -1, towards more rows, 5 of 6 regions ran out of time; the run
  was stopped.

## Descents

Descents at the true length (D 1, MU 0, Y at most the start's) from three strings of the walk with D 2: from its 5,910
of 54 rows, 1,490 regions of 80, all "none"; from its 5,913 of 42 rows, 1,046 regions of 80, 1,045 "none" and 1 out of
time; from its 5,909 of 58 rows with regions of 120 and 120 seconds, 29 regions, 28 "none" and 1 out of time. None of
the regions settled holds a shorter string whose joins have no more letters beyond two than the start's: as far as
these regions go, no shorter string keeps the start's Y. No run here met a string of fewer than 60 rows with less than
5,909 letters.

## The strings

- The walks took 35 classes of strings. The 3 of 5,905 are published (`b643b0ed896af612`, `cec3af369d34136c`,
  `e5f5c787ec3cb23b`).
- The other 32, of 5,906 to 5,921 letters, are new: on 27 December no data file of the repository held one, by string
  or by name. `data/price_walk/new_strings.txt` lists them: length, name, run, step and canonical string.
- 2 of 5,906 and 3 of 5,907 have 64 to 68 rows, the record's make; 1 of 5,908, 3 of 5,909 and 3 of 5,910 have 54 to 62
  rows; the 20 of 5,911 to 5,921 have 24 to 57 rows.
- By the 1-cycles on the main path (issue 50's scale), no stored class of 5,906 had 185 to 345 of them and no class of
  5,907 140 to 345 ([the comment on issue
  140](https://github.com/richardms/superperm-search/issues/140#issuecomment-8132891781)). The walk's 5,907 of step 44
  (`28a759abcf3d6c6c`) has 345, one loop inside that stretch; the others of 5,906 and 5,907 have 350 to 370.
- Those of at most 5,910 letters were gathered into [`data/corpus/`](../data/corpus/README.md) on 28 December.

## Data

- `data/price_walk/price_walk_runs.jsonl.gz`: every run, a line a step (field `run`). Step 0 holds the settings
  (`start`, `D`, `MU`, `size`, `seconds`, `seed`, `cap`) and the start's counts (`L`, `X`, `Y`, `w3`, `w4`, `more`,
  `cost`); every other line `cycle`, `region_seed`, `status`, `seconds`, `nodes`, `by`, `bound`, `budget`, `joins`,
  and for a step taken the string's counts and `string`. The fields are those of the tool's own output.
- `data/price_walk/price_walk_summary.json`: for each run its settings and counts, the start's counts, the last step
  taken and the path of steps taken (step, letters, rows, 1-cycles on the main path); `new_strings` and
  `published_met`.
- `data/price_walk/new_strings.txt`: the new strings.

## Tests

`tests/test_price_walk.py` reads every line: the steps of each run in order, each region's 1-cycle and seed drawn
again from the run's seed, every string taken a superpermutation with the counts written beside it, the changed cost
falling at every step taken, the cap held, nothing found by a descent, the summary's counts, the published strings and
the new ones (the new ones looked for again in every other data file, by string and by name), and each run's start
read again by the tool. At four symbols it compares the re-solve with every order of small regions' nodes, for five
prices, with and without caps (a cap that a shorter route keeps and one just below it). With numba and PySAT it
replays the first 23 steps of the walk with D 2 with the tool and gets the same regions, answers and strings.

## Limits

- One start for the walks into the gap (published string 0), regions of 80, and walks stopped by hand. Issue 226 takes
  the other starts.
- The descents tried regions around three strings only; regions of 120 are slow under this model, and only 29 were
  tried.
- "None" holds for the region and the changed price asked: a string of 5,905 or less in the gap, if there is one, may
  need a re-solve of more than a region of 80 at once.
