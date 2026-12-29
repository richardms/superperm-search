# Into the gap in M from the record's side: strings of 5,907 with M from 280 up

GitHub issue 277 (29 December 2026, Claude, own container only). Tools: `experiments/between_ends/extend.py` (issue 50), `experiments/sat_finish/sat_list.py` (issue 82) and `experiments/between_ends/finish_all.py` (issue 267). Data: `data/gap_walk/`. Tests: `tests/test_gap_walk_data.py`.

The stored strings of 5,906 and 5,907 fall into islands by M, the 1-cycles on the main path (issue 273, `docs/glue.md`): Egan's kind below 200, the record's side from 300 to 449, the Pantone side from 600. On main of 29 December no stored class of 5,906 (5,097 classes) or of 5,907 (26,679) has M from 200 to 299 in the census reading (`gather.main_path_of`, the lower of the two directions); 35 of the 1,878 of 5,908 have M 275 to 295 and 125 of the 551 of 5,909 have M 250 to 295. How low can M go on the record's side at 5,906 and 5,907?

In short: at 5,907 down to 280, at 5,906 not below 315. Laying the ends anew on the lowest main paths of the record's menu (issue 267) and again on what that gives, with the SAT finisher deciding what `settle` leaves open, gives 51 working main paths of 5,907 with M from 280 to 295 and **231 new strings of 5,907 inside the gap**, in all 5,127 new strings (87 of 5,906, 5,040 of 5,907), 0 to 9 walked 2-cycles from the nearest published string: the record's side, not a new structure. The lowest drop whole segments of the record's main path: every known main path of 5,905 has 5 joins [4321] between its segments, the lowest working one of 5,906 (M 315) has 4, the lowest of 5,907 (M 280) 3; `docs/segments.md` (issue 281) has why none can be added. Cutting one more segment off, at 5,907 and one letter longer at 5,908 (M 205 to 240), gives no main path that works among those decided.

The lowest working main path of 5,907:

`41[312]666466636666[4321]666646646666[4321]666646646666[4321]666636664666[312]14` (52 rows, M 280).

## What was run

`extend.py STARTS L DELTA all3 CAP 1 OUT CUT` cuts CUT rows off one end of each start (each end in turn, the left one through the mirror image) and lays back every run of one to L rows whose value is that of the rows cut plus DELTA (DELTA -5 is one letter longer, 5 one letter shorter, 0 the same length), with the five joins of three letters, that lays without meeting a 1-cycle twice; `settle` decides each with CAP nodes. `sat_list.py OPEN.jsonl OUT.jsonl SECONDS 1` gives what stays open to the SAT finisher. Round 1 starts from the 27 working main paths of 5,906 with M 330 or less in `data/menu`; round 2 from the 24 working main paths of 5,907 with M 300 or less that round 1 had given when its first run (with a cap of 100,000) was stopped at 06:40 UTC and started again with a cap of 10,000 (`r1_67` is that second run, to its end; it gives 94 working main paths of 5,907 with M 300 or less, so round 2 started from some of them only); the cuts from the main path of M 280, cutting 13, 14, 15 rows (a whole segment with its join).

| Run | From | To | Rows cut | Laid back, at most | settle cap | Main paths laid | Work at once | Dead | Open | SAT finisher (seconds a case) | Of them working | Dead | Open after it | Lowest M working |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| r1_6 | the 27 of 5,906 with M 330 or less | 5,906 | 8 | 10 | 100,000 | 61,872 | 75 | 61,774 | 23 | all (60) | 1 | 22 | 0 | 315 |
| r1_67 | the 27 of 5,906 with M 330 or less | 5,907 | 8 | 10 | 10,000 | 4,564,273 | 241 | 4,555,712 | 8,320 | all (60) | 1,019 | 7,301 | 0 | 280 |
| r2_7 | the 24 of 5,907 with M 300 or less | 5,907 | 8 | 10 | 10,000 | 1,278,843 | 26 | 1,242,820 | 35,997 | all (60) | 228 | 35,769 | 0 | 280 |
| r2_6 | the 24 of 5,907 with M 300 or less | 5,906 | 8 | 10 | 10,000 | 8,931 | 0 | 8,453 | 478 | all (60) | 1 | 477 | 0 | 315 |
| cut7_s13 | the one of 5,907 with M 280 | 5,907 | 13 | 6 | 10,000 | 99 | 0 | 22 | 77 | all (60) | 0 | 73 | 4 | - |
| cut7_s14 | the one of 5,907 with M 280 | 5,907 | 14 | 6 | 10,000 | 44 | 0 | 44 | 0 | - | 0 | 0 | 0 | - |
| cut7_s15 | the one of 5,907 with M 280 | 5,907 | 15 | 6 | 10,000 | 462 | 0 | 110 | 352 | some (60, then 30) | 0 | 115 | 237 | - |
| cut8_s13 | the one of 5,907 with M 280 | 5,908 | 13 | 6 | 10,000 | 5,013 | 0 | 1,097 | 3,916 | part of those with M 240 (10) | 0 | 1,308 | 2,608 | - |
| cut8_s15 | the one of 5,907 with M 280 | 5,908 | 15 | 6 | 10,000 | 22,000 | 0 | 5,886 | 16,114 | none | 0 | 0 | 16,114 | - |

## At 5,907

| M | 280 | 285 | 290 | 295 | 300 | 305 | 310 | 315 | 320 | 325 | 330 | 335 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Working main paths | 1 | 3 | 13 | 34 | 60 | 98 | 139 | 150 | 147 | 197 | 257 | 107 |
| Not in `data/menu` | 1 | 3 | 13 | 34 | 60 | 98 | 137 | 140 | 120 | 143 | 187 | 49 |
| New strings | 2 | 12 | 51 | 166 | 302 | 512 | 720 | 754 | 594 | 706 | 991 | 230 |

## At 5,906

| M | 315 | 320 | 325 | 330 | 335 | 340 |
|---|---:|---:|---:|---:|---:|---:|
| Working main paths | 1 | 4 | 9 | 18 | 25 | 19 |
| Not in `data/menu` | 0 | 0 | 2 | 7 | 9 | 5 |
| New strings | 0 | 0 | 7 | 25 | 35 | 20 |

## One segment fewer

From the main path of M 280, a segment cut off with up to 6 rows laid back: at 5,907 429 laid main paths stay open in `settle` (M 205 to 245, 38 to 45 rows); the SAT finisher on them: 188 dead, 199 not given, 42 open. One letter longer, at 5,908, 20,030 stay open (M 205 to 240); the SAT finisher at 10 seconds on part of those with M 240: 1,308 dead, 18,697 not given, 25 open. None of those decided works.

## The glued main paths of 5,907

The 1,502 glued main paths of issue 273 worth 5,907 with M 200 or more and 36 rows or more that `settle` left open, given to the SAT finisher longest first at 30 seconds a case (all of them, in two parts: the finisher was stopped for the walk and later went on with the rest) and one of them again at 300 seconds: 1,211 dead, 291 open. None works.

## Files

- `gap_walk_summary.json`: the starts, every run (starts, lengths, cut, ends laid back at most, cap, laid, `settle` and SAT counts, lowest M working), the counts by length (working main paths, those in `data/menu`, by M, finishes, new strings by M, their distances), the stored classes of 5,906 to 5,909 with M 200 to 299, the glued main paths' verdicts.
- `laid.jsonl.xz`: every laid main path that `settle` did not prove dead: run, route, rows, M, `settle` (works or open), the SAT finisher's verdict and seconds where it was given.
- `main_paths.jsonl.xz`: every working main path once (`extend.ident`): length, route, rows, M, runs, whether `data/menu` has it, and for the others every finish (loops; `new`: the line of the string in `new_strings.txt.xz`).
- `new_strings.txt.xz`: the new strings (canonical forms, by length and then sha256), not added to `data/corpus/`.
- `glue_sat_5907.jsonl.xz`: the glued main paths of 5,907 with their SAT verdicts.
