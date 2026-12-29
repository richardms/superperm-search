# Strategic oscillation of the price

GitHub issue 249 (28 December 2026, Claude, own container only). Tool: `experiments/price_walk/price_walk.py`, as in issues 242 and 247, at another price. Data: `data/oscillation/`. Test: `tests/test_oscillation_data.py`.

The price walks of issues 242 and 247 (`docs/empty_middle.md`, `docs/sideways.md`) price a string at D 4, MU 1: 4 L + Y, which for a string as tight as these (L = 5,765 + X + Y) is 23,060 + 4 X + 5 Y. At a fixed length a step trades letters of heavy joins for loops, and a step that adds a letter has to save more than four letters of heavy joins. Those walks reached strings of 5,906 with M 635 to 650 (M = 720 - 5 X, the 1-cycles on the main path) and stopped there. Strategic oscillation (Glover) moves the price for a while, so that the walk can cross ground it cannot cross at the old price, and then moves it back. At D 4, MU 3 a string costs 4 L + 3 Y = 23,060 + 4 X + 7 Y: a step that adds a letter, three loops and takes two letters off heavy joins (+1 L, +3 X, -2 Y) pays 2 less, so the walk can buy loops with letters. The walks back at D 4, MU 1 were to bring the length down again, keeping the loops.

Commands, as run (regions of 80, 120 seconds a region, seed 11; START is a walk file's last string):

```
python experiments/price_walk/price_walk.py START 4 3 80 120 60 11 OUT.jsonl --card kmtotalizer
python experiments/price_walk/price_walk.py OUT.jsonl:-1 4 1 80 120 80 11 BACK.jsonl --card kmtotalizer
```

## The walks

| Walk | Start | Price | Regions | Steps | "none" | Out of time | Cost |
|---|---|---|---:|---|---:|---:|---|
| `out_5906_635` | the 5,906 of M 635 where the walk `plain_5908_s11` of issue 247 ended | D 4, MU 3 | 60 | one: 5,908 M 610 | 58 | 1 | 23,996 to 23,995 |
| `out_5906_650` | the 5,906 of M 650, step 36 of `plain_5908_s11` | D 4, MU 3 | 60 | four: 5,906 M 645, 5,908 M 620, 5,908 M 615, 5,908 M 610 | 54 | 2 | 24,005 to 23,995 |
| `out_5907_620` | the 5,907 of M 620 that kick 8 of `hop_5906_k2_s32` met | D 4, MU 3 | 60 | one: 5,908 M 605 | 59 | 0 | 23,994 to 23,992 |
| `in_5906_635` | where `out_5906_635` ended: 5,908, M 610 | D 4, MU 1 | 80 | none | 78 | 2 | 23,753 to 23,753 |
| `in_5906_650` | where `out_5906_650` ended: 5,908, M 610 | D 4, MU 1 | 80 | none | 78 | 2 | 23,753 to 23,753 |
| `in_5907_620` | where `out_5907_620` ended: 5,908, M 605 | D 4, MU 1 | 80 | one: 5,907 M 620 | 79 | 0 | 23,752 to 23,750 |

Outward: six steps in 180 regions. Every walk ended at 5,908: from the strings of 5,906 two letters longer with five and eight more loops, from the 5,907 one letter longer with three more. From the 5,906 of M 635 (X 17, Y 124) to a 5,908 of M 610 (X 22, Y 121), which pays 1 less at the new price (+8 for the letters, -9 for the heavy joins) and 5 more at the old one. The walk from the 5,906 of M 650 took a step at 5,906 first (M 645).

Back at the old price: one step in 240 regions, and that one went straight back to the 5,907 of M 620 the outward walk had started from (it is in `data/sideways`; the step gives it by reference). The other two walks back found nothing (78 "none", 2 out of time each).

## New strings

Six strings, new to the rest of `data/` and to the data of every open pull request when they were packed (canonical forms in `data/oscillation/new_strings.txt.xz`; gathered into [`data/corpus/`](../data/corpus/README.md) on 28 December):

| Name | Length | M | X | Y | Never-hopping symbols | Walk, step |
|---|---:|---:|---:|---:|---|---|
| `2e80bbb90ebf1db5` | 5,906 | 645 | 15 | 126 | 2, 3, 4, 5, 6 | `out_5906_650`, 8 |
| `26b4150ba1d08ca3` | 5,908 | 610 | 22 | 121 | 1, 2, 3, 5, 6 | `out_5906_635`, 18 |
| `3ef1031e0579af79` | 5,908 | 620 | 20 | 123 | 1, 2, 3, 5, 6 | `out_5906_650`, 18 |
| `8a75cc8a7851baf8` | 5,908 | 615 | 21 | 122 | 1, 2, 3, 5, 6 | `out_5906_650`, 21 |
| `c27381c24e61ba5d` | 5,908 | 605 | 23 | 120 | 2, 4, 5, 6 | `out_5907_620`, 58 |
| `c6d9a7e52941f369` | 5,908 | 610 | 22 | 121 | 1, 2, 3, 5, 6 | `out_5906_650`, 28 |

Before these walks the lowest M of a stored string above the record's kind (M above 415) was 615 at 5,908 and 635 at 5,906 (over the data files the summary lists). The 5,908 `c27381c24e61ba5d` has M 605, and three of its symbols hop (`docs/never_hop.md`); in the other new strings, as in every stored 5,906 of the middle, only two do.

## What it shows

- Paying for loops buys them only by going to 5,908, and the old price does not bring the length back: the one step back undid the step out. The oscillation does not bridge the middle at 5,906, which still ends at M 635.
- The lowest M at 5,907 (620, issue 247) and at 5,908 (605, here) comes with a third hopping symbol, while every stored 5,906 of the middle has two. Issue 251 asks whether a re-solve can make a third symbol hop at 5,906.
- These are walks with one seed and regions of 80: other seeds, prices or sizes could go elsewhere.
