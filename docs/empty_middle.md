# The empty middle

GitHub issue 242 (28 December 2026, Claude, own container only). The scale of issue 50 counts the 1-cycles on a string's main path, M = 720 - 5 X, where X is the number of loops. Of the 6,815 classes of 5,905 to 5,912 letters that the repository's data writes out (main at ba2c848), none has M between 420 and 705: the strings of the record's kind reach 415 at most, and the 26 strings of Pantone's construction have 700 to 720. Price walks from those Pantone-type strings, whose steps at a fixed length trade letters of heavy joins for loops, go into the middle at their own length or one letter from it: 80 new strings of 5,907 to 5,910 letters, 72 of them with M between 420 and 705, the lowest at 615. Three walks reached M 630, at 5,907, 5,908 and 5,909, and took no further step in their remaining 37, 11 and 7 regions. None of the 109 decided regions of 100 1-cycles around the 15 strings of 5,907 from the first walk and its continuation holds a string of 5,906 in the re-solve model (joins of at most four letters). The remaining 11 of the 120 sampled regions ran out of time even with 600 seconds and are unresolved. The new strings keep Pantone's build: in each of them at least 3 of the 7 symbols never hop, while every published string of 5,905 has exactly one that never hops. From the record's end, walks that pay for loops met only published strings of 5,905.

## The scale

- The counts are those of issue 50, read from the route of a string (`price_walk.counts`): L letters, X loops (visits to 1-cycles beyond the 720), Y letters of joins beyond two (a join of three letters adds 1, one of four 2), and the main path holds M = 720 - 5 X of the 1-cycles. A string spelled tightly by its own route has L = 5,765 + X + Y exactly, so at a fixed length a loop more means a letter of heavy joins less.
- The record's kind lies below the middle (the published strings of 5,905 at M 350 to 410), Egan's strings of 5,906 far below (M 100 to 140), and the Pantone-type strings, nearly without loops, above it. The census of every class that main's data writes out (as `stored_strings` reads every data file):

| Length | Classes | Spelled tightly | M from | M to | Largest M below 420 | M from 420 to 705 | M 700 and more |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 5,905 | 98 | 98 | 350 | 410 | 410 | 0 | 0 |
| 5,906 | 744 | 699 | 100 | 415 | 415 | 0 | 0 |
| 5,907 | 3,316 | 3,298 | 30 | 715 | 410 | 0 | 1 |
| 5,908 | 1,638 | 1,612 | 5 | 720 | 405 | 0 | 4 |
| 5,909 | 388 | 374 | 10 | 720 | 300 | 0 | 5 |
| 5,910 | 620 | 591 | 0 | 720 | 315 | 0 | 15 |
| 5,911 | 5 | 5 | 60 | 285 | 285 | 0 | 0 |
| 5,912 | 6 | 6 | 100 | 720 | 265 | 0 | 1 |

The 26 classes at 700 and more are the strings of Pantone's construction rebuilt for seven symbols (technique `pantone` of the corpus index: one of 5,907, four of 5,908, five of 5,909 and fifteen of 5,910) and the published 5,912. The 98 published classes of 5,905 have M 350 to 410.

## The walks

`experiments/price_walk/price_walk.py` (issue 140): each step grows a region of 1-cycles from a random seed, re-solves it exactly (joins of at most four letters, the Lagrangian bound of issue 206, then SAT) at a changed price, a join of k letters costing D k + MU max(0, k - 2), and takes a route whose changed cost is at least 1 lower. A string then costs D L + MU Y. With D 4 and MU 1 a step that keeps the length and trades a letter of heavy joins for a loop lowers the cost by 1 (M falls by 5), and one that adds a letter must save 5 letters of heavy joins. With D 1 and MU 1 the string may grow when it saves two. With MU -1 a loop costs more than a letter of heavy joins, and a walk from the record's end moves up towards the middle. The walks use the smaller encoding of issue 230 (`--card kmtotalizer`, pull request 231) except `from_5907`, `from_5908_a_first`, `record_5905_p0`: the default encoding took 7 GB in the second region of the first walk from a 5,908, which then stopped.

| Walk | Start | D, MU | Region | Seconds a region | Regions | Steps taken | "none" | Out of time | Lengths taken | M of the steps taken |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `from_5907` | `gathered/strings_5907.txt` line 2 (M 715) | 4, 1 | 80 | 60 | 40 | 12 | 24 | 4 | 5,907 | 710, ... 645 (lowest 645) |
| `from_5907_more` | last string of `from_5907` (M 645) | 4, 1 | 80 | 60 | 80 | 3 | 75 | 2 | 5,907 | 640, 635, 630 |
| `from_5907_k120` | last string of `from_5907_more` (M 630) | 4, 1 | 120 | 120 | 29 | 0 | 25 | 4 | - | - |
| `from_5907_k200` (stopped) | last string of `from_5907_more` (M 630) | 4, 1 | 200 | 300 | 5 | 0 | 2 | 3 | - | - |
| `from_5907_longer` | last string of `from_5907_more` (M 630) | 1, 1 | 80 | 60 | 60 | 1 | 59 | 0 | 5,908 | 615 |
| `from_5908_a_first` (out of memory) | `gathered/strings_5908.txt` line 3 (M 720) | 4, 1 | 80 | 60 | 1 | 1 | 0 | 0 | 5,908 | 710 |
| `from_5908_a` | `gathered/strings_5908.txt` line 3 (M 720) | 4, 1 | 80 | 60 | 40 | 12 | 27 | 1 | 5,908 | 710, ... 630 (lowest 630) |
| `from_5908_b` | `gathered/strings_5908.txt` line 2 (M 720) | 4, 1 | 80 | 60 | 40 | 12 | 27 | 1 | 5,907, 5,908 | 715, ... 650 (lowest 650) |
| `from_5908_c` | `gathered/strings_5908.txt` line 4 (M 720) | 4, 1 | 80 | 60 | 40 | 10 | 28 | 2 | 5,908, 5,909 | 715, ... 640 (lowest 635) |
| `from_5908_d` | `gathered/strings_5908.txt` line 1 (M 720) | 4, 1 | 80 | 60 | 40 | 11 | 28 | 1 | 5,907, 5,908 | 715, ... 660 (lowest 655) |
| `from_5909` | `gathered/strings_5909.txt` line 3 (M 715) | 4, 1 | 80 | 60 | 40 | 13 | 26 | 1 | 5,909 | 705, ... 630 (lowest 630) |
| `from_5910` | `gathered/strings_5910.txt` line 7 (M 715) | 4, 1 | 80 | 60 | 40 | 6 | 34 | 0 | 5,910 | 710, ... 685 (lowest 685) |
| `record_5905_p0` | published class 0 (M 400) | 3, -1 | 80 | 60 | 30 | 2 | 21 | 7 | 5,905 | 405, 410 |
| `record_5907` (stopped) | `gathered/strings_5907.txt` line 22 (M 410) | 4, -1 | 80 | 60 | 7 | 1 | 5 | 1 | 5,905 | 410 |
| `record_5905_p7` | published class 7 (M 410) | 3, -1 | 80 | 60 | 15 | 0 | 12 | 3 | - | - |
| `record_5905_p18` | published class 18 (M 410) | 3, -1 | 80 | 60 | 15 | 0 | 11 | 4 | - | - |
| `record_5905_p19` | published class 19 (M 410) | 3, -1 | 80 | 60 | 15 | 0 | 12 | 3 | - | - |
| `record_5905_p23` | published class 23 (M 410) | 3, -1 | 80 | 60 | 15 | 0 | 11 | 4 | - | - |
| `record_5905_p24` | published class 24 (M 410) | 3, -1 | 80 | 60 | 15 | 0 | 12 | 3 | - | - |
| `record_5905_p34` | published class 34 (M 410) | 3, -1 | 80 | 60 | 15 | 0 | 12 | 3 | - | - |
| `record_5905_p67` | published class 67 (M 410) | 3, -1 | 80 | 60 | 15 | 0 | 12 | 3 | - | - |
| `record_5905_p92` | published class 92 (M 410) | 3, -1 | 80 | 60 | 15 | 0 | 13 | 2 | - | - |
| `record_5906_l182_cap81` | `gathered/strings_5906.txt` line 182 (M 415) | 1, -1 | 80 | 60 | 15 | 0 | 0 | 15 | - | - |
| `record_5906_l182` | `gathered/strings_5906.txt` line 182 (M 415) | 3, -1 | 80 | 60 | 15 | 0 | 15 | 0 | - | - |
| `record_5906_l186` | `gathered/strings_5906.txt` line 186 (M 415) | 3, -1 | 80 | 60 | 15 | 0 | 15 | 0 | - | - |
| `record_5906_l425` | `gathered/strings_5906.txt` line 425 (M 415) | 3, -1 | 80 | 60 | 15 | 0 | 14 | 1 | - | - |
| `record_5906_l429` | `gathered/strings_5906.txt` line 429 (M 415) | 3, -1 | 80 | 60 | 15 | 0 | 14 | 1 | - | - |

- Every walk from a Pantone-type string took its steps at or within one letter of its start's length. The 8 walks with D 4 that took steps and were not stopped reached, at their lowest, M 630 to 685. From the 5,907 with M 630 (`from_5907_more`), regions of 120 gave no further step (29 regions: 25 "none", 4 out of time), nor did regions of 200 (5 regions: 2 "none", 3 out of time, stopped). The walk with D 1, MU 1 took one step, to a string of 5,908 with M 615, and the bound alone settled 59 of its 60 regions.
- A walk from the record's kind towards the middle that pays only for loops (D 1, MU -1, so that the cost is 5,765 + X) and has no cap took one step from the 5,907 of `record_5907` to a string of 6,075 letters with M 415 (every join of two to four letters costs the same under that price) and was stopped; it is not kept here. The walks from 5,906 below use that price with a cap on Y.

## The new strings

| Length | New classes | M from | M to | M from 420 to 705 |
|---:|---:|---:|---:|---:|
| 5,907 | 27 | 630 | 710 | 26 |
| 5,908 | 32 | 615 | 715 | 26 |
| 5,909 | 15 | 630 | 705 | 15 |
| 5,910 | 6 | 685 | 710 | 5 |
| all | 80 | 615 | 715 | 72 |

- Each is spelled tightly by its own route and is on no file of main, by string or by short name (`name`: the first 16 hex digits of the sha256 of `region_novel.canon`), nor in the data of the open pull requests of 28 December.
- They keep Pantone's build. In each, 3 to 5 of the 7 symbols never hop (5 in 64 strings, 4 in fifteen, 3 in one); one symbol makes 367 to 498 of the 593 to 619 hops and another 101 to 236. In the 98 published strings of 5,905 exactly one symbol never hops and the hops number 708 to 732.
- The walks met 3 stored classes, all published strings of 5,905, and only in the walks from the record's end; those steps keep the published class's index and the renaming that the walk wrote, not the string.

## A string of 5,906 near the middle?

`lagrange_sweep.py around` the 15 middle strings of 5,907 of the first walk and its continuation (M 630 to 710), regions of 100 grown from every 90th seed 1-cycle, target 5,906, 120 seconds a region: 120 regions, 109 "none" (78 by the bound alone), 11 out of time, nothing found.
The 11 regions out of time, run again with 600 seconds each, fewest joins first: 0 "none", 11 out of time again. So 109 of the 120 regions are decided and none holds a string of 5,906.

## From the record's end

- `record_5905_p0`: from published class 0 (M 400) with D 3, MU -1 (at 5,905 a loop less for a letter of heavy joins more lowers the cost by 1): 2 steps in 30 regions, to published strings with M 405, 410.
- From each of the 8 published classes with M 410, the most of any published class, the same price, 15 regions each: 0 steps taken in 120 regions (95 "none", 25 out of time).
- From four stored strings of 5,906 of the record's kind with M 415, the most of their kind (lines 182, 186, 425, 429 of `gathered/strings_5906.txt`), the same price, 15 regions each (at 5,906 a step that keeps the length gives up a loop, one that drops a letter may even add a loop, and one that adds a letter must give up three): 0 steps taken in 60 regions (58 "none", 2 out of time).
- From line 182 also with D 1, MU -1 and Y at most 81: the cost is then 5,765 + X, so a step gives up a loop and keeps the length at 5,906 or less; but every join of two to four letters then costs the same, the bound settles little: 0 steps taken in 15 regions (0 "none", 15 out of time).
- `record_5907`: from a stored 5,907 of the record's kind with M 410 (`gathered/strings_5907.txt` line 22) with D 4, MU -1: its one step in 7 regions went down to a published string of 5,905 (M 410), and the walk was stopped.

## What it means

- The middle of the scale is not empty for want of strings: at 5,907 to 5,910 it fills from the Pantone side down to M 615, at the lengths of Pantone's strings. What stays empty in these runs is the middle at 5,905 and 5,906, and at the longer lengths the stretch between the record's kind and the walks' lowest strings (at 5,907 between M 410 and 630, at 5,908 between 405 and 615, at 5,909 between 300 and 630, at 5,910 between 315 and 685). No walk crossed it from either side. (Later, issue 247, `docs/sideways.md`: with other regions the walk from the 5,908 where `from_5908_a` ends went on to strings of 5,906 with M 635 to 650, so the middle is not empty at 5,906.)
- What a "none" rules out at the record's end. With D 3, MU -1 a string costs 3 L - Y = 2 L + 5,765 + X, so a region that answers "none" around a published class with M 410 holds no string (joins of at most four letters) of 5,904 letters with M 405 or more, 5,905 letters with M 415 or more, 5,906 letters with M 425 or more, 5,907 letters with M 435 or more; around a record-side 5,906 with M 415 none of 5,904 with M 400 or more, 5,905 with M 410 or more, 5,906 with M 420 or more, 5,907 with M 430 or more. 95 and 58 such regions were decided, and within them the middle does not begin next to the record's kind.
- The walks from the Pantone side move a few loops at a time: of their 81 steps, 76 kept the length and added loops for letters of heavy joins (60 one loop, 11 two loops, 5 three loops), and five changed the length by one letter. The strings keep Pantone's hop pattern throughout: they explore the neighbourhood of one construction, not a path to the record's.

## Files

- `data/empty_middle/empty_middle_runs.jsonl.gz`: every row of every run, with a field `run`; a walk's first row (step 0) holds its settings, its start (a line of a corpus file, a published class or the last string of another walk) and the start's counts; a step taken holds the string the walk wrote, or, when it is a published class, `as_published` (index, renaming, direction).
- `data/empty_middle/empty_middle_summary.json`: per run counts, the census of M (with the sha256 of each data file it read), the new strings with their counts and hops.
- `data/empty_middle/new_strings.txt.xz`: the new strings in canonical form, by length and short name.
- `tests/test_empty_middle_data.py`: reads the starts and checks every step (the random draws, the counts and changed costs, the pieces outside each region kept letter for letter), the census (exactly while its data files are unchanged), the new strings, and replays regions settled by the bound and the first two steps of the first walk.

## How to run

```
python experiments/price_walk/price_walk.py START 4 1 80 60 40 1 OUT.jsonl --card kmtotalizer
python experiments/region_walk/lagrange_sweep.py around STRINGS.txt 100 5906 120 OUT.jsonl --every 90 --card kmtotalizer
```

START is `FILE:I` (the I-th string of FILE in `family_relink.family` order), `published:I` or `WALK.jsonl:-1` (the last string a walk took); `--card kmtotalizer` needs pull request 231.
