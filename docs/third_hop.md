# A third hopping symbol in the strings of 5,906 in the middle

GitHub issue 251 (28 December 2026, Claude, own container only). Tool: `experiments/never_hop/forced_hop.py --any` (new here). Data: `data/third_hop/`. Tests: `tests/test_forced_hop.py` (two new tests), `tests/test_third_hop_data.py`.

A symbol hops when the string takes a 2-letter step away from a permutation that starts with it (`docs/never_hop.md`). In every published string of 5,905 six of the seven symbols hop; in the strings of 5,906 that the price walks of issues 247 and 249 found in the middle of the scale (M 635 to 650, `docs/sideways.md`, `docs/oscillation.md`) only two do. The lowest M at 5,907 and 5,908 on that side comes with a third hopping symbol. Is a third hopping symbol the price of going further, and does it cost a letter?

## Hopping symbols in every stored string

Classes of 5,905 to 5,912 letters in the data files the summary lists, by the number of symbols that hop:

| Hopping symbols | 5,905 | 5,906 | 5,907 | 5,908 | 5,909 | 5,910 | 5,911 | 5,912 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 |  |  |  |  |  |  |  | 1 |
| 2 |  | 35 | 30 | 30 | 18 | 21 |  |  |
| 3 |  |  | 13 | 16 | 2 |  |  |  |
| 4 |  |  | 23 | 1 |  |  |  |  |
| 5 |  | 3 | 1946 | 103 | 353 | 396 |  |  |
| 6 | 98 | 832 | 658 | 1601 | 151 | 151 | 106 | 69 |
| 7 |  | 88 | 856 | 118 | 26 | 203 | 1 | 1 |

No stored string of 5,906 has three or four hopping symbols, and none of 5,905 has other than six. The strings of 5,906 in the middle have two, and those two hop very unequally: one 497 times, the other 100 + X times (X: visits to 1-cycles beyond one each, M = 720 - 5 X), so each loop more is one hop more. In the strings of 5,907 of the middle with three hopping symbols (M 620 to 645) the third symbol hops only 1 to 3 times: a third hopping symbol is a local thing there.

By M (1-cycles on the main path), in bins of 25, the stored strings of 5,906 to 5,908 letters fall into three groups with nothing between them: Egan's kind at the bottom, the record's kind, and the Pantone side with the middle; those of 5,905 are all of the record's kind:

| Length | M of the classes (bin: classes) |
|---|---|
| 5,905 | 350: 12, 375: 46, 400: 40 |
| 5,906 | 100: 229, 125: 33, 150: 13, 175: 10, 325: 27, 350: 156, 375: 233, 400: 222, 625: 34, 650: 1 |
| 5,907 | 25: 12, 50: 110, 75: 55, 100: 2895, 125: 22, 300: 29, 325: 91, 350: 65, 375: 151, 400: 53, 600: 2, 625: 17, 650: 11, 675: 8, 700: 5 |
| 5,908 | 0: 1425, 25: 6, 50: 3, 75: 28, 100: 154, 125: 1, 150: 3, 275: 35, 300: 116, 325: 35, 350: 4, 375: 9, 400: 3, 600: 6, 625: 12, 650: 10, 675: 7, 700: 12 |

## The test

Issue 233's re-solve (`docs/forced_hop.md`: the Lagrangian filter of issue 206 and one clause, the OR of the kept joins whose letters make the symbol hop) with the clause widened by `--any` to all of the start's never-hopping symbols: is there, within a region, a string of at most TARGET letters in which one of the five hops? A "none" proves there is none in that region with joins of at most four letters and the pieces outside the region kept. At the start's own length the bound cannot rule anything out (the start fits it), so every answer is by SAT.

```
python experiments/never_hop/forced_hop.py sweep FILE 100 5906 120 OUT.jsonl --any --card kmtotalizer [--worker W --workers 30]
python experiments/never_hop/forced_hop.py around FILE 100 5906 120 OUT.jsonl --every 30 --any --card kmtotalizer
```

| Run | Start | Target | Regions | "none" | Out of time | Found | Median seconds |
|---|---|---:|---:|---:|---:|---:|---:|
| `m635_k100_5906` | the 5,906 of M 635, regions grown from all 720 1-cycles | 5,906 | 720 | 684 | 36 | 0 | 1.08 |
| `three_k100_5906` | three more 5,906s (M 645 of issue 249, M 645 and M 650 of issue 247), every 30th 1-cycle | 5,906 | 72 | 48 | 24 | 0 | 6.86 |
| `m635_k100_5907` | the 5,906 of M 635, every 30th 1-cycle | 5,907 | 24 | 11 | 10 | 3 | 63.8 |

## The strings found

All three are of 5,907 letters, from regions around the 5,906 of M 635; in each a third symbol hops just once (hop counts of the seven symbols, sorted):

| Region grown from | Letters | M | X | Y | Hop counts | |
|---|---:|---:|---:|---:|---|---|
| 1467235 | 5,907 | 630 | 18 | 124 | 0, 0, 0, 0, 1, 117, 498 | stored before (`data/sideways/new_strings.txt.xz`) |
| 1456237 | 5,907 | 635 | 17 | 125 | 0, 0, 0, 0, 1, 116, 498 | new here |
| 1234567 | 5,907 | 640 | 16 | 126 | 0, 0, 0, 0, 1, 115, 498 | new here |

## What it shows

- At 5,906 no third-hopper string was found in the 792 regions around the four strings of 5,906: 732 are proved "none" and 60 ran out of time. The unresolved regions and any other neighbourhoods remain open.
- One letter more is enough: around the 5,906 of M 635, 3 of 24 regions hold a string of 5,907 in which a third symbol hops, once, and 11 are "none" (10 out of time). Two of those strings are new.
- Within the tested model, the 732 "none" regions at 5,906 rule out a third hopping symbol, just as the decided regions around record class 0 rule out making its one never-hopping symbol hop below 5,908 (issue 233, `docs/forced_hop.md`). One extra letter suffices in three tested regions here, compared with three extra letters for the reported witnesses around class 0; neither is a proved minimum over unresolved regions. A third symbol that hops once or a few times is what the middle strings of 5,907 with three hopping symbols have; the census above contains no stored string of 5,906 with three.

