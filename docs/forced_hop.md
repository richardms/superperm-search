# Making the symbol that never hops hop

GitHub issue 233 (28 December 2026, Claude, own container only). In every published string of 5,905 exactly one symbol
never hops (issue 72, `docs/never_hop.md`). This note asks what it costs to make that symbol hop when only one region
of the string may change. Around all 98 published classes, in regions of 100 1-cycles grown from 8 seeds each, no
region that was decided holds a string of 5,905 or 5,906 that lets it hop (784 regions at 5,905 and 784 regions at
5,906: 69 out of time, the rest "none"). Around published class 0, in regions of 60 1-cycles grown from 24 seeds, it
cannot hop at 5,905 (all 24 regions), at 5,906 (all 24 regions) or at 5,907 (21 of 24 regions decided, 3 out of time);
at 5,908 5 of the 24 regions give a string in which it does (8 "none", 11 out of time). In regions of 100 (8 seeds) at
5,907: 3 "none", 0 found, 5 out of time. In regions of 150 (8 seeds) at 5,906: 4 "none", 0 found, 4 out of time. With
the one the first probe found, the strings found fall into 3 classes, all new; every symbol hops in each.

## The question

- A symbol **hops** when the string takes a 2-letter step away from a permutation that starts with it (`abcdefg` then
  `cdefgba`). Every published string of 5,905, the 70 strings of 5,906 of the record's kind (issue 72) and the 980 new
  strings of the harvest of price walks (issue 226, pull request 229) have exactly one symbol that never hops; 39 of
  Egan's 83 strings of 5,906 have none, and so do 28,622 of the 45,116 shortest strings at six symbols. On the
  record's main paths it is the symbol of the third level of their build (`docs/never_hop.md`).
- So that symbol marks the one construction we know at 5,905. A string that differs from a published one only in a
  region and lets it hop would change that labelled property. It need not be a new canonical class or a different
  construction: another symbol could become the never-hopping one. The least length for the specified region and
  label measures the cost of changing that property within the model.

## The re-solve

`experiments/never_hop/forced_hop.py`: the region re-solve of issue 191 with the Lagrangian bound of issue 206 (as
`region_novel.novel` uses it: joins whose reduced cost does not fit the room the bound leaves are dropped), and one
more clause: at least one of the joins whose letters make the symbol hop. The letters of a join from p to q of k
letters are p and the last k letters of q; the symbol hops in them when two neighbouring windows that are permutations
lie two letters apart and the first starts with it, as `hops.py` reads a whole string. Outside the region the string
is the start's own, where the symbol never hops, so the clause asks exactly for a hop inside the region, and "none"
proves that the region holds no string of at most the target that lets it hop (joins of at most 4 letters). Regions
are those of `region.sweep` (issue 191), grown from every E-th seed 1-cycle as in `lagrange_sweep.py around`; the
budgets use the smaller encoding of issue 230 (`--card kmtotalizer`).

- `tests/test_forced_hop.py` checks the reading of hops against `hops.py` on every join at four and five symbols, and
  the least length at which `forced` finds a string against an exact Held-Karp search on 120 small regions of strings
  of 33 and 153 to 155 letters, with both encodings: in 89 of them the symbol cannot hop at all with joins of at most
  4 letters, in the other 31 it costs 1 to 6 letters more.
- At the start's own length the bound reaches the start's own cost (exactly in 690 of the 784 regions of 100, within
  2.13 letters in the others), so only the joins whose reduced cost fits in that room remain (1,622 to 7,462 in the
  regions of 100, 14 to 231 of them making the symbol hop) and SAT decides in seconds.

| Run | Regions | "none" | Found | Out of time | Joins kept for SAT | Of them making the symbol hop | Median seconds | Most seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All 98 classes, regions of 100, every 90th seed, at 5,905 | 784 | 772 | 0 | 12 | 1,622 to 7,462 | 14 to 231 | 1.8 | 147.1 |
| All 98 classes, regions of 100, every 90th seed, at 5,906 | 784 | 725 | 0 | 59 | 3,453 to 10,458 | 58 to 338 | 8.9 | 193.6 |
| Class 0, regions of 60, every 30th seed, at 5,905 | 24 | 24 | 0 | 0 | 1,002 to 1,191 | 6 to 33 | 0.2 | 0.7 |
| Class 0, regions of 60, every 30th seed, at 5,906 | 24 | 24 | 0 | 0 | 1,934 to 2,321 | 34 to 86 | 1.1 | 7.2 |
| Class 0, regions of 60, every 30th seed, at 5,907 | 24 | 21 | 0 | 3 | 3,273 to 3,911 | 70 to 146 | 37.3 | 320.4 |
| Class 0, regions of 60, every 30th seed, at 5,908 | 24 | 8 | 5 | 11 | 4,293 to 5,658 | 100 to 209 | 298.4 | 364.1 |
| Class 0, regions of 100, every 90th seed, at 5,907 | 8 | 3 | 0 | 5 | 5,803 to 6,857 | 139 to 216 | 317.3 | 361.8 |
| Class 0, regions of 150, every 90th seed, at 5,906 | 8 | 4 | 0 | 4 | 5,586 to 18,606 | 125 to 557 | 267.6 | 342.0 |

- The 12 regions of all 98 classes at 5,905 (regions of 100) that ran out of time were run again with 600 seconds
  each, fewest joins first: 2 "none", 0 found, 10 out of time again.
- The 3 regions of class 0 at 5,907 (regions of 60) that ran out of time were run again with 900 seconds each, fewest
  joins first: 0 "none", 0 found, 3 out of time again.

## Around class 0

Regions grown from every 30th seed 1-cycle (regions of 60) or every 90th (larger regions) of published class 0 (its
symbol 5 never hops), at most 300 seconds a region:

| Regions of | Seeds | Target | "none" | Found | Out of time | Median seconds | Most seconds |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 60 | 24 | 5,905 | 24 | 0 | 0 | 0.2 | 0.7 |
| 60 | 24 | 5,906 | 24 | 0 | 0 | 1.1 | 7.2 |
| 60 | 24 | 5,907 | 21 | 0 | 3 | 37.3 | 320.4 |
| 60 | 24 | 5,908 | 8 | 5 | 11 | 298.4 | 364.1 |
| 100 | 8 | 5,907 | 3 | 0 | 5 | 317.3 | 361.8 |
| 150 | 8 | 5,906 | 4 | 0 | 4 | 267.6 | 342.0 |

- Regions of 60 from seed 1234567 at 5,908: a string of 5,908 (canonical hash `77e55627412bffa8`), never-hopping
  symbols: none; new. 65 loops and a main path of 395 1-cycles (the start: 64 and 400), 72 rows (the start: 72), Y 78
  (the start: 76).
- Regions of 60 from seed 1267345 at 5,908: a string of 5,908 (canonical hash `b51d01faa0c68c23`), never-hopping
  symbols: none; new. 64 loops and a main path of 400 1-cycles (the start: 64 and 400), 74 rows (the start: 72), Y 79
  (the start: 76).
- Regions of 60 from seed 1467235 at 5,908: a string of 5,908 (canonical hash `155364614d16f321`), never-hopping
  symbols: none; new. 64 loops and a main path of 400 1-cycles (the start: 64 and 400), 74 rows (the start: 72), Y 79
  (the start: 76).
- Regions of 60 from seed 1523467 at 5,908: a string of 5,908 (canonical hash `155364614d16f321`), never-hopping
  symbols: none; new. 64 loops and a main path of 400 1-cycles (the start: 64 and 400), 74 rows (the start: 72), Y 79
  (the start: 76).
- Regions of 60 from seed 1567234 at 5,908: a string of 5,908 (canonical hash `155364614d16f321`), never-hopping
  symbols: none; new. 64 loops and a main path of 400 1-cycles (the start: 64 and 400), 74 rows (the start: 72), Y 79
  (the start: 76).
- The first probe (the same model in scratch code) found another string in the region of 60 from seed 1234567 at
  5,908: 5,908 letters (canonical hash `155364614d16f321`), never-hopping symbols: none; new. 64 loops, 74 rows, Y 79.
- Stored on main before this issue: 1,638 classes of 5,908, of which 115 have every symbol hopping.

## What it says

- Near the published strings the record's build is rigid: in no region that was decided can the symbol that never hops
  be made to hop at 5,905 or 5,906 (around all 98 classes, regions of 100), and around class 0 no region that was
  decided lets it hop below 5,908 letters, while 5,908 (3 letters more than the record) lets it in 5 of the 24 regions
  of 60.
- A string of 5,905 in which every symbol hops, if there is one, cannot be obtained by any of the decided
  single-region re-solves at 5,905 with joins of at most 4 letters. For the 784 size-100 queries across all
  published classes, 774 are decided after retries and 10 remain open; the 24 size-60 queries around class 0 are
  decided. Unsampled regions, unresolved queries and longer joins are not excluded. This is not a global restriction
  on strings of 5,905.
- Issue 238 (pull request 239) starts its descent from strings of 5,908 in which every symbol hops from these three
  strings, among others.

## What it does not show

- Joins of at most 4 letters only, and only the regions tried (8 of the 720 seeds of each class; 24 around class 0).
- Regions that ran out of time are open (`time_rows` in the summary).

## Files

- `data/forced_hop/forced_hop_runs.jsonl.gz`: one line per region (field `run`, then the line of `forced_hop.py
  around`); `data/forced_hop/forced_hop_summary.json`: per run the settings, the counts, the regions out of time and
  the strings found, and the stored strings of their lengths; `data/forced_hop/new_strings.txt`: the new strings
  found, one a line (added to [`data/corpus/`](../data/corpus/README.md) on 28 December).
- `tests/test_forced_hop_data.py`: every region once, the counts, every string found (every permutation, its hops, its
  kept pieces), and a few regions decided again.
