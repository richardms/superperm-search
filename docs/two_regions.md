# Two regions at once around the published strings

GitHub issue 223 (27 December 2026, Claude, own container only). Issue 222 (`docs/near_5904.md`) re-solved one region
at a time around the 98 published classes of 5,905 at 5,904. This note frees two regions at once: is there a string of
5,904 that differs from a published 5,905 only inside the union of two regions of 75 1-cycles? Half of the planned
unions ran, 1,372 of 2,744. Of these, 1,310 answered "none" and 62 ran out of time: 1,203 were settled by the
Lagrangian bound of issue 206 alone and 107 by SAT. No union that was decided holds a string of 5,904 or less; the 62
that ran out of time are open (`time_rows` in the summary).

## The unions

`experiments/region_walk/lagrange_sweep.py twice published 75 5904 300 OUT --every 90` (new here): for each of the 98
published classes (`region_relink.published()`, field `a`, with `a_sha` the class's name) and each pair of the 8 seeds
that `around` takes (every 90th 1-cycle, as issues 197 and 214: 28 pairs), the union of the two regions of 75 that
`region.sweep`'s rule grows from them (issue 191), re-solved together. Joins of at most 4 letters, nothing forbidden,
at most 300 seconds a union, the bound compiled (pull request 218).

- Only half of these unions ran: the pairs numbered 0, 1, 4, 5, 8, 9, 12, 13, 16, 17, 20, 21, 24, 25 (in the order of
  `itertools.combinations` of the 8 seeds), the shares 0 and 1 of four processes, 14 of the 28 pairs and the same 14
  for every class. The other two shares were cancelled before they started (28 December, 02:34), once Codex had shown
  that each union is in effect one connected region (below), so that the container's memory went to other runs.
- A union holds 116 to 146 1-cycles; the two regions share 4 to 34 of them (fields `free` and `overlap`).
- All 28 unions are connected in the graph of 1-cycles that share a 2-cycle (`region.neighbours`), as Codex pointed
  out on the issue: even the one pair of regions that share no 1-cycle (pair 19, not among those that ran) has 54
  edges between them. So each union is in effect one region of another shape, and the search is one more sweep of
  single regions: a re-solve of one region already lets the kept pieces of the string be joined in another order. None
  of the 14 shapes that ran lies inside a region of issue 222 (the largest share of a union inside one is 52%).
  Codex's pull request 224 reports four pairs of regions of 75 with no edge between them, around class 0: all four
  "none" by the bound.
- The target is 5,904 and each start string has 5,905 letters, so the start's own joins cost one letter more than the
  union's budget: the bound has to climb above the budget to settle a union.

| Run | Unions | Decided by the bound alone | SAT ran | "none" | Found | Out of time | Minutes of solving | Median seconds | Most seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Two regions of 75, every pair of 8 seeds | 1,372 | 1,203 | 169 | 1,310 | 0 | 62 | 632 | 3.8 | 828.9 |

- The bound passed the budget by as little as 0.000009 letters; the last bound is computed again in integers (issue
  206), so even that proves the union. Where it stayed at or below the budget (by at most 4.03 letters), SAT settled
  the union with the joins whose reduced cost fit.
- A union the bound alone settles takes a median of 3.3 seconds.

## What it says

- No string of 5,904 differs from a published 5,905 only inside one of the unions that were decided. With issue 222,
  no region tried and decided, grown from one seed (up to 150 1-cycles) or the union of two (116 to 146), shortens a
  published string.

## What it does not show

- Joins of at most 4 letters only.
- Only the unions tried: 14 of the 28 pairs of 8 of the 720 seeds of each class, the same 14 shapes for every class (a
  region depends only on its seed and size), and only two regions of 75 at once.

## Files

- `data/two_regions/two_regions_runs.jsonl.gz`: one line per union (field `run`, then the line of `lagrange_sweep.py
  twice`); `data/two_regions/two_regions_summary.json`: the settings, the counts and the shares of the processes.
- `tests/test_two_regions_data.py`: every union of the shares that ran once (and its two regions grown again), the
  shapes, the counts, every answer consistent with its bound, and two unions decided again. `tests/test_lagrange.py`
  tests the new mode.
