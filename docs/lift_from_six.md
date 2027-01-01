# Main paths as walks on six symbols, and the single 3-cycle (issue 83)

24 December 2026. Tool: `experiments/lift_from_six/blocks.py`. Data: `data/lift_from_six/summary.json`.
Tests: `tests/test_lift_from_six.py`.

## Summary

- **A main path is a walk on six symbols.** In every row of a main path with ordinary and `[4321]` joins the
  same symbol hops. Its 120 2-cycles cut the 720 1-cycles into 120 **blocks** of six; a block is a 1-cycle on
  six symbols, and a row of 6 is a whole block. The corpus's main path
  `66666[4321]66666[4321]66666[4321]66666` (20 blocks) is exactly the main path `5555` of 42,288 of the 45,116
  known strings of 872 on six symbols, lifted. So the 5,907 strings are the seven-symbol relatives of the 872
  strings.
- **Loops in this picture** are of two kinds. A loop of the rows' symbol is a whole block. A loop of another
  symbol has two members in one block and one member in each of four others (all 720 such loops; checked), and
  its five blocks are a 2-cycle on six symbols.
- **Counting.** For a main path of whole blocks, with T whole-block loops, L other loops and B blocks off the
  path: L = B/5 + (B - T). At least B/4 other loops are needed to reach all blocks, and each has its double in
  a block without a whole-block loop, where at most five doubles fit.
- **No search-free lift.** For the corpus path (B = 100) the fewest other loops is L = 25, T = 95; then the 25
  loops project onto a finish of `5555` on six symbols in which five 1-cycles lie in five loops each. In all
  42,288 known trees on `5555` no 1-cycle lies in more than three loops. So none of the known strings of 872
  lifts to a string of 5,907 in this plain way; the corpus's strings of 5,907 have 17 to 49 whole-block loops,
  always one more than a multiple of four.
- **One and three whole 3-cycles both have finishes.** The later [mirror runs](mirror_finish_many_orders.md)
  found three strings of 5,907 on `66666` (5 rows, 138 loops) and one on `66666[4321]66666[4321]66666`
  (15 rows, 126 loops) in the first published batch. These witnesses settle existence on both paths.

## The single 3-cycle `66666`

On six symbols the known strings of 872 include main paths of one, two or three whole 3-cycles (42,288,
1,544 and 144 strings). On seven symbols the repository now has examples with one through four whole
3-cycles, including the earlier double (issue 70) and the corpus path with four.

To reproduce the first single and triple examples from issue 86, run these commands from the repository root.

```sh
python3 experiments/mirror_finish/finish.py 66666 3e6 46 2,3
python3 experiments/mirror_finish/finish.py '66666[4321]66666[4321]66666' 3e6 39 5,6
```

The first takes 263,363 steps and the second 1,447,016. The earlier attempts below describe only
their own restrictions and budgets.

| test on `66666` | result |
|---|---|
| mirror pairs, no bar | open at 100 million steps |
| mirror pairs, two symbols barred (five pairs) | open at 2 million steps each |
| plain search (`settle`), three random orders | open at 20 million steps each |
| carry the 16 known finishes of `66666[4321]66666`, request 0, 10, 25, 45 more loops | reported complete for the selected kept sets, no finish |
| the same with 60 requested | no finish; 18 of 32 searches complete |
| the same with 80 requested | no search ends within 10 million steps |
| CP-SAT with a known finish of `66666[4321]66666` as a hint, 15 minutes, 3 workers | no finish (time ran out) |

For comparison the same carry test on six symbols, from `5555[4321]5555` to `5555` (60 known finishes): it
succeeds for 1, 2, 4, 12, 22 and 49 of the 60 when 0, 2, 4, 6, 8 and 10 of the 20 loops are freed.
These are success rates for the choices tried. One six-symbol case succeeds with no extra loops freed.

In `experiments/carry_finish/carry.py`, `extra` sets a target. The heuristic selects nearby groups
of loops, breaking ties with a seeded shuffle. It can overshoot the target by up to two. A complete
empty result excludes only finishes containing **all the loops kept in that run**. Other choices of
45 out of 132 loops remain untested by that run.

For example, take the first `66666[4321]66666` entry in `data/mirror_finish/strings_mirror.jsonl`.
Run `carry(route, loops, "66666", extra=45, cap=2_000_000, seed=seed)` with seeds 0 and 1.
In a Python 3.12 replay both keep 87 loops, but each keeps 24 that the other releases. Seed 0 exhausts its case in 14,841
steps with no finish. Seed 1 reaches the cap, so this replay gives no verdict for that choice.

The plain search finds no finish of the corpus's own main path in 20 million steps either, although thousands
exist: the corpus was made by CP-SAT from a known tree as a hint, never from nothing. So "open" says little
here. In the block picture a finish of `66666` needs at least 29 loops of other symbols and at least 6 blocks
without a whole-block loop.

## Walking a whole 3-cycle the other way

The 30 1-cycles of a whole 3-cycle are five blocks of one symbol and also five blocks of a second symbol. The
join `[4312]` enters the next 3-cycle so that its rows hop the second symbol: `66666[4312]66666` visits exactly
the 1-cycles of `66666[4321]66666`, as rows of other 2-cycles. After four whole 3-cycles no four-letter join
leads to a fifth (each of the 23 meets a 1-cycle twice).

So every finish of the corpus's main path is also a finish of its seven other spellings (each of the three
joins `[4321]` or `[4312]`): checked initially on 60 corpus finishes.
A replay using `decode` on all 1,410 entries in `data/corpus/first_corpus/strings_5907.txt` and `build_string`
on each spelling gave 11,280 valid strings of 5,907, all distinct even up to renaming and reversal. They are near relatives (the same loops; 5, 10 or 15
of the 20 walked rows differ), so they are not stored; `blocks.rewalks(main path)` lists the spellings and
`superperm.routes.build_string` builds the strings. The record's main paths have no whole 3-cycle, so nothing
of the kind applies to the strings of 5,905.

## Files

| file | content |
|---|---|
| `experiments/lift_from_six/blocks.py` | `blocks`, `rows_hop`, `loop_shapes`, `counts`, `six_symbol_degrees` |
| `data/lift_from_six/summary.json` | the checks: loop shapes, the corpus's whole-block loops, the largest number of loops at a 1-cycle in the trees of 872 |
