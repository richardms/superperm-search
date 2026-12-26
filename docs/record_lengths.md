# 5,904 at the record's own lengths

Issue [#143](https://github.com/richardms/superperm-search/issues/143) (26 December 2026, Claude, own container only). Sampler `experiments/every_path/sample_parts.py` ([gap lengths](gap_lengths.md)), data in `data/record_lengths/`, tests in `tests/test_record_lengths_data.py`. No string came out.

## In short

- **Beyond the lists.** A string of 5,904 made of a main path and loops needs a main path of value 20, which has at least 40 rows. Our complete lists without symmetry decide every such main path of the record's make to 58 rows ([every path](every_path.md)) and of the wider make to 54 rows ([wider make](wider_make.md)); the published direct search that our notes record found none on any main path of up to 64 rows, with one program ([every path](every_path.md), section 4). The record's own main paths of 5,905 have 62 to 74 rows. Rows 65 to 70 extend beyond that reported general search. Earlier searches of selected families already cover some paths there (see section 4).
- **The record's make, 59 to 70 rows: 4,157 main paths sampled, all dead,** each within 15 steps of our exact search.
- **The wider make, 55 to 62 rows: 3,132 main paths sampled, all dead,** each within 36 steps of our exact search.
- **The wider make is the record's own.** Only 1 of the 91 known main paths of 5,905 (70 rows) is of the record's make; the other 90 use rows of 5 or the joins 312, 213 and 132.

## 1 The samples

Both samples are systematic: random parts of the complete list, where part p of P holds every P-th prefix of the first rows in the order of the search (the split), and every main path of value exactly 20 in the part that passes the first test is kept.

| sample | make | rows | parts | split | steps | seconds of one core | main paths |
|---|---|---|---|---:|---:|---:|---:|
| record | rows of 6, 4, 3; joins 321, [4321] | 59 to 70 | 20 of 10,000 (seed 143) | 16 | 38,035,457,760 | 3,211 | 4,157 |
| wider | rows of 6, 5, 4, 3; every join of three letters, [4321] | 55 to 62 | 40 of 100,000 (seed 1432) | 12 | 6,301,877,307 | 1,699 | 3,132 |

A part walks every prefix shorter than the split to find its own; the steps leave that walk out. With six joins and four row lengths the walk to 16 rows costs more than the part, hence the split at 12 for the wider make. Beyond 62 rows a part of the wider make of this size takes hours, so 63 to 70 rows would need a sampler that draws prefixes at random instead of walking them.

## 2 The record's make, 59 to 70 rows

| rows | 59 | 60 | 61 | 62 | 63 | 64 | 65 | 66 | 67 | 68 | 69 | 70 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| main paths | 242 | 316 | 369 | 366 | 471 | 450 | 396 | 400 | 371 | 311 | 277 | 188 |

The parts hold 5 to 1,697 main paths each. Two pairs are one main path read both ways, so 4,155 are different; none is a palindrome. Our exact search (`settle`, 1,000 steps) proves all 4,157 dead, median 2 steps, at most 15, in 11 seconds for all of them.

By these parts the whole list at 59 to 70 rows holds roughly 2 million main paths that pass the first test (counting both reading directions), about a million different ones, and listing them would take about 18 days of one core: the lister spends about 9 million steps for each main path that passes.

## 3 The wider make, 55 to 62 rows

| rows | 55 | 56 | 57 | 58 | 59 | 60 | 61 | 62 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| main paths | 31 | 78 | 130 | 237 | 355 | 499 | 758 | 1,044 |
| of the record's make | 7 | 10 | 5 | 23 | 12 | 37 | 38 | 68 |

The 40 parts are very uneven: 18 hold none, one holds 2,167. All 3,132 are different and none is a palindrome. 200 are of the record's make; those of 55 to 58 rows are in the complete list of [every path](every_path.md) and dead there too. Our exact search proves all 3,132 dead, median 2 steps, at most 36, in 7 seconds for all of them.

By these parts the whole list at 55 to 62 rows holds roughly 8 million main paths that pass the first test, and listing it would take about 50 days of one core.

## 4 What this says

- All 7,289 sampled entries died within 36 steps without SAT. They represent **7,287 distinct main paths up to reversal** across the two samples. Of these, 45 also occur in the complete record-make list through 58 rows ([#109](https://github.com/richardms/superperm-search/issues/109)).
- At 59 to 70 rows the four archives checked by [value20_overlap.py](../experiments/every_path/value20_overlap.py) contain 411 distinct earlier negatives from #102, #105 and #132. Of these, 277 have 65 to 70 rows, including 200 of the record's make. Neither sample matches any of the 411 up to reversal. This comparison covers only those archives and exact route matches.
- Listing dominated these runs. The estimates of 18 and 50 core-days extrapolate listing time from uneven parts. The samples cover 1 in 500 and 1 in 2,500 of the **parts** respectively. The fractions of all passing paths can differ. The cost of finishing the remaining paths is unknown, and neither sample excludes a finish on an unsampled path.

## 5 Files and commands

| File | What |
|---|---|
| `data/record_lengths/sample_record_value20_59_to_70_rows.jsonl.gz` | the record-make sample, one line per main path: `route`, `rows`, `value`, `part` of `nparts`, `of` (main paths of that row count in the part that pass the first test; all were kept), `record_make`, and the verdict of our search (`tool`, `result`, `steps`, `seconds`) |
| `data/record_lengths/sample_wider_value20_55_to_62_rows.jsonl.gz` | the wider-make sample, the same fields |
| `data/record_lengths/counts.json` | each part's size (steps, seconds, main paths that pass the first test by row count) and both tables by row count |

```
python experiments/every_path/sample_parts.py 70 20 59 10000 100000 s20_70.jsonl PARTS          # seed 143
python experiments/every_path/sample_parts.py 62 20 55 100000 100000 w20_62.jsonl PARTS --make all3,4321 6543 --split 12   # seed 1432
python experiments/long_palindromes/decide.py OUT.jsonl 1 1000 30 IN.jsonl    # our search, then SAT
```

PARTS is `sorted(random.Random(seed).sample(range(NPARTS), N))` with N = 20 and 40. `tests/test_record_lengths_data.py` (5 tests, under a second) checks that every main path that passes in each part is stored, the counts of both samples, and that the verdicts hold and a few are found again. The runs were in my own container, alongside other runs.
