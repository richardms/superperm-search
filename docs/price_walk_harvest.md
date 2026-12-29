# Price walks from every published class

GitHub issue 226 (28 December 2026, Claude, own container only). The [price walk](price_walk.md) of issue 140 re-solves
regions of a string at a price that pays for giving up rows of the main path; from published string 0 it reached fewer
than 60 rows only at 5,909 letters. Here the same walk starts from each of the 98 published classes of 5,905, 150
regions each. The walks took 1,065 steps and met 1,031 classes of strings: 39 published strings of 5,905, 12 longer
strings stored before and 980 new strings of 5,906 to 5,914 letters. None is shorter than 5,905, and every 5,905 they
met is published.

At each length from 5,905 to 5,910 letters the fewest letters of joins beyond two (Y) that any walk reached lie on one
line: 66 at 5,905, then four fewer for each letter more (62 at 5,906, 58 at 5,907, 54 at 5,908, 50 at 5,909, 46 at
5,910), with five loops more. So 4 L + Y is 23,686 all along the line, and no string the walks took has less. On the
line the strings of 5,906 have 325 1-cycles on the main path and as few as 59 rows, where no string of 5,906 stored
before had a main path: those have at most 180 or at least 350 1-cycles on it. Descents at the true length from three of
those strings, keeping Y below that of every published string, found no 5,905 in 3,000 regions, and walks that can only
step below the line took no step in 2,100 regions.

## The walks

Each walk is `python experiments/price_walk/price_walk.py published:A 2 1 80 60 150 SEED OUT` with SEED 1000 + A: D 2
and MU 1 (a join of k letters costs 2 k + max(0, k - 2), so a step may add a letter if it takes away at least three
letters of joins beyond two), regions of 80 1-cycles, at most 60 seconds a region, 150 regions. The tool and the counts
are those of [the price walks note](price_walk.md): rows = 1 + the joins of three letters or more, the main path holds
720 - 5 X of the 1-cycles (X the loops), and Y = L - 5,765 - X. The walks ran with the tool of pull request 225 as first
opened; every string they took kept the lower changed cost after settling, so they are the same walks with the tool on
main (the tests replay the first steps of one).

The walks settled 14,700 regions: 1,065 steps taken, 13,302 "none" by a bound, 310 "none" by SAT, 23 out of time.

| Rows of the start | Classes | Steps taken | "none": bound | "none": SAT | Out of time | Letters of the last string taken |
|---:|---:|---:|---:|---:|---:|---|
| 62 | 2 | 18 | 264 | 16 | 2 | 5,911 |
| 63 | 4 | 39 | 505 | 51 | 5 | 5,910 to 5,912 |
| 64 | 2 | 19 | 258 | 20 | 3 | 5,910 to 5,912 |
| 66 | 4 | 32 | 534 | 31 | 3 | 5,910 to 5,912 |
| 67 | 12 | 122 | 1,627 | 49 | 2 | 5,910 to 5,914 |
| 68 | 16 | 180 | 2,121 | 93 | 6 | 5,910 to 5,913 |
| 69 | 8 | 94 | 1,072 | 32 | 2 | 5,910 to 5,912 |
| 70 | 2 | 15 | 284 | 1 | 0 | 5,909 to 5,912 |
| 71 | 8 | 79 | 1,119 | 2 | 0 | 5,909 to 5,913 |
| 72 | 16 | 180 | 2,210 | 10 | 0 | 5,909 to 5,914 |
| 73 | 16 | 189 | 2,207 | 4 | 0 | 5,910 to 5,914 |
| 74 | 8 | 98 | 1,101 | 1 | 0 | 5,909 to 5,913 |

## Strings taken, by length

Rows as the walk reads the string. Read from its other end, every string taken has the same letters, loops and Y, but up
to 4 rows more or fewer (503 of the 1,065 steps differ): a join of four letters one way can be two of three the other
way.

| Letters | Steps taken | Classes | Published | Stored before | New | Y | 1-cycles on the main path | Rows | Least Y: walks (classes) |
|---:|---:|---:|---:|---:|---:|---|---|---|---|
| 5,905 | 67 | 39 | 39 | 0 | 0 | 66 to 77 | 350 to 405 | 62 to 73 | 66: 1 (1) |
| 5,906 | 175 | 170 | 0 | 12 | 158 | 62 to 75 | 325 to 390 | 59 to 71 | 62: 4 (3) |
| 5,907 | 160 | 159 | 0 | 0 | 159 | 58 to 70 | 300 to 360 | 55 to 67 | 58: 4 (4) |
| 5,908 | 185 | 185 | 0 | 0 | 185 | 54 to 66 | 275 to 335 | 52 to 64 | 54: 5 (5) |
| 5,909 | 147 | 147 | 0 | 0 | 147 | 50 to 62 | 250 to 310 | 48 to 61 | 50: 5 (5) |
| 5,910 | 145 | 145 | 0 | 0 | 145 | 46 to 59 | 225 to 290 | 44 to 58 | 46: 3 (3) |
| 5,911 | 102 | 102 | 0 | 0 | 102 | 43 to 55 | 205 to 265 | 41 to 54 | 43: 3 (3) |
| 5,912 | 65 | 65 | 0 | 0 | 65 | 40 to 49 | 185 to 230 | 38 to 49 | 40: 1 (1) |
| 5,913 | 15 | 15 | 0 | 0 | 15 | 39 to 46 | 175 to 210 | 36 to 44 | 39: 1 (1) |
| 5,914 | 4 | 4 | 0 | 0 | 4 | 36 to 42 | 155 to 185 | 33 to 39 | 36: 1 (1) |

- On the line each letter more comes with five loops more (25 1-cycles fewer on the main path) and four letters of joins
  beyond two fewer. At D 2 and MU 1 that lowers the changed cost by two (2 - 4); at D 4 it would not (4 - 4 = 0), and
  the walk with D 4 of issue 140 took no step beyond 5,905.
- The earliest step at which a walk reached the line at 5,906: step 4 of the walk from class 51.
- Beyond 5,910 letters fewer walks got there, and the least Y lies above the line: 43 at 5,911 (the line: 42), 40 at
  5,912 (the line: 38), 39 at 5,913 (the line: 34), 36 at 5,914 (the line: 30).

## Into the stretch where nothing was stored

The strings stored on main before this harvest (commit ba2c848, every data file, as `stored_strings.stored` reads them),
by the 1-cycles on their main path. Only strings whose route spells as many letters as the string are counted. Main
paths are given as every value met (in steps of five); rows as ranges of the values met (a value inside a range can be
missing), for either reading of a string.

| Letters | Stored strings | Their 1-cycles on the main path | Their rows | Classes the walks took outside those 1-cycles | Their 1-cycles on the main path | Their rows |
|---:|---:|---|---|---:|---|---|
| 5,906 | 699 | 100 to 110, 120, 130, 140, 150, 160, 180 and 350 to 415 | 18 to 34 and 62 to 76 | 27 | 325 to 335 and 345 | 59 to 63 |
| 5,907 | 3,298 | 30, 60, 75 to 80, 90 to 135, 345 to 410 and 715 | 5 to 26, 64 to 76 and 141 | 90 | 300 to 310 and 320 to 340 | 55 to 64 |
| 5,908 | 1,612 | 5 to 30, 60, 75, 90 to 120, 130, 160, 325, 350, 360, 370 to 385 and 720 | 1 to 6, 12 to 26, 32, 62 to 72 and 140 to 144 | 163 | 275 to 320 and 330 to 335 | 52 to 64 |
| 5,909 | 374 | 10, 20, 30, 45, 70 to 125, 290 to 300 and 715 to 720 | 2 to 22, 58 to 59 and 140 to 143 | 73 | 250 to 260, 270 to 285 and 305 to 310 | 48 to 61 |
| 5,910 | 591 | 0, 10 to 25, 60 to 125, 270, 310 to 315 and 710 to 720 | 2 to 7, 13 to 22, 54 to 62 and 136 to 145 | 117 | 225 to 235, 245 to 265 and 275 to 290 | 44 to 58 |

- The earliest string of the walks outside the stored main paths of its length: 5,906 letters with 60 rows and 330
  1-cycles on the main path, step 1 of the walk from class 78.

## Descents

Descents at the true length (D 1, MU 0, Y at most the start's: `price_walk.py RUN:I 1 0 80 60 1000 SEED OUT --cap
start`, SEED 5000 + the class) from strings of 5,906 the walks took with the fewest rows. A 5,905 found would have had Y
at most the cap, below the least Y of every published string (66), so it would have been a new class.

| Start | Letters | Rows | Y (the cap) | 1-cycles on the main path | Regions | "none": bound | "none": SAT | Out of time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| walk from class 51, step 4 (`72960f74addb4d6f`) | 5,906 | 59 | 62 | 325 | 1,000 | 948 | 51 | 1 |
| walk from class 78, step 1 (`5171cda7e5fbedbb`) | 5,906 | 60 | 63 | 330 | 1,000 | 932 | 65 | 3 |
| walk from class 91, step 15 (`f28912e4cee7229b`) | 5,906 | 60 | 63 | 330 | 1,000 | 950 | 47 | 3 |

"None" holds for the region asked: no route of the region gives a 5,905 with Y at most the cap.

## Below the line

Walks with D 4 and MU 1 (`price_walk.py START 4 1 80 60 300 SEED OUT`, SEED 6000 + J for the J-th start): at that price
a step along the line costs nothing (4 - 4 = 0), so a step taken has 4 L + Y below 23,686: a 5,905 with Y at most 65, a
5,906 with Y at most 61, and so on, or a 5,904 with Y at most 69. The starts are the two published strings with Y 66 and
the earliest string on the line the walks took at each length from 5,906 to 5,910.

| Start | Letters | Rows | Y | 1-cycles on the main path | Regions | Steps taken | "none": bound | "none": SAT | Out of time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| published class 78 (`be55d33a9a4da465`) | 5,905 | 62 | 66 | 350 | 300 | 0 | 269 | 27 | 4 |
| published class 91 (`dfd1060d7d6dd587`) | 5,905 | 62 | 66 | 350 | 300 | 0 | 266 | 29 | 5 |
| walk from class 51, step 4 (`72960f74addb4d6f`) | 5,906 | 59 | 62 | 325 | 300 | 0 | 259 | 36 | 5 |
| walk from class 42, step 8 (`2e14bd87a16124f2`) | 5,907 | 56 | 58 | 300 | 300 | 0 | 272 | 26 | 2 |
| walk from class 78, step 31 (`b29d3da7f1dd1fb8`) | 5,908 | 53 | 54 | 275 | 300 | 0 | 239 | 56 | 5 |
| walk from class 42, step 23 (`ffda01d631a13839`) | 5,909 | 50 | 50 | 250 | 300 | 0 | 240 | 56 | 4 |
| walk from class 51, step 71 (`5bcf1dbdb17f0d70`) | 5,910 | 45 | 46 | 225 | 300 | 0 | 259 | 40 | 1 |

- No walk took a step: no region settled holds a route below the line.

## The strings

- Published strings met: 39 of the 98 (their names in the summary, `published_met`).
- Stored before: 12 classes of 5,906 letters or more, found again (`known_met`, with the files that hold them): 11 in
  issue 182's `data/symbol_reinsert/uphill_strings.jsonl.gz`, and 1 of issue 140's new strings (`data/price_walk/`),
  which is why `tests/test_price_walk.py` now leaves `data/price_walk_harvest/` out when it looks for issue 140's
  strings in the other data files.
- New: 980 classes, in no other data file of the repository by string or by name
  (`data/price_walk_harvest/new_strings.txt.xz`: length, name, run, step and canonical string).

| Letters | 5,906 | 5,907 | 5,908 | 5,909 | 5,910 | 5,911 | 5,912 | 5,913 | 5,914 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| New classes | 158 | 159 | 185 | 147 | 145 | 102 | 65 | 15 | 4 |

- Those of at most 5,910 letters were gathered into [`data/corpus/`](../data/corpus/README.md) on 28 December.

## Data

- `data/price_walk_harvest/harvest_runs.jsonl.gz`: the 98 walks, a line a step (field `run`, `D2_from_AA` for the walk
  from published class AA), in the tool's own fields as in `data/price_walk/`.
- `data/price_walk_harvest/descent_runs.jsonl.gz`: the descents (`descent_from_AA_I`, from the I-th string the walk from
  class AA took; `start` is `D2_from_AA:I`, which the tool reads).
- `data/price_walk_harvest/below_runs.jsonl.gz`: the walks below the line (`below_D4_from_START`).
- `data/price_walk_harvest/harvest_summary.json`: for each run its counts and its start's, for each walk the path of
  steps taken (step, letters, rows, 1-cycles on the main path, and for the walks below the line 4 L + Y);
  `published_met`, `known_met`, `new_strings` and `stored_before` (the stored strings by length, as above).
- `data/price_walk_harvest/new_strings.txt.xz`: the new strings.

## Tests

`tests/test_price_walk_harvest.py` reads every line: one walk from each published class with its settings, each region's
1-cycle and seed drawn again from the run's seed, every string taken a superpermutation with its counts and a lower
changed cost, the summary's counts, the published, stored and new strings (the new ones looked for again in every other
data file, by string and by name, and the one of issue 140's strings met again), the starts of the descents and of the
walks below the line read again by the tool, and with numba and PySAT replays of the first steps of the walk from class
1 and of the descent from class 51.

## Limits

- One walk of 150 regions from each class, with one price (D 2, MU 1) and regions of 80.
- The descents tried 1,000 regions around each of three strings and the walks below the line 300 around each of seven.
  "None" holds for the region and the price asked; a string below the line, if there is one, may need more than a region
  of 80 at once.
- A region of a walk with D 4 can need several GB of memory. Two of the walks below the line (from published class 78
  and from the walk from class 42, step 23) were stopped by the memory limit of the container (13.35 GiB for all runs
  together) and run again from the start with the same seed, so with the same regions; the data holds the whole runs.
- The census counts the strings the data holds written out; strings held only by name or by main path are not in it. The
  islands of issue 86 (`data/mirror_finish/islands_*.jsonl.xz`) hold theirs by main path and finish; their main paths
  have 30, 90 or 120 1-cycles.
