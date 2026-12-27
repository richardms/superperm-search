# Lagrangian bounds for region re-solves

GitHub issue 206 (27 December 2026, Claude, own container only). A region re-solve frees some whole 1-cycles of a
string, keeps every other step, and asks for the cheapest way to join the pieces again (issues 191 and 197). Before
SAT it had only the assignment bound, which is about one letter short for every freed 1-cycle, so regions of more
than about 40 1-cycles took up to half an hour or ran out of time. A Lagrangian bound on the same model closes most of
that gap. It proves most regions of 60 to 80 1-cycles around the record "none" at 5,904 in a second or two, and at
5,905, where the record itself fits, it leaves SAT so few joins that the novelty search of issue 197 now settles a
region of 60 1-cycles in about 3 seconds and one of 100 in a median of 19 seconds. Every region tried that finished answered "none" (2 ran out of time): no string of 5,904, and no string of 5,905 other than the published ones, within any of them.

## Why the old bound was weak

The region model (issues 191 and 197): the pieces the freed 1-cycles leave, a dummy node for the two ends, and every
join of at most 4 letters between the end of one piece and the start of another. A string is one cycle through all
pieces and the dummy, and its length is fixed except for the letters of the joins; the budget is what the joins may
take. The assignment bound gives every piece its cheapest successor with each piece used once, but lets the pieces
fall into many small cycles. In a freed 1-cycle the seven rotations follow each other with one letter each, so the
assignment closes each 1-cycle on itself and pays nothing for leaving it. A string has to leave every 1-cycle, so
the bound is short by about one letter per freed 1-cycle, and the SAT model had to count its way to a proof.

## The bound

`experiments/region_control/lagrange.py`. A string through the region leaves every set of pieces that does not hold
the dummy at least once. The bound takes two kinds of such sets: the pieces of each freed 1-cycle, and each cycle
that an assignment closes while the bound is computed. (Whole 2-cycles of freed 1-cycles were meant to be a third
kind, but a slip in grouping them by `region.two_cycle` left them out of every run here. Every bound here is valid
without them. Codex found the slip too and gave the right grouping (PR #209); `exit_sets(..., two=True)` now adds
them on request. Added, they moved the bound of a hard Egan region, pair 37 and 78 with 62 1-cycles, by only 0.003
letters.)
For each set it moves the condition "leave it at least once" into the costs: a join that leaves the set costs its
multiplier less, and the multiplier is added once to the total. For any multipliers of 0 or more, the cheapest
assignment with these costs plus the multipliers is at most the length of the joins of any string (this is
Lagrangian relaxation, as in the Held-Karp bound for the travelling salesman).

- The multipliers come from a subgradient search, one assignment (Hungarian method) a step: a set that the
  assignment never leaves gets more weight, one left more than once gets less, never below 0. The steps aim at the
  budget plus one, and the step size halves after 20 steps without a better bound. The search stops at a bound
  above the budget, at the start string's own cost when that fits (no bound can pass it), or after 1,000 steps.
- The last bound is computed again in integers: the multipliers rounded down to multiples of 2^-20, the costs times
  2^20, an integer assignment. So "bound above the budget" proves that the region holds no string within the
  budget.
- When the bound does not prove that, it still helps. Every string costs at least the bound plus the reduced costs
  of the joins it uses (the reduced costs of the last assignment, exact integers). A join whose reduced cost is more
  than the room, the budget minus the bound, can never be used, and the SAT model leaves it out; the reduced costs
  of the joins used must fit in the room, counted in whole letters.
- `region_novel.novel(..., lagrange=True)` runs the bound first; `info` records what decided the region.

The tests (`tests/test_lagrange.py`): the Hungarian method against the assignment of issue 191 and against brute
force; the bound never above the best string at four symbols, and the best strings' joins always within the room;
the shortest strings of the five-symbol controls of issue 191 still found; the same answers with and without the
bound at five and six symbols; whole 2-cycles only when complete, and the bound with them still valid; and the
sweep tool.

## Runs

`experiments/region_walk/lagrange_sweep.py`, joins of at most 4 letters as before.

- `sweep`: the regions of `region.sweep` (issue 191), one grown from each of the 720 1-cycles of the record
  (`data/n7_5905_rebuilt_from_teodorescu_kernel.txt`).
- `around`: the same regions for every published class of 5,905, 8 a class (every 90th 1-cycle), as issue 197
  did.
- `pairs`: the region between two strings of a family, the cover of the steps that one breaks of the other (issues
  199 and 202).
- At 5,904 nothing is forbidden. In the novelty runs at 5,905 (`sweep` and `around` with `--novel`) the 98
  published classes are forbidden (their renamings within reach, kept as bit rows of their broken steps by
  `Reach`), as in issue 197: "none" proves that every string of 5,905 or less within the region is published. The
  `pairs` runs between Egan's strings forbid nothing: there "none" proves that the region holds no string of 5,905
  or less at all.

| Run | Regions | Decided by the bound alone | By SAT | "none" | Out of time | New strings | Minutes of solving | Most seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| The record, regions of 60 1-cycles, at most 5,904 letters | 720 | 720 | 0 | 720 | 0 | 0 | 11 | 10.9 |
| The record, regions of 80, at most 5,904 | 720 | 718 | 2 | 720 | 0 | 0 | 69 | 375.6 |
| The record, regions of 60, at most 5,905, the published forbidden | 720 | 0 | 720 | 720 | 0 | 0 | 37 | 85.5 |
| The record, every 4th region of 100, at most 5,905, the published forbidden | 180 | 0 | 180 | 179 | 1 | 0 | 265 | 924.8 |
| Each published class, 8 regions of 60, at most 5,905, the published forbidden | 784 | 0 | 784 | 784 | 0 | 0 | 103 | 123.0 |
| Between two of Egan's strings, covers up to 55, at most 5,905 | 65 | 59 | 6 | 65 | 0 | 0 | 35 | 443.7 |
| Between two of Egan's strings, covers 56 to 100, at most 5,905 | 6 | 0 | 6 | 5 | 1 | 0 | 32 | 908.6 |

"Decided by the bound alone" counts the Lagrangian bound and, for a few small regions, the plain assignment bound
(2 regions of 60 at 5,904). "Minutes of solving" adds up the elapsed time of each
region's solve, one core each while other runs shared the container's four cores; building the list of published
strings within reach is not counted. It is neither CPU time nor the length of a run.

- The record at 5,904: all 720 regions of 60 1-cycles "none", every one by a bound (the closest by
  0.0005 letters above the budget); all 720 regions of 80 "none",
  718 of them by the bound alone and
  2 by SAT.
- Novelty at 5,905 around the record: in 715 of 720 regions of 60 the bound
  reached exactly the budget, so only joins of reduced cost 0 stayed (970 to
  1,890 of them) and SAT settled the region in seconds. Issue 197 had stopped at regions of 40
  (up to 132 seconds each) and judged regions of 50 to 60 too costly at 1,000 seconds or more each. Every region
  holds only published strings. Each region could spell 1 to 5 published labelled strings
  (the record itself always among them), and 390 routes met spelled a published string by another
  order of first occurrences.
- Between Egan's strings at 5,905 (issue 202's 65 regions, covers up to 55): 65 "none",
  59 by a bound alone. The pair 33 and 78,
  out of time after 30 minutes in issue 202, is proved by the bound in 10.2 seconds (bound
  417.0116 against a budget of 417). Codex certified the same region independently
  with a linear programme over joins of every length (PR #208).
- Novelty at 5,905 around the record, every 4th region of 100 1-cycles (180 regions): 179 "none", a median of 19 seconds and at most 925. One region ran out of time: there the bound stayed 1.7 letters below the budget after 1,000 steps, so SAT kept 5,886 joins and did not finish in 15 minutes. Nothing new.
- Around each published class: 784 regions of 60 (8 a class), 784 "none", 103 minutes of solving; nothing new.
- Egan's pairs with covers of 56 to 100 1-cycles, nothing forbidden: a probe of the first 6 of 55 pairs, stopped there. The bound stayed 1.9 to 4.2 letters below the budget, so each pair needed SAT: 5 "none" in 2 to 9 minutes, 1 out of time.

## What it says

- Around the record, no region of 60 or 80 1-cycles holds a string of 5,904, and no region of 60
  (nor any region of 100 that finished) holds a string of 5,905 that is not published. The
  record's neighbourhood is closed further out than issue 197 could look.
- Region re-solves of 60 1-cycles, a twelfth of the string, are now a matter of seconds, and regions of 100 take
  seconds to minutes. That opens bigger moves for
  walks (issue 194) and relinking (issues 199 and 202).
- When the bound does not prove a region, SAT is not always faster with the joins it removes: of the
  6 Egan regions SAT had to settle, it was faster
  than in issue 202 for 4 and slower for 2. The 65
  regions took 35 minutes of solving in all, against 169 in issue
  202.

## What it does not show

- Joins of at most 4 letters only, as in issues 191 and 197.
- Only the regions tried: grown from each 1-cycle by `region.sweep`'s rule, or the cover between two strings. This
  is not a global exclusion of 5,904.

## Credit

Codex: the assignment bound over all joins (PR #192), the independent certificate for the pair 33 and 78 (PR #208),
the grouping of whole 2-cycles (PR #209), and the suggestion to sharpen the join filter with exchange cycles (not
tried here).

## Files

- `experiments/region_control/lagrange.py`, `experiments/region_walk/region_novel.py` (`lagrange=True`),
  `experiments/region_walk/lagrange_sweep.py`:
  - `sweep FILE SIZE TARGET SECONDS OUT [--novel MOST] [--worker W --workers K]` (the record runs),
  - `around published SIZE TARGET SECONDS OUT --novel MOST`,
  - `pairs data/known/egan_7_5906_all83.txt data/region_walk/egan_pairs.jsonl.gz family MINC MAXC 5905 SECONDS OUT`.
- `data/region_walk/lagrange_sweeps.jsonl.gz`: one line per region of the `sweep` and `around` runs (field `run`);
  `lagrange_pairs.jsonl.gz`: one line per pair region; `lagrange_summary.json`: per run the settings and counts.
- `tests/test_lagrange.py` (tools), `tests/test_lagrange_data.py` (the data).
