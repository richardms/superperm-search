# Stage 2 findings: where Egan's 5,906 string spends its characters

Reproduce with `python -m superperm.analysis data/egan_7_5906.txt`. Every number
below is asserted in `tests/test_stage2.py`.

## The accounting

A string of length L has L - 6 windows of seven characters. 5,040 of them must
be the permutations, so

    L = 5,040 + 6 + waste,    waste = windows that are not a permutation.

A step that adds k characters wastes k - 1 windows. The route is cut into
**runs** of one-character steps, each inside one 1-cycle (the seven rotations of
a permutation; there are 720 1-cycles). Runs are separated by **jumps** of two
or more characters. For a route with no repeat visits this gives an exact identity:

    waste = 719 + re-entries + heavy-jump excess

- **719** is unavoidable: each of the 720 1-cycles has to be entered once.
- **re-entries** counts every time a 1-cycle is left before it is finished and
  entered again later (runs minus 720).
- **heavy-jump excess** is the sum of (weight - 2) over the jumps.

Call the last two together the **excess**. It is the only place a saving can come from.

| String | Length | Waste | Re-entries | Heavy-jump excess | Excess |
|---|---|---|---|---|---|
| Lower bound | 5,884 | 838 | | | 119 |
| **Target** | **5,905** | **859** | | | **140** |
| Egan 2019 (baseline) | 5,906 | 860 | 124 | 17 | 141 |
| Earlier 5,907 | 5,907 | 861 | 120 | 22 | 142 |
| Egan 2018 | 5,908 | 862 | 143 | 0 | 143 |
| 5,912 | 5,912 | 866 | 0 | 147 | 147 |
| Palindromic 5,913 | 5,913 | 867 | 0 | 148 | 148 |

So the whole project comes down to one number: find a route whose excess is 140
or less. Egan's is 141 and the proven floor is 119.

## Egan's string in detail

- **Steps:** 4,196 of one character, 826 of two, 17 of three. Nothing heavier.
  Each permutation is visited exactly once.
- **Runs:** 844 runs over the 720 1-cycles. 600 1-cycles are covered whole in a
  single run of seven. The other 120 are split: 116 into two visits and 4 into three.
- **How the split ones divide:** 62 as 3 + 4, 52 as 2 + 5, 2 as 1 + 6, and 4 as
  2 + 2 + 3. Splits of 1 + 6 are almost absent.
- **Weight-2 jumps and 2-cycles:** a 2-cycle is a ring of six 1-cycles joined by
  weight-2 jumps (840 exist; each 1-cycle lies in seven). After a full run of
  seven the next weight-2 jump stays in the same 2-cycle; after a short run it
  switches to another. The 826 jumps fall into 258 stretches that touch 142
  distinct 2-cycles: 124 of them have all six of their edges used, 14 have five
  and 4 have three. A tour needs at least 120 2-cycles to cover every 1-cycle.
- **Weight-3 jumps:** all 17 are the same kind. From `abcdefg` they land on
  `defgcba`, the three dropped symbols coming back reversed. Twelve of the 17 sit in
  the first and last 370 characters, one is at the exact centre of the string,
  and the other four lie in two mirror-image pairs between.
- **Symmetry:** the string reversed is the same string with symbols relabelled
  (2↔4, 3↔6; 1, 5, 7 fixed).
- **Where the excess sits:** apart from the weight-3 jumps, it is spread evenly.
  Every 295-character slice between offsets 590 and 5,610 carries between 4 and
  13 re-entries. There is no single wasteful region to repair.

## The 83 known 5,906 strings

All 83 strings in the superpermutators repository share excess 141 and touch
exactly 142 2-cycles, but they split it differently: re-entries range from 116
to 124 and weight-3 jumps from 25 down to 17, always summing to 141. A re-entry
and a weight-3 jump are interchangeable currencies at the same price.

Two caveats on how far that generalises. The 83 strings all come from one search
method, which required the mirror symmetry above, so they say nothing about
asymmetric routes. And the 142 is not a general law: the 5,912 and 5,913 strings
touch only 120 2-cycles and pay for it with heavy jumps instead.

## What this means for Stage 3

1. **Score by excess, not length.** It is the same objective with the constant
   removed, and the three kinds of cost can be tracked separately.
2. **Search over runs, not single permutations.** 600 of the 720 1-cycles are
   whole, so the natural unit is a run inside a 1-cycle and the natural moves are:
   merge two visits of a split 1-cycle, move the split point of one (3 + 4 to 2 + 5),
   swap a re-entry for a weight-3 jump or back, and re-route a stretch through a
   different 2-cycle. That is about 844 units, not 5,040.
3. **Local repair alone is unlikely to work.** The excess is spread evenly and the
   83 known strings sit on a plateau at 141, so a saving probably needs coordinated
   changes across many 2-cycles. The annealer should allow moves that keep excess
   level, since there are many equal-cost neighbours to walk through.
4. **Asymmetric routes are the open ground.** Egan's search imposed the mirror
   symmetry to cut its search space. A search that does not impose it explores
   routes his could not reach. Imposing it remains available as a way to halve the
   work.
5. **The gap in 2-cycle terms:** Egan uses 142 2-cycles against a minimum of 120.
   Whether fewer 2-cycles can be had without paying more in heavy jumps is the
   concrete form of the question.
