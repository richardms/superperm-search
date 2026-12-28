# Regions of 150 around Egan's family at 5,905

GitHub issue 232 (28 December 2026, Claude, own container only). Every known string of 5,905 is one construction
(issue 77), and the 980 new strings of issue 226's harvest keep its build (one symbol never hops in each). A second
family of 5,905, if there is one, could lie near Egan's family of 5,906, which is built otherwise: no joins of 4
letters, more loops, and in 39 of its 83 strings every symbol hops. Issue 214 (`docs/descent.md`) re-solved regions of
100 1-cycles around each of Egan's 83 strings at 5,905, all "none". This note does the same with regions of 150, half
as large again. Of the 664 regions, 498 answered "none" (330 settled by the Lagrangian bound of issue 206 alone, 168
by SAT) and 166 ran out of time; given 600 seconds, 15 of the 38 of these with at most 7,000 joins kept answered
"none" too. No region that was decided holds a string of 5,905 or less; 151 regions are open (the 166 `time_rows` of
run `egan_k150` in the summary, less the 15 that the retry settled).

## The regions

`experiments/region_walk/lagrange_sweep.py around data/known/egan_7_5906_all83.txt 150 5905 120 OUT --every 90 --card
kmtotalizer`: for each of Egan's 83 strings of 5,906 (`family_relink.family` order: field `a`, with `a_sha` the
string's name) the regions of `region.sweep` (issue 191) grown from every 90th 1-cycle, 8 a string, as issue 214 did
with regions of 100. Joins of at most 4 letters; nothing forbidden; at most 120 seconds of SAT a region; the bound
compiled (pull request 218).

- Issue 214's probe of regions of 150 with the plain bound took 275 seconds for one region and ran out of time on the
  other. The compiled bound settles most regions in seconds, and the budgets are encoded with the k-simplified modulo
  totalizer of issue 230 (`--card kmtotalizer`, pull request 231), which keeps the SAT model of a big region within
  memory; it gives the same answers as the encoding of the earlier runs.
- The target is 5,905 and each start has 5,906 letters, so the start's own joins cost one letter more than the
  region's budget: the bound has to climb above the budget to settle a region.
- Nothing is forbidden, so "none" proves that the region holds no string of 5,905 or less at all, published or not.

| Run | Regions | Decided by the bound alone | SAT ran | "none" | Found | Out of time | Minutes of solving | Median seconds | Most seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Regions of 150, every 90th 1-cycle (8 a string) | 664 | 330 | 334 | 498 | 0 | 166 | 560 | 25.6 | 298.4 |
| Probe before the sweep (4 of the same regions) | 4 | 2 | 2 | 3 | 0 | 1 | 3 | 19.5 | 132.1 |

- The bound passed the budget by as little as 0.000002 letters; the last bound is computed again in integers (issue
  206), so even that proves the region. Where it stayed at or below the budget (by at most 5.50 letters), SAT settled
  the region with the joins whose reduced cost fit, up to 6,269 joins.
- A region the bound alone settles takes a median of 4.9 seconds.

By seed 1-cycle (the same 8 for every string; a region depends only on its seed and size):

| Seed 1-cycle | "none" | Out of time |
|---|---:|---:|
| 1234567 | 48 | 35 |
| 1267345 | 53 | 30 |
| 1356247 | 79 | 4 |
| 1435267 | 69 | 14 |
| 1523467 | 55 | 28 |
| 1567234 | 50 | 33 |
| 1645237 | 64 | 19 |
| 1734256 | 80 | 3 |

## The regions out of time, again

Each region that ran out of time with at most 7,000 joins kept (38 of the 166), fewest joins first, was re-solved with
the same model and at most 600 seconds of SAT (run `retry_kmt_600` in the data, two processes): 15 answered "none" (up
to 6,389 joins) and 23 ran out of time again. The other 128, with more joins, were not tried again.

## What it says

- No string of 5,905 differs from one of Egan's strings of 5,906 only inside one of the regions of 150 that were tried
  and decided, nor (issue 214) inside one of the regions of 100. A second family of 5,905, if there is one, differs
  from each of Egan's strings in more than one such region, or in regions not tried or still open.

## What it does not show

- Joins of at most 4 letters only.
- Only the regions tried: 8 of the 720 seeds of each string, the same 8 shapes for every string.
- The regions that ran out of time again are open (151).

## Files

- `data/egan_150/egan_150_runs.jsonl.gz`: one line per region (field `run`, then the line of `lagrange_sweep.py`);
  `data/egan_150/egan_150_summary.json`: the settings, the counts and the shares of the processes.
- `tests/test_egan_150_data.py`: every region once, the counts, every answer consistent with its bound, the regions
  the retry took, and three regions decided again.
