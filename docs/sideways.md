# Sideways steps, kicks and other regions at the stall of the middle

GitHub issue 247 (28 December 2026, Claude, own container only). Tools: `experiments/price_walk/price_walk.py --sideways` and `experiments/price_walk/basin_hop.py`. Data: `data/sideways/`. Tests: `tests/test_price_walk_sideways.py`, `tests/test_sideways_data.py`.

The price walks of issue 242 (`docs/empty_middle.md`) took strings of Pantone's kind into the middle of the scale of issue 50 (M = 720 - 5 X, the 1-cycles on the main path) and stopped at M 630, at 5,907, 5,908 and 5,909 letters. Two standard ways out of a local optimum were tried there: sideways steps (another string at the same price, as in tabu search and GSAT) and basin hopping (a kick to a dearer string and a descent from it, kept only if it ends lower; Wales and Doye 1997). Neither led to a cheaper string. What moved one walk on was a fresh draw of regions: from the 5,908 the plain walk with seed 11 went on to four new strings of 5,906 with M 650, 645, 640 and 635. In the pre-run stored-string census, no string of 5,906 had M above 415, and the shortest stored strings of Pantone's construction had 5,907 letters, so these are the first strings of 5,906 in the middle. They keep Pantone's build: five of the seven symbols never hop.

## Tools

- `price_walk.py --sideways`: after a step that proves "none", the same region is asked again for another string of at most the same changed cost: one whose route leaves out at least one of the route's joins between the region's pieces (the clause of `region_plateau`'s `different`, issue 194) and whose string the walk has not met. Such a step is taken with status "side". The regions are drawn as without the option, so a walk with it and one without agree up to the first sideways step.
- `price_walk.resolve(..., barred=..., slack=K)`: a settled route whose string is in `barred` is not taken, in both modes (its tour is blocked and the search goes on); with `sideways=True` the route may cost up to K more than the route's own.
- `basin_hop.py START D MU SIZE SECONDS ATTEMPTS DOWN SLACK SEED OUT`: each attempt kicks the best string so far to another of at most SLACK more changed cost (a sideways re-solve of a region grown from any of the 720 1-cycles), then asks DOWN regions grown from 1-cycles of the kicked region for cheaper strings. Every query bars the strings the run has met. An attempt is kept when it ends below the best string; otherwise the next one starts from the best again.
- `tests/test_price_walk_sideways.py`: at four symbols, every order of a small region's nodes against the answers (slack 0 to 2, barred strings, and plain re-solves with barred strings); at seven, a sideways walk against a plain one on the same regions, and a short basin-hopping run.

Commands, as run (START is `WALK.jsonl:-1`, the last string of a walk file, as it is):

```
python experiments/price_walk/price_walk.py START 4 1 80 60 80 11 OUT.jsonl --card kmtotalizer [--sideways]
python experiments/price_walk/basin_hop.py START 4 1 80 90 40 8 1 31 OUT.jsonl --card kmtotalizer
python experiments/region_walk/lagrange_sweep.py around STRINGS 100 5905 120 OUT.jsonl --every 30 --card kmtotalizer
```

## Walks at the stall

D 4, MU 1 (a string costs 4 L + Y = 23,060 + 4 X + 5 Y, so at a fixed length a step trades letters of heavy joins for loops), regions of 80, 60 seconds a region, 80 regions, seed 11, from the last string of each walk of issue 242 that stopped at M 630 (`data/empty_middle`).

| Start | Sideways walk | Plain walk, same regions |
|---|---|---|
| `from_5907_more`: 5,907, M 630 | two sideways steps; 78 "none" | 79 "none"; 1 out of time |
| `from_5908_a`: 5,908, M 630 | one step to 5,908 M 625; five sideways steps; 73 "none"; 1 out of time | six steps to 5,908 M 625, 5,907 M 630, 5,906 M 650, 5,906 M 645, 5,906 M 640, 5,906 M 635; 74 "none" |
| `from_5909`: 5,909, M 630 | 80 "none" | 80 "none" |

Sideways steps were rare (7 in 240 regions) and no walk took a cheaper string after one. The plain walk from the 5,908 took its second step in region 34 (4,706 joins kept for SAT, 48 seconds); the sideways walk, which ran at the same time as other jobs, ran out of its 60 seconds on that region and missed the step. After it the plain walk went from 5,907 to 5,906 and then traded letters of heavy joins for loops at 5,906, one at a time.

## More walks with other regions

Plain walks, D 4, MU 1, regions of 80, 120 seconds a region.

| Walk | Start | Seed | Regions | "none" | Out of time | Steps |
|---|---|---:|---:|---:|---:|---|
| `down_5906_s21` | last string of `plain_5908_s11`: 5,906, M 635 | 21 | 120 | 118 | 2 | - |
| `down_5906_s22` | last string of `plain_5908_s11`: 5,906, M 635 | 22 | 120 | 120 | 0 | - |
| `down_5906_s23` | last string of `plain_5908_s11`: 5,906, M 635 | 23 | 120 | 117 | 3 | - |
| `plain_5907_s12` | last string of `from_5907_more`: 5,907, M 630 | 12 | 120 | 120 | 0 | - |
| `on_from_5907_longer_s11` | last string of `from_5907_longer`: 5,908, M 615 | 11 | 80 | 80 | 0 | - |
| `on_from_5908_c_s11` | last string of `from_5908_c`: 5,908, M 640 | 11 | 80 | 79 | 1 | - |
| `on_from_5908_b_s11` | last string of `from_5908_b`: 5,907, M 650 | 11 | 80 | 78 | 1 | 5,907 M 645 |
| `deep_5907_a8_s11` | kick 8 of `hop_5906_k2_s32`: 5,907, M 620 | 11 | 80 | 80 | 0 | - |
| `deep_5907_a32_s11` | kick 32 of `hop_5906_k2_s32`: 5,907, M 620 | 11 | 80 | 80 | 0 | - |

In 880 regions, one step. From the 5,906 of M 635 alone, 360 regions with three seeds found nothing cheaper.

## Basin hopping from the 5,906 of M 635

Regions of 80, 90 seconds a query, 40 attempts.

| Run | Slack | Descent regions | Kicks: found, "none", out of time | Descents: found, "none", out of time | Attempts kept |
|---|---:|---:|---|---|---:|
| `hop_5906_k1_s31` | 1 | 8 | 15, 24, 1 | 0, 118, 2 | 0 |
| `hop_5906_k2_s32` | 2 | 8 | 21, 19, 0 | 3, 162, 3 | 0 |
| `hop_5906_k5_s33` | 5 | 12 | 23, 15, 2 | 10, 258, 8 | 0 |

The kicks landed on 5,906 with M 640 (36), 5,906 with M 645 (15), 5,907 with M 620 (2), 5,907 with M 625 (1), 5,907 with M 635 (5): mostly one step back up the walk (one loop fewer, one letter of heavy joins more). No descent went below 23,748, the price of the start, so no attempt was kept.

One kick met a loose spelling: a string of 5,907 whose order of first occurrences, read from its other end, spells the start (5,906 letters). It is listed under `loose` in the summary and is not counted as new.

## A string of 5,905 near the new strings of 5,906?

`lagrange_sweep.py around` the four strings of 5,906 of the plain walk, regions of 100 grown from every 30th seed 1-cycle, target 5,905, 120 seconds a region: 96 regions, 86 "none" (61 by the bound alone), 10 out of time, nothing found. The 86 reported "none" decisions rule out routes of at most 5,905 letters in those re-solves, with the original outside pieces fixed and changed joins limited to at most four letters. The 10 timed-out queries, unsampled regions and routes requiring longer changed joins remain open.

## New strings

| Length | New | M | Symbols that never hop |
|---:|---:|---|---|
| 5,906 | 34 | 635 to 650 | 5 |
| 5,907 | 14 | 620 to 645 | 4 or 5 |
| 5,908 | 6 | 625 | 4 |

All 54 have M between 620 and 650, in the middle, and all are new to main and to the data of every open pull request at the time of writing. `data/sideways/new_strings.txt.xz` holds them in canonical form; `sideways_summary.json` gives each one's hash (sha256 of `region_novel.canon`, first 16 hex digits), counts, the run and step that took it, and its hops.

## What it shows

- The stalls of issue 242 depended in part on which regions were drawn and on the time a region was given: with seed 11 one of the three walks moved on. Elsewhere other regions did little: two seeds at the 5,907, one at the 5,909, and one each at three other ends of issue 242's walks gave one step in all.
- Equal-price moves do not open the way here: they are rare, and no walk found a cheaper string after one. Kicks of one to five land mostly one step back, and descents from there come back at best to the price they left.
- The middle is not empty at 5,906: the 34 new strings of 5,906 have M 635 to 650, shorter than any Pantone-construction string in the pre-run census and still of its build. No 5,905 was found in the decided local re-solves around the first four, subject to the pieces and join-length restrictions above; this is not an exclusion for the rest of the middle.
