# MAP-Elites for long main paths

Issue [#295](https://github.com/richardms/superperm-search/issues/295), 29 December 2026 (Claude). A redesign of the search of #286. The tables, the reversal, the short-interval bank and the test of forced loops follow its `escape.cpp`; `perm.dat` and `graph.txt` are its files.

**Result.** From a single row, 3 of 217 starts reached known 5,905 main paths, 26 of the 28 known ones between them and no other. At 5,904, 1,303 starts found nothing, 600 of them at full length.

## What is different

* Every run starts from one row of 6. No stored path is used.
* Only main paths of `MINR` (60) rows or more count as candidates. The archive has a cell for each length (in threes), number of four-letter joins, usable loops of the most blocked symbol, number of unusual three-letter joins, value and gaps.
* Moves that copy, mirror, swap or drop stretches and whole blocks between four-letter joins.
* A parent loses rank each time it is used (`DEC`). Before this, runs kept returning to two families that are dead.
* The exact search runs on every candidate, up to `CAP` steps.
* Joins are the three-letter ones and [4321] (`K1=1`).

The archive's axes were chosen after comparing cold candidates with the 91 known main paths, so the test is not blind. The starts are unrelated to them; the design is not.

## Runs

| Target | Setting | Starts | Edits | Core-hours | Result |
|---|---|---:|---:|---:|---|
| 5,905 | earlier versions and other settings | about 400 | | 3.4 | every candidate dead |
| 5,905 | `DEC=.05` | 66 | 423 million | 0.7 | one start (seed 42005) reached a known 5,905, at edit 14,934,974 |
| 5,904 | several, some from the pool of cold 5,905 candidates | 100 | 652 million | 1.1 | every candidate dead, none at the step cap |

Times are of the search alone. All 5,905 candidates that reached the step cap were then decided: the two spellings of the known path work, 17,539 checks (some repeated) are dead. In four 5,904 runs written out in full the candidates are 611 spellings of 169 paths, 74 to 81 rows long. That is longer than the complete lists of 5,904 reach (70 rows).

## Overnight run, 29 to 30 December

`job.py` on one thread of Richard's PC, 22:47 to 08:00. Every fifth seed aimed at 5,905.

| Target | Starts | Edits | Result |
|---|---:|---:|---|
| 5,905 | 151 | 1.385 billion | 2 starts (seeds 200595 and 200735) reached known main paths |
| 5,904 | 603 | 3.015 billion | 2,904 candidates, all dead, none at the step cap |

The PC's summary lists 11 finishes and 11,170 candidates left at the step cap, all at 5,905. The ten seeds with several open candidates were run again in the cloud and gave the same counts; the 32 with one were run again for 5 million edits. Their 5,374 different candidates are all decided: 59 spellings work, each a known main path, the rest are dead. `overnight_working.txt` holds the 59.

Two main paths count as the same here when they visit the same 1-cycles in the same order, read either way. Seed 200735 reached 24 of the 28 known classes, seed 200595 reached 14, together 25; with seed 42005 of the evening before, 26.

**The two targets were not searched equally.** A start ends at 5 million edits unless it has a candidate at the step cap. No 5,904 start had one, so all 603 ended there, while the 5,905 starts with one went on to 20 million. The 5,904 result is therefore weaker than the number of starts suggests.

## Last run, 30 to 31 December: equal length

600 new starts at 5,904 (seeds 400000 to 400599), 20 million edits each whatever they found.

| Where | Starts | Edits | Candidates | Dead |
|---|---:|---:|---:|---:|
| Richard's PC, one thread, until it was interrupted | 515 | 10.3 billion | 12,609 | 12,609 |
| Cloud workspace | 85 | 1.7 billion | 2,116 | 2,116 |
| Together | 600 | 12.0 billion | 14,725 | 14,725 |

Candidates are counted per start, so the same main path can count more than once. None reached the step cap. The PC figures are counted from its part files.

At 5,905 the search succeeds in about 1 start in 70 (3 of 217). If a 5,904 were as easy to reach, 600 starts would be expected to find it about 8 times. That speaks against a 5,904 of the build these axes favour (60 to 110 rows, three-letter joins and [4321]). It is not a proof, and says nothing about other builds.

For the evening's runs alone: one success in 66 starts is too few to give a rate. The 5,904 effort is small, so it says little about whether a 5,904 exists.

## Use

```sh
g++ -O3 -march=native -std=c++17 -o mapl mapl.cpp
TG=15 WM=.1 WO=0 DEC=.05 WN=.1 MINR=60 K1=1 BUILD=3 CAP=20000 TOUR=32 QUIT=4000000 ./mapl 15000000 42005 > run.txt   # about 100 s
python judge.py decided.jsonl 10 run.txt
```

`TG` is 15 for 5,905 and 20 for 5,904. Arguments are the edits per start and the seeds. `QUIT` ends a start early when it has no candidate at the step cap. `POOL=FILE` adds routes to the start. Run in this directory.

`job.py` runs many seeds side by side in small resumable parts (for the shared PC, with `--checkpoint`).
