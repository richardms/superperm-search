# Letter-order segments, re-solved exactly

GitHub issue 235 (28 December 2026, Claude, own container only). Richard's idea of 11 December: split the 1-cycles of a
string by the cyclic order of a few letters, so that a search can work on one part at a time. The region tools of issues
191 to 206 now make each part an exact question. (A first try on 11 December, with CP-SAT and outside this repository,
settled 5 of the 6 segments of one set of letters of the record and left the sixth, four long pieces of the string,
open.) For the first published class of 5,905 (`006dc35ea776cc7c`, number 0 of `region_relink.published()`), each of its
210 segments of 120 1-cycles was re-solved at 5,904: 102 segments hold no string of 5,904 or fewer letters that differs
from it only inside the segment; 108 stay open.

## Segments

For a set of letters, the letters of the set stand in the same cyclic order in every rotation of a permutation, so every
1-cycle has one cyclic order of the set. With k letters, the (k - 1)! cyclic orders cut the 720 1-cycles into segments
of equal size. With k = 4: 35 sets, 6 orders each, 210 segments of 120 1-cycles. A 2-cycle (a symbol hopping round the
cyclic order of the other six) lies whole inside one segment exactly when its hopping symbol is not in the set: 360 of
the 840 2-cycles, for every set.

`experiments/region_walk/letter_segments.py` takes a string and re-solves each segment as a region (issues 191 and 197):
the permutations of the segment's 1-cycles are freed, the stretches of the string between them are kept as pieces, and a
dummy node holds the two ends; joins of at most 4 letters.

- `bound` gives each segment's bounds in the order `region_novel.novel` takes them: too few letters for the joins, the
  assignment bound, and the Lagrangian bound of issue 206. With `--two-within 3`, where that bound stays within 3
  letters of the budget, it is computed again with the node sets of whole 2-cycles as well
  (`lagrange.exit_sets(two=True)`). A bound above the budget proves the segment.
- `solve` re-solves the segments named with `lagrange_sweep.one`: the bound, then SAT on the joins whose reduced cost
  fits, for at most a given number of seconds; `--card kmtotalizer` takes the smaller encoding of issue 230 (pull
  request 231).

## Results

| Letter set | Segments | Kept pieces | Proved by the bound | "none" by SAT | SAT out of time | Not tried with SAT |
|---|---:|---:|---:|---:|---:|---:|
| Hold 7 | 120 | 45 to 70 | 82 | 10 | 11 | 17 |
| Without 7 | 90 | 4 to 39 | 6 | 4 | 7 | 73 |

- The bound of all 210 segments took 121 minutes. It proved 88. With whole 2-cycles it rose on 20 of the 39 open
  segments within 3 letters of the budget and proved none of them.
- SAT with 15 minutes ran on the 32 open segments whose better bound (plain, or with whole 2-cycles) was within 2
  letters of the budget, closest first: 14 answered "none" (in 15 to 516 seconds, with 2,726 to 7,411 joins kept for
  SAT) and 18 ran out of time.
- The 90 open segments not tried with SAT have bounds 2.2 to 19.7 letters short of the budget; the farthest is the set
  1345 in the order 1453 (27 kept pieces, 19.7 letters short).
- No segment gave a string of 5,904 or less.

## Why the letter 7

In this string 7 hops 416 times and the letters 1 to 6 hop 92, 48, 66, 66, 0 and 24 times
(`experiments/never_hop/hops.py`): 7 makes the rows of the main path, as in the record string of `docs/never_hop.md`,
and 5 never hops. A set's cyclic order changes only at steps of 2 or more letters, and at a 2-letter step only when the
hopping letter is in the set. So the order of a set without 7 holds through long stretches of the string: its segment is
a few long stretches (4 to 39 kept pieces, against 45 to 70 for the sets with 7), and the bound proves little there. A
segment of a set with 7 is cut into many short stretches, and the kept pieces between them leave the model little
freedom.

## What it says

- In 102 of the 210 segments, no string of 5,904 or fewer letters differs from the first published class only inside the
  segment.
- The segments of the sets with 7 are nearly all settled (92 of 120); those of the sets without 7 mostly are not (10 of
  90). Splitting by the order of letters that the rows do not move frees long stretches of the string together, and the
  bound rarely settles those.

## What it does not show

- Joins of at most 4 letters only.
- One string (the first published class), sets of 4 letters only, and one segment at a time.
- The 108 open segments: a string of 5,904 could differ from this one only inside one of them.

## Files

- `data/letter_segments/letter_segments_runs.jsonl.gz`: one line per segment and run (field `run`: `bound` for the bound
  of every segment, `sat_900` for SAT; then the line of `letter_segments.py`).
  `data/letter_segments/letter_segments_summary.json`: the counts, the hops of the string and the rule that chose the
  segments for SAT.
- `experiments/region_walk/letter_segments.py`, `tests/test_letter_segments.py` (the segments cut the 1-cycles evenly
  and keep the right 2-cycles whole; the bound is the region model's; at five symbols, the bound of every segment of
  three strings, with SAT finding nothing in the segments it proves and strings in two that it leaves open),
  `tests/test_letter_segments_data.py` (every segment once, the counts, every answer consistent with its bound, and
  segments decided again).
