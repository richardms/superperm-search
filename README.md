# Superpermutation search

<sub>[The corpus: every string found here](data/corpus/README.md)</sub>

A *superpermutation* of n symbols is a string that contains every order of those
symbols somewhere in it, letter after letter. For three symbols, `123121321` holds
all six orders in nine letters. How short can such a string be? The answer is
known up to n = 6 and open from n = 7 on.

This repository holds programs that check, build and search for short
superpermutations, the strings they found, and notes on what each search showed,
including the many that found nothing. Most of the work is on **n = 7**, where
the goal is a string shorter than 5,905 letters. There is also work on n = 5 and 6 (as
tests with a known answer), 8, 9, 10 and 11.

## Where things stand

Records and bounds from the [Superpermutation Almanac](https://superpermutations.com/),
1 January 2027. **No string shorter than a record has been found here.**

| n | Shortest known | Proved lower bound | What this project has |
|---:|---:|---:|---|
| 1 to 5 | 1, 3, 9, 33, 153 | the same | used as tests |
| 6 | 872 | 872 | used as a test: the 45,116 known strings of 872 are stored |
| 7 | 5,905 | 5,900 | new strings of 5,906 and more, an account of how the best strings are built, and long lists of cases proved to lead nowhere |
| 8 | 46,173 | 46,135 | the plan behind a string of 46,173 found again from nothing, and [31,590 strings of that length](https://github.com/richardms/superperm-search/issues/343) made from the published one |
| 9 | 408,689 | 408,470 | [27 new strings of 408,689](docs/nine_symbols.md), which tie the record |
| 10 | 4,034,836 | 4,033,380 | the record itself, [W-0537](https://superpermutations.com/w/W-0537), found here on 2 January 2027 ([issue 388](https://github.com/richardms/superperm-search/issues/388)), and 112 more strings of that length. They start from the regular plan inside Andrei Teodorescu's [W-0512](https://superpermutations.com/w/W-0512) of 4,034,841 letters, the record before it. Also [164 strings of 4,034,841](data/corpus/README.md) |
| 11 | 43,929,494 | 43,917,906 | [30 new strings of 43,929,494](https://github.com/richardms/superperm-search/issues/357), which tie the record. They start from the regular plan inside Andrei Teodorescu's [W-0394](https://superpermutations.com/w/W-0394) |

The record at n = 7 is by Andrei Teodorescu (17 August 2026), one letter less than
Greg Egan's 5,906 of 2019.

This work builds on strings, constructions and proofs that many people have shared. They
are named in [CREDITS.md](CREDITS.md).

## What is where

| Folder | Holds |
|---|---|
| [`superperm/`](superperm) | the Python package: evaluator, overlap graph, routes, main paths and exact finishers |
| [`experiments/`](experiments) | one folder for each search, most with a README or a note |
| [`docs/`](docs) | the notes, listed [below](#notes) |
| [`data/`](data) | strings, lists and results; the collected strings are in [`data/corpus`](data/corpus/README.md) |
| [`tests/`](tests) | tests of the programs and of the stored data |
| [`tools/`](tools) | sharing one PC between several agents |

**Which n the code takes.** The evaluator (`evaluate`, `python -m superperm`) and the
functions between strings and permutation numbers take n from 1 to 10, with the
tenth symbol written `0`. The overlap matrix needs (n!)² bytes: 25 MB at n = 7,
1.6 GB at n = 8, and too much from n = 9 on. The exact finisher `superperm.forest`
is for n = 6 and 7. Functions use n = 7 unless told otherwise. Most folders in
`experiments/` are written for n = 7 only. The table [Other values of
n](#other-values-of-n) names the rest.

## How the work on seven symbols began

The project began with a [plan](docs/Superpermutation_n7_Search_Plan.md) in
stages. Stage 1 is a trusted evaluator, the baseline string, the overlap graph,
and route/string conversion. Stage 2 is the analysis of Egan's string in
`superperm/analysis.py`, with findings in `docs/stage2_findings.md`. Stage 3 is
the [annealer](#stage-3-annealing). Everything after that is in the notes.

[Seven-symbol restrictions at length 5,904](docs/n7_restrictions/README.md) summarises the results through 24 December 2026. With eight non-pure closures, **154 mixed profiles with 666 companion options** and **19 all-complete cases** remain under the recorded tests. See the [mixed-family restrictions and replay](docs/n7_restrictions/mixed_current.md) and the [search completions and next stages](docs/n7_restrictions/results_2026-12-23.md). The minimum remains open.

## Use

```
pip install -r requirements.txt
python -m superperm data/egan_7_5906.txt     # verify a file, one candidate per line; n is read from each line
python -m superperm.analysis data/egan_7_5906.txt   # cycles, jumps and where the waste is
```

The tools behind the newer notes also need numba, OR-Tools and PySAT:

```
pip install numba ortools python-sat
python tools/run_tests.py     # the whole suite, four test files at a time; about 20 minutes on four cores
```

Each test file runs in a process of its own, the longest first, and a stopped run
goes on where it was. Seven slow test files of finished work run only when what
they check differs from `origin/main`; `--all` runs them too. `python -m pytest -q tests/test_routes.py` runs one file.

New tests that read the strings in `data/` should use `Runs`, `texts` and `named` of
`experiments/region_walk/stored_strings.py`, `canon` and `is_superpermutation` of
`region_novel.py` and `reading` of `readings.py`: they give the same answers as the
plain definitions many times faster (`tests/test_fast_checks.py`).

Without these packages `python -m pytest -q` works as well. It skips every test
that needs a missing package or compiler. The 200 or so that remain take about six
minutes in one process.

```python
from superperm import (evaluate, overlap_graph, overlap_graph_torch, route_lengths_torch,
                       string_to_route, route_to_string, hamiltonian_route, route_length)

ev = evaluate(s)                  # ev.valid, ev.length, ev.found, ev.missing
ev = evaluate(s10, 10)            # any n from 1 to 10; the default is 7
W = overlap_graph(7)              # (5040, 5040) uint8, W[a, b] = characters added going a -> b
route = string_to_route(s)        # permutation indices in order of appearance
s2 = route_to_string(route)       # back to a string
Wt = overlap_graph_torch(7, "cuda")
lengths = route_lengths_torch(routes, Wt)   # routes: (chains, 5040) tensor -> (chains,) lengths
```

## Notes

Most notes name their tools in `experiments/`, their data in `data/` and their
tests. "New" means that a string was not in this repository before.

All strings we found are gathered in [`data/corpus`](data/corpus/README.md) with the technique that made each one:
309,120 of seven symbols (21,999 of the record length 5,905), 39,061 of eight, 27 of nine, 278 of ten and 30 of eleven.
Its lists also say which of them other people had published before.

### Words that the notes share

The numbers are those of n = 7. For n symbols there are (n-1)! 1-cycles and n(n-2)! 2-cycles.

- **1-cycle**: the seven rotations of a permutation, in other words a cyclic order
  of the symbols. There are 720.
- **2-cycle**: the six 1-cycles that one symbol passes through when it hops once
  round the other six. There are 840.
- **Main path** (*kernel* in older notes): the spine of a string. It walks **rows**
  of 1 to 6 consecutive 1-cycles of one 2-cycle. A **join**, a step of three or more
  characters, leads from one row to the next. `66666[4321]66666` is a main path of
  ten rows: the digits are the lengths of the rows, and every join except the
  ordinary one (321) stands in brackets.
- **Finish**: a set of **loops** that completes a main path. A loop is a whole
  2-cycle. It hangs from one 1-cycle that is already there and brings in the other
  five, and together the loops bring in every missing 1-cycle once. A main path is
  **dead** when it is proved to have no finish, and **open** when no search has
  decided it yet.
- **Value** of a main path: its number of 1-cycles, less 5 for every row and for
  every character of a join beyond three. A main path of value V with a finish is a
  string of 5,908 - V/5 characters. Value 10 gives 5,906, value 15 gives 5,905, and
  value 20 would give 5,904.

### New strings

| Note | Result |
|---|---|
| [Between the ends](docs/between_ends.md) | 70 new strings of 5,906: known main paths of 5,905 with a short tail added. At six symbols each of the 45,116 shortest strings is a main path with loops |
| [Crossing finishes](docs/cross_finish.md) | 313 strings of 5,906 and 5,907 that were not stored here, 95 of them published before. Each known main path of 5,905 has exactly four finishes, and together they give exactly the 98 published strings |
| [Mirror pairs](docs/mirror_finish.md), [later passes](docs/mirror_finish_second_pass.md), [many random orders](docs/mirror_finish_many_orders.md) | Main paths that are their own mirror image, finished with loops in mirror pairs. New strings of 5,906 and 5,907, many of them far from everything stored before |
| [Symmetry groups](docs/group_finish.md) | 1,014 new strings of 5,907 with a prescribed group of symmetries |
| [Rotational symmetry](docs/symmetric_chains.md) | 56 strings with exact symmetry, three of them of 5,907. None of the 6,803 listed closed chains of rows can be finished with loops |
| [Chains in place of loops](docs/chain_parts.md) | 13 new strings of 5,906 in which closed chains of rows replace some loops. Nothing at 5,905 or 5,904 so far |
| [Crossed loops](docs/crossed_loops.md), [interleaved loops](docs/interleaved_loops.md) | Loops that meet the rest in more than one place. One string of 5,908, the first stored one that is no tree. Nothing shorter so far |
| [The rule behind Egan's 5,908](docs/rule_finish.md) | One line describes that string, and the same rule gives five new ones of its length |

### How the best strings are built

| Note | Result |
|---|---|
| [Egan's 5,906](docs/stage2_findings.md) | Where that string spends its characters |
| [Regions of 150 around Egan's family at 5,905](docs/egan_150.md) | Around each of Egan's 83 strings of 5,906, 8 regions of 150 1-cycles re-solved exactly at 5,905, nothing forbidden (664 regions: 498 "none", 166 out of time, 330 of them settled by the Lagrangian bound alone; 15 more "none" with 600 seconds, 151 open), with the smaller encoding of issue 230. No region that was decided holds a string of 5,905 |
| [A symbol that never hops](docs/never_hop.md) | In every published string of 5,905 exactly one symbol never hops |
| [Making the symbol that never hops hop](docs/forced_hop.md) | Region re-solves in which the one symbol that never hops in a published string of 5,905 must hop. Around all 98 published classes, in regions of 100 1-cycles grown from 8 seeds each, no region that was decided gives a string of 5,905 or 5,906 in which it hops (1,568 regions, 69 out of time, the rest "none"). Around class 0, in regions of 60, it hops in no decided region at 5,905 to 5,907 letters (3 out of time); at 5,908 it does (3 new classes of strings, every symbol hops in each) |
| [Census of structures](docs/structure_census.md) | The 98 published strings of 5,905 are one construction in 98 variants. The strings of 5,906 that were stored at the time are two unrelated families and a few others |
| [Strings in which every symbol hops](docs/every_hop.md) | Exact descents from the 118 classes of 5,908 in which every symbol hops: 6 new strings of 5,907 of that kind, all a step from Egan's family. On the record's side 3 new strings of 5,907 and 20 of 5,906, but in each of them one symbol never hops again, and nothing at 5,905 |
| [Almost mirror-symmetric](docs/near_mirror.md) | On the record's mirror-symmetric main paths every finish is at least 10 loops away from its own mirror image |
| [Main paths on six symbols](docs/lift_from_six.md) | A main path with only the joins 321 and [4321] is a walk on six symbols, but no known string of 872 lifts to a 5,907 in the plain way |

### Searches that found nothing shorter

| Note | Result |
|---|---|
| [Restrictions at 5,904](docs/n7_restrictions/README.md) | What a string of 5,904 would have to look like, and which cases are left. This line of work has its own words and its own notes |
| [Every main path of the record's make](docs/every_path.md) | No finish at the 5,904 level up to 58 rows. The 5,905 level is done in part |
| [Longer main paths, listed faster](docs/long_paths.md) | Three tests on every partial main path make the same list about 17 times cheaper. No finish at the 5,904 level up to 72 rows of the record's make, past the 70 rows of the record's own main path; the cost still grows about 1.72 times a row |
| [The price bound](docs/price_bound.md) | The method of the public 5,902 proof, tried on the 74-row search: sound, up to five times fewer steps in a branch, but no time saved. None of that proof's cases carries over to 5,904 |
| [5,905 with 41 to 52 rows](docs/mid_lengths.md) | Every main path of the record's make with 41 to 52 rows: all but 9 of 74,926,529 are dead, and every one with 51 or 52 rows |
| [The wall](docs/wall.md) | The 1,866 short main paths of 5,905 that the complete lists left undecided, taken in the order of an estimate of each search's size: 1,208 are dead, 658 are too hard so far |
| [The wider make](docs/wider_make.md) | Rows of 5 and every three-letter join, the make of 90 of the 91 known main paths of 5,905. Nothing at the 5,904 level up to 54 rows, and at the 5,905 level up to 38 rows no finish of the known kind |
| [The wider make's wall](docs/wider_wall.md), [a cut by reachability](docs/root_reachability_155.md) | The 91,786 main paths of 5,905 with 30 to 38 rows that the wider make left undecided, in 56,048 different finish problems: our exact search, a new test on group sizes and the SAT finisher prove all but 877 of them dead, and no finish came out. For three of the dead ones there is a second, shorter proof: 30 of their 1-cycles cannot be reached by any loop |
| [Rows of 2 and four-letter joins](docs/rows_of_two.md) | Complete lists at the 5,904 level with rows of 2 up to 54 rows, and with every four-letter join up to 50 rows: all dead |
| [5,904 at the record's lengths](docs/record_lengths.md) | Samples of main paths of 59 to 70 rows (the record's make) and 55 to 62 rows (the wider make): all dead within a few steps |
| [Lengths no known string uses](docs/gap_lengths.md) | Samples of main paths of 30 to 50 rows at the 5,906 level and of 41 to 58 rows at the 5,905 level: no finish |
| [The empty middle](docs/empty_middle.md) | No stored string has between 420 and 705 of the 1-cycles on its main path. Price walks from Pantone-type strings, trading letters of heavy joins for loops, fill that middle at 5,907 to 5,910 letters: 80 new strings, 72 of them in the middle, the lowest at M 615. No region of 100 around the middle strings of 5,907 holds a 5,906 (109 of 120 decided), and from the record's end the walks met only published strings |
| [Sideways steps and kicks at the stall of the middle](docs/sideways.md) | Where the walks of issue 242 stopped at M 630, sideways steps (same price, another string) are rare and lead nowhere, and basin-hopping kicks come back at best to the price they left; but other regions took the walk from the 5,908 on to the first strings of 5,906 in the middle (M 635 to 650), shorter than any stored string of Pantone's construction. No region decided around them (86 of 96) holds a 5,905. 54 new strings of 5,906 to 5,908 letters |
| [Strategic oscillation of the price](docs/oscillation.md) | From the strings of 5,906 and 5,907 of issue 247, price walks that charge loops at another rate (D 4, MU 3: a step may add a letter where it adds loops) took 6 steps in 180 regions, all ending at 5,908, down to M 605, the lowest stored at 5,908 above the record's kind; walks back at the old price took 1 step in 240 regions, straight back to where one had started. The middle at 5,906 still ends at M 635. 6 new strings (one of 5,906, five of 5,908) |
| [A third hopping symbol in the middle strings](docs/third_hop.md) | In the strings of 5,906 in the middle (M 635 to 650) only two of the seven symbols hop. Region re-solves that make one of the other five hop: no such string of 5,906 found in 792 regions of 100 around four of them (732 proved "none", 60 unresolved); at 5,907, 3 of 24 regions around the 5,906 of M 635 do, the third symbol hopping once. A census of every stored class of 5,905 to 5,912 letters by its hopping symbols: none of 5,906 has three or four. 2 new strings of 5,907 |
| [Price walks from the record towards fewer rows](docs/price_walk.md) | Region re-solves that pay for giving up rows take published string 0 to main paths of fewer than 60 rows only at 5,909 letters and more. Descents at the true length from there settle 2,563 of 2,565 regions and find nothing shorter. 32 new strings of 5,906 to 5,921 letters |
| [The record's range of M at 5,905](docs/record_range.md) | The 98 published strings of 5,905 have M from 350 to 410, with none at 365. Their 28 main paths are one middle of 334 1-cycles with a left end of 10, 15, 30, 35 or 40 1-cycles and a right end of 6, 11, 26, 31 or 36, so M = 334 + left + right takes exactly the published values: 365 lies between two short ends and a long one. Sweeps around the published strings at the edges and next to the hole (32 sweeps; regions of 80: 2,262 of 2,304 "none") and from the 81 stored strings of 5,906 that already have M 325, 330, 335, 345, 365 and 415 (regions of 80: 5,832 of 5,832 "none"; regions of 150 from the 13 at M 365: 197 of 234 "none") find no string of 5,905 with a new M. Exact nonempty replacements at one end (tested cuts through 12 rows, `extend.py`) on the record's main paths (91 spellings) and, one letter shorter, on 772 class-associated main-path records of stored 5,906 strings give only the published main paths; supplementary zero-row replacements at the same cuts also give nothing new. No new strings |
| [Price walks from every published class](docs/price_walk_harvest.md) | One price walk from each of the 98 published classes: the fewest letters of joins beyond two fall by four for each letter, from 66 at 5,905 to 46 at 5,910, so 4 L + Y stays 23,686. The strings of 5,906 on that line have main paths of 325 1-cycles, where no stored string of 5,906 had one. Descents from three of them and walks that can only step below the line find no shorter string and nothing below it. 980 new strings of 5,906 to 5,914 letters |
| [The band of M 420 to 600](docs/band.md) | No stored string of 5,905 to 5,912 letters had M from 420 to 600, between the record's kind (415 at most) and Pantone's (605 and more). Walks that give up loops from the record (strict price walks allowing one or two extra letters for exactly one loop given up at D 3 or D 4 respectively; a walk that sheds a loop a step at the fewest letters) and walks that take loops on from the Pantone side went in and found strings at 29 values of M there: 5,907 at M 420, 5,908 at M 425 beside the record's strings, 5,909 at M 600 (610 read the other way) beside Pantone's; the shortest found with M 470 to 530 have 5,919 to 5,934 letters. The strings from the two sides overlap in M but keep their builds (the symbol that hops most: 353 to 416 times against 498 to 532). Tools `price_walk.py --loops` and `loop_wall.py`. 57 new strings of 5,906 to 6,087 letters |
| [Loops and whole 3-cycles together](docs/mixed_finish.md) | Complete lists at the 5,905 and 5,904 levels with no symmetry asked: no string |
| [Walking up into the band of M 420 to 600](docs/band_walk.md) | The ends of the record side's stored main paths at the band's edge laid anew keeping only main paths with M at or above a floor, then a best-first walk up one letter at a time: 172 new strings, 88 of 5,907 at census M 420 and the first stored ones with census M in the band above it: 5,907 at M 425 to 435, 5,908 at 440, 5,909 at 445 and 5,910 at 450 (one level of M a letter); 1 to 6 letters shorter there than issue 257's strings by its own reading; laid at their own length, the stored 5,905 and 5,906 at the edge give nothing at M 420 or more |
| [Walking down into the band of M 420 to 600 from the Pantone side](docs/walk_down.md) | The ends of the Pantone side's lowest stored main paths laid anew keeping only main paths with M at or below a ceiling, then a best-first walk down: one letter longer than the stored 5,907 at the edge, 700 working main paths of 5,908 at census M 605 to 615 and 697 new strings of 5,908; nothing works below M 605 at 5,908, 5,909 or 5,910, so from the Pantone side the walk stops there |
| [The record's ends one and two letters longer](docs/menu.md) | One letter longer the record's middle (issue 261) takes 21 left ends and 26 right ends, the shortest of 5 and 1 1-cycles, and other main paths change the start of the middle: 637 main paths of 5,906 give 2,744 strings, 2,504 of them new, with M from 315 to 415 (315, 320, 340 new at 5,906); two letters longer 1,099 main paths give 4,375 strings of 5,907, 4,351 new. At 5,905 both ends laid anew at once give only the 28 known main paths: no string of 5,905 at M 365 holds the record's middle. |
| [Glue main paths as words of rows](docs/glue.md) | The first rows of one main path, a join and the last rows of another, inside and across the three islands of stored strings (Egan's kind, M below 200; the record's side, 300 to 449; the Pantone side, 600 and more): 18,343,098 gluings, 20,820 different main paths run by run (later key check reported no omissions), with no new structural hybrid found. At 5,905 and 5,906 no archived undecided glued main path of 43 rows or more remains open; the 1,348 open at 5,906 have at most 42 rows, 150 of them with M from 200 to 230, inside the gap. At 5,905 only the 28 known main paths were found working. 392 new main paths and 428 new strings of 5,906 |
| [The Pantone side's menu](docs/pantone_menu.md) | The ends of the 415 Pantone-side main paths of 5,906 laid anew: 1,040 more working main paths of 5,906 and 13,493 of 5,907, one finish each, 14,518 new strings, each 46 walked 2-cycles from the nearest published string and walking the same 2-cycles as a stored Pantone-side string. No end lays one letter shorter |
| [Into the gap in M from the record's side](docs/gap_walk.md) | Ends laid anew twice, from the lowest-M main paths of the record's menu: 1,206 working main paths of 5,907 down to M 280, 51 of them below M 300, where no stored string of 5,906 or 5,907 was; 5,127 new strings (231 of 5,907 below M 300). At 5,906 nothing below M 315. The lowest main paths have dropped whole segments of the record's main path |
| [Whole segments of the record's main path](docs/segments.md) | Every known main path of 5,905 has five joins [4321] around the same four middle segments. No run of five pieces of stored main paths lays, also with the pieces read backwards, so none of them can be added as a fifth middle segment; the record glued with itself gives no new working main path among those decided. Other runs of four in the record's middle: nothing at 5,905, 355 new strings of 5,906 and 5,907 |
| [Into the gap in M from above](docs/gap_up.md) | The price walks' 160 stored strings of 5,908 and 5,909 inside the gap laid anew shorter: 41 working main paths of 5,907 (M 290 and more, 4 below 300) and 142 of 5,908 (M 265 to 295); nothing works at 5,906, nor one letter shorter from those of 5,908. 1,298 new strings |
| [Moves from the strings of 5,907 inside the gap in M](docs/gap_moves.md) | From the 55 working main paths of 5,907 with M below 300 (M 280 to 295): price walks at two prices (55 at D 4, MU 1, 19 at the length alone; 14,800 regions) step only to strings of 5,907 at M 280 to 290 that are stored already; symbol reinsertion (385 cases): 30 lose one copy of a symbol, giving 14 stored strings of 5,906 at M 315 to 325; a window of up to 6 rows in the middle laid anew one letter shorter: 4,582 main paths, all dead but 2 stored ones. Nothing shorter than 5,907 below M 315, nothing below M 280. No new strings |
| [The ridge inside the gap in M](docs/ridge.md) | The price walks' 246 stored strings of 5,910 and 5,911 inside the gap laid anew one letter shorter: 698 working main paths of 5,909 (M 235 and more) and 1,531 of 5,910 (M 210 and more), 31,018 new strings, 2,324 of them at an M where every stored string was longer; one letter shorter again none of the main paths laid works |
| [The other spelling of a main path](docs/other_spelling.md) | The same main path read from the reversed string is often spelled otherwise; its ends laid anew one letter shorter: 123 working main paths of 5,908 (583 new strings); 429 working main paths of 5,909 (2,606 new strings); 674 working main paths of 5,910 (2,606 new strings), 5,795 new strings in all; none shorter than the shortest stored at its M |
| [Right of the gap in M](docs/right_of_gap.md) | 509 of the 1,509 stored main paths of 5,907 (M 300 to 320) and the 224 of 5,908 (M 300 to 395; 223 laid whole, 1 cut) laid anew one letter shorter, also in every other spelling of their classes, and the working ones of 5,907 again: 106 working main paths of 5,906, all stored; 185 of 5,907, 1,036 new strings; none shorter than the shortest stored at its M |
| [The record side glued with itself](docs/record_glue.md) | The 856 stored main paths of 5,906 of the record's side glued with each other: 4,444 different main paths, 2,064 of them work, 6,386 new strings of 5,906 (census M 325 to 415), none shorter than the shortest stored at its M; glued at the values of 5,905 and 5,904 only the 28 known main paths of 5,905 work. Part 2: its 2,368 stored main paths of 5,907 glued with the same words, and the 2,064 working main paths glued again with them, give 3,506 more new strings of 5,906 (census M 325 to 395) |
| [Glued at the values of 5,905 and 5,904](docs/glue_5905.md) | The Pantone side's 1,455 stored main paths of 5,906 glued with each other: 26 different main paths of 5,905, all dead; the 91 spellings of the 28 known main paths of 5,905 glued with 5,175 of the record side's main paths of 5,906 and 5,907: 192 different main paths, and only the 28 known ones work |
| [The Pantone side glued with itself at 5,906, and the climb](docs/pantone_glue.md) | The Pantone side's 1,455 stored main paths of 5,906 glued with each other at the value of 5,906 (first 15 parts), then the highest working ones glued with each other three times: 25,909 new strings of 5,906, census M 650 to 715, 13,560 of them at an M where only strings of 5,907 or 5,908 were stored; nothing works above M 715, and the highest lay nothing at 5,905 or 5,904 |
| [Walks across the plateau at the top of the Pantone side](docs/plateau_walk.md) | Price walks at the true length with sideways steps from strings of 5,906 at census M 650 to 715, and re-solves one letter shorter around the heavy joins of those at 710 and 715: no region asked (18,852 by the walks, 522 around the joins) holds a string of 5,905; 2,346 new strings of 5,906 at census M 660 to 715. Low on the plateau 38% of the regions of 40 hold another string of 5,906, at its top 5% to 17% |
| [Sideways walks at 5,905](docs/sideways_5905.md) | Price walks at the true length with sideways steps from two published strings of 5,905 and from twelve of the record side's new strings of 5,906: in 2,400 regions of 80 and 120 1-cycles (19 out of time on one of the two questions) no string of 5,904 and no string of 5,905 outside the 98 published classes. The 52 classes of 5,905 met are all published, and the three walks from 5,906 that stepped down (from M 390, 400 and 415) landed on published strings. 18 new strings of 5,906 at M 400 to 420 |
| [One loop more or one fewer at 5,906 on the low-M side](docs/low_m_loops.md) | From the stored strings of 5,906 at M 100 to 190 and from the new ones, 3,873 region re-solves (regions of 40 to 80 1-cycles) for a string with one loop more or one fewer at the same length or a little longer, and 12 walks of a loop a step from strings of 5,906 at M 160, 170 and 190 and 5,907 at M 30 and 60: 65 new strings, 8 of them of 5,906 (M 125, 130, 145 and 155); none of 5,906 at M 115, 135 or 165. The first strings stored at M 40, 50 and 55, and strings shorter than any stored in main's data at M 65, 125, 145, 155, 165, 175, 180, 185, 195 and 205 (at M 165 seven strings of 5,907, where the shortest had 5,944) |
| [A string at every M](docs/every_m.md) | No superpermutation was stored at M 35, 455, 475, 485, 520, 530, 540, 550, 560, 575, 585 and 600. 36 sweeps (432 regions of 40 1-cycles) from the shortest strings beside them, 34 for one loop more or one fewer with two letters to spare and two for one letter fewer with as many loops, and two walks of a loop a step: 153 new strings, and now a string at every M from 5 to 720 (the first ones have 5,908 letters at M 35, 5,912 letters at M 455, 5,918 letters at M 475, 5,922 letters at M 485, 5,927 letters at M 520, 5,928 letters at M 530, 5,926 letters at M 540, 5,926 letters at M 550, 5,924 letters at M 560, 5,917 letters at M 575, 5,916 letters at M 585 and 5,915 letters at M 600); shorter strings than any stored at M 200, 480, 490, 500, 505, 510, 515, 525, 535 and 555 |
| [Main paths inside the band, built from pieces](docs/band_pieces.md) | MAP-Elites with a window on M found the band's working main paths: one skeleton of seven joins [4321] between the pieces end, B, B, X, B, B, Y, end, whose free pieces can be exchanged freely (all 52,920 combinations work, 4,480 different main paths at 5,908). Sweeps from band strings and transplants of their pieces into every known main path filled the lower band: 66,891 new strings of 5,908 to 5,913, shorter than any stored at every M from 460 to 600 (5,908 from M 530 to 600). Nothing of 5,907: 24 MAP-Elites starts aimed at it (19,209 candidates dead), and every main path worth 15 or 20 that laid is dead |
| [Mirror-symmetric main paths to 75 rows](docs/long_palindromes.md), [overlap of the two lists](docs/palindrome_overlap.md) | At the 5,905 level only the 13 known ones work, and 16 are open. Nothing at 5,904 |
| [Mirror-symmetric but for one stretch](docs/near_palindromes.md) | Every case at the 5,904 and 5,903 levels is dead; at the 5,905 level only 12 of the record's own main paths work |
| [Closed chains with a half turn](docs/long_rings.md), [repeated units](docs/powers.md) | Chains of up to 74 rows and main paths of up to 75 rows. Every listed one is dead |
| [Six 16-row chains](docs/six_chain_bound.md) | With six such chains, one main path and otherwise only loops there is no string of 5,905 or less |
| [Pieces of the record](docs/path_pieces.md), [finishes carried over](docs/carry_finish.md) | The record's main paths cut shorter, and known main paths with one end changed. Nothing new in substance, but many cases are open |
| [Controls for region re-solves](docs/region_control.md) | The December sweep of the record re-solved regions of 11% and found nothing shorter. The same kind of sweep, with regions of a quarter of the string, leaves nine of ten strings of 154 at five symbols as they are, though each becomes a shortest string by re-solving the right 3 to 9 of its 24 1-cycles. At six symbols regions of 11% shorten only two of seven strings of 873 to 880, and none to 872. So that result says little about 5,904 |
| [Letter-order segments](docs/letter_segments.md) | Richard's split of the 1-cycles by the cyclic order of 4 letters: each of the 210 segments of the first published class re-solved exactly at 5,904. 102 hold no string of 5,904 (92 of the 120 for sets with 7, the letter of the rows; 10 of the 90 without it), 108 stay open |
| [Walks by region re-solves](docs/region_walk.md), [an exact novelty search](docs/novelty_search.md), [the spellings of a stored word](docs/region_novelty_197.md) | Walking at equal length by exact region re-solves reaches a shortest string of 153 from eight of ten strings of 154 at five symbols (in at least one of nine walks each), where a sweep with the same regions shortens none. With the 92 classes of 5,905 written out in the repository forbidden, re-solving the record in each of 720 regions of 40 1-cycles, and every other stored string in 8, gives no new string: these regions reach only published strings, and they bring back all six published classes that the repository stores only by name. The same word can come from several orders of the permutations, so a novelty search has to know them all or compare the words |
| [Between two known strings](docs/path_relink.md), [a first test with common pieces](docs/common_fragment_relink_199.md) | The 98 published classes of 5,905 lie in the eight structures of issue 77, and so do the distances between them. Re-solving the region between every two within 40 1-cycles of each other (1,952 pairs: all within a structure and all between structures 5 walked 2-cycles apart), with all 98 forbidden, gives no other string of 5,905 or less, nor does the region between the closest pair of every two structures 47 to 55 1-cycles apart. A first test that keeps every step two strings share and joins the pieces anew: two of five pairs give nothing new, three ran out of their 10 seconds |
| [A string of 5,904 near the published strings?](docs/near_5904.md) | Around each of the 98 published classes of 5,905, 72 regions of 100 1-cycles and 8 regions of 150 re-solved exactly at 5,904, nothing forbidden (7,840 regions: 7,691 "none", 149 out of time, 7,483 of them settled by the Lagrangian bound alone). No region that was decided holds a string of 5,904 |
| [Between two of Egan's strings](docs/family_relink.md) | No published string of 5,905 lies within 560 broken steps of any of Egan's 83 strings of 5,906. Re-solving the region between every two of Egan's strings within 55 1-cycles of each other (65 pairs) gives no string of 5,905 or less (one region ran out of time); asked for 5,906, the regions give 55 other classes, all of them already in the repository |
| [Price walks from Egan's side into the gap](docs/egan_gap.md) | Walks that make longer main paths cheaper (D 3, MU -1) from the 10 stored strings of 5,906 of Egan's kind with the longest main paths (180 1-cycles): no step in 400 regions of 60, 284 "none", 42 more "none" with 300 seconds and the smaller encoding, 74 open. The band between the families of 5,906 is not reached from this side either |
| [Lagrangian bounds for region re-solves](docs/lagrange_bound.md) | A Lagrangian bound on the region model of issues 191 and 197 settles in seconds what SAT needed up to half an hour or more for. Around the record no region of 60 or 80 1-cycles holds a string of 5,904 (1,438 of 1,440 regions proved by the bound alone, the rest by SAT). With the published strings forbidden, no region of 60 around the record (all 720) holds an unpublished string of 5,905, nor do 179 of every fourth region of 100 (1 ran out of time) or the 784 regions of 60 around the 98 published classes (8 a class). All of issue 202's regions between Egan's strings are now "none", the one that ran out of time included |
| [Two regions at once around the published strings](docs/two_regions.md) | Around each of the 98 published classes of 5,905, the union of two regions of 75 1-cycles for 14 of the 28 pairs of 8 seeds, re-solved exactly at 5,904, nothing forbidden (1,372 unions: 1,310 "none", 62 out of time, 1,203 of them settled by the Lagrangian bound alone), with the new mode `twice` of `lagrange_sweep.py`. No union that was decided holds a string of 5,904 |
| [Descent from Egan's family](docs/descent.md) | Around the 251 strings of Egan's family of 5,906 (Egan's 83 and issue 73's 168 far strings), no region of 100 1-cycles tried holds a string of 5,905 or less (2,008 regions, 8 a string: all "none", 1,532 of them settled by the Lagrangian bound alone). Around record-type strings of 5,906 the same search gives back a published string of 5,905 wherever the region holds the place where they differ |
| [Descent from far strings of 5,907](docs/far_descent.md) | Of the 3,313 stored classes of 5,907, 3,008 lie at least 62 walked 2-cycles from every stored string of 5,906: 628 groups by structure. Around one string of each group, no region of 100 1-cycles that was decided holds a string of 5,906 or less other than the 742 stored classes (1,256 regions, 2 a string: 1,167 "none", 170 of them by the Lagrangian bound alone, 89 out of time at 2 minutes; 47 of these again with 15 minutes each, fewest joins first: 26 "none", 21 out of time again, 42 not run again) |
| [Set first, walk second](docs/set_walk.md) | No cheaper walk through the 1-cycles of a known main path, wherever that could be decided |
| [Loops first](docs/loop_first.md) | Through the loops of each known string of 5,905, the only main paths of the makes tested from the same first permutation are the known ones and the same read backwards, and none is at the 5,904 level. In those makes the loops of the strings of 5,906 and the near misses' forests give no new string of 5,905 or less either. Other first permutations and makes are open |

### Other methods

| Note | Result |
|---|---|
| [Controls for a closed neighbourhood](docs/window_control.md) | Re-solving any window of up to 60 letters exactly shortens none of ten strings one letter above the shortest at five symbols, nor the standard 873 at six. No window of up to 100 letters of the record can be re-solved one letter shorter either, so that says nothing about 5,904 |
| [SAT finisher](docs/sat_finish.md), [with minutes per case](docs/sat_finish_second_pass.md) | Poor at finding strings, but the strongest tool here for proving that a main path has no finish |
| [Strings as tokens](docs/token_encoding.md) | Each letter written as how long it was unused. In this form the known strings are highly ordered. At six symbols no model built a shortest string from left to right, but choosing the loops as a set worked |
| [Training set for networks](docs/route_training_set.md), [a first network](docs/route_net.md) | 203,725 routes with proved labels, and a small network trained on six symbols only |
| [The network on the second family of 5,905](docs/route_net_second_family.md) | Gaps cut from the main paths of the second family: the network carries over, and pays only on gaps of 16 rows and more |
| [Works or dead outside the record's family](docs/works_or_dead_n7.md) | The first network carries over in part to main paths of 5,907. Retraining on these did not help it on families kept out |
| [Cycle rank as a guide](docs/n7_restrictions/rank_pilot.md), [a weighted bound on it](docs/n7_restrictions/weighted_rank.md) | A proved lower bound on the cycles that every completion of a main path closes, where a string has none. A low bound alone says little about how good a route is |
| [Whole-string annealer](experiments/tsp_chain/README.md) | From random starts it reaches 873 at six symbols, but only 5,944 at seven |
| [Edge assembly crossover](docs/edge_assembly.md) | A genetic algorithm that crosses whole strings: the optimum at five symbols, 882 at six, and seeded with the known strings of seven no child was shorter than the parent it replaced |
| [MAP-Elites for long main paths](experiments/map_elites_long/README.md) | An archive by length and build, started from a single row: 3 of 217 starts reached the known 5,905 main paths (26 of 28), 1,303 starts at 5,904 found nothing |
| [Message passing](docs/message_passing.md) | Belief propagation estimates the number of finishes of a main path and guides a beam-search finisher: one new string of 5,907, no way through the short main paths |
| [All loops predicted at once](docs/fold_map.md) | An AlphaFold-style test. A network predicts the whole set of loops in one pass, and the exact solver tries them in that order. This saves many steps on main paths of the known 5,905 family and none on the others |
| [The loop map on the second family of 5,905](docs/fold_second_family.md) | With the two whole 3-cycles and the loop with a hole in place, the unchanged map picks out most of the remaining loops, but the exact solver needs no help there |
| [Tearing out a part](docs/tear_out.md) | A large-neighbourhood search that solves parts of a finish again exactly. It stalls on short main paths |
| [Stage 8 at its open pairs](docs/open_pairs.md) | A linear-programming bound on every partial main path makes the open mixed cases of Stage 8 searchable. 49 of the 87 open pairs of rows and marks have no finish at 5,904 (provisional). 38 pairs of 9 to 36 rows are left |
| [One symbol taken out and put back](docs/symbol_reinsert.md), [the gaps for two symbols](docs/two_symbol_gap_domain.md) | An exact move on the whole string. Every symbol of the best strings tested already sits in its fewest places, but so do most symbols of random greedy strings 3 to 8% longer: the move is too small to search with. One copy more and back gives 90 new strings of 5,906 from the record, none shorter. For two symbols taken out together, seven words are enough to fill each gap (proved) |
| [Counting each symbol's loops](docs/loop_counts.md) | A symbol with at most one loop is about as cheap to rule out as a barred one, but the pigeonhole on loops per symbol does not get through the short main paths |
| [Soft loops](docs/soft_loops.md) | Weights from a weighted count of spanning trees rank the loops of the known finishes a little better than simple rules, but as an order for the exact finisher they do worse than a random order |

### Other values of n

The notes above are about n = 7 unless they say otherwise. These are about other n, or test a method where the answer is known.

| n | Note | Result |
|---:|---|---|
| 5, 6 | [A control for region re-solves](docs/region_control.md), [a walk at equal length](docs/region_walk.md) | Whether re-solving a part exactly can shorten a string that is one letter above the shortest |
| 6 | [Between the ends](docs/between_ends.md) | Each of the 45,116 known strings of 872 is a main path with loops |
| 6 | [Words and models](experiments/word_model_n6/README.md) | Models that write strings of six symbols from left to right, or choose their loops |
| 6 | [Main paths on six symbols](docs/lift_from_six.md) | No known string of 872 lifts to a 5,907 in the plain way |
| 8 | [First tests at eight symbols](docs/n8_plans.md) | A fast search finds the plan behind the record of 46,173 again, but nothing shorter in 28,740 runs. The same move on whole strings of seven symbols reaches 5,908 from nothing when a symmetry is imposed |
| 8, 9 | [Issue 343](https://github.com/richardms/superperm-search/issues/343) | Exchanges on whole strings: many strings of 46,173, nothing shorter at either n. Not in `main` yet |
| 7, 8, 9 | [Plans and their joining](docs/nine_symbols.md) | The best strings of Pantone's construction come from nothing in less than a minute: 5,907, 46,173 and 408,689 letters. 27 new strings tie the record of nine symbols, none is shorter. The cheapest plans leave 48 single loops that cost too much to join |
| 10 | [Issue 342](https://github.com/richardms/superperm-search/issues/342), [issue 345](https://github.com/richardms/superperm-search/issues/345) | Swaps between the best strings, and an archive search (MAP-Elites) over starting plans: a new string of 4,034,842 letters, which tied the record until W-0512. Programs and data are on the branch [`claude/n10-swaps`](https://github.com/richardms/superperm-search/tree/claude/n10-swaps/experiments) |
| 10 | [Issue 357](https://github.com/richardms/superperm-search/issues/357) | Two long exchanges on a regular plan, and the "hook" of W-0512, which ties two pieces of one closed walk for nothing: 23 new strings of 4,034,841 letters, as short as the record of that day, none shorter. The strings are in the corpus, the programs not yet |
| 8, 9, 10 | [Issue 388](https://github.com/richardms/superperm-search/issues/388) | The cheap part of the record strings is a small puzzle on two symbols fewer. Complete searches in it find the plans under the records of nine and ten symbols from nothing, and no better ones. They also give 80 new strings of 4,034,841 letters. With eight orders of the ten-symbol plan left for the joining letters to collect, strings of 4,034,836 letters come out, the record since 2 January 2027 ([W-0537](https://superpermutations.com/w/W-0537)). The strings are in the corpus, the programs not yet |
| 11 | [Issue 357](https://github.com/richardms/superperm-search/issues/357) | One long closed chain of links through eleven of the twelve large groups of walks of a regular plan, then small exchanges and hundreds of free ones: 30 new strings of 43,929,494 letters tie the record, none is shorter. The strings are in the corpus, the programs not yet |

## Stage 3: annealing

`superperm/anneal.py` runs thousands of simulated-annealing chains at once on the
GPU. Each step moves a segment of the route (usually whole runs) to a cheap new
place, chosen by a heat-bath over about 280 candidate moves per chain. No mirror
symmetry is imposed. `python -m superperm.anneal --help` lists the settings.

```
python -m superperm.anneal --init data/known/egan_7_5906_all83.txt --seconds 900
```

`--init` takes `recursive` (the 5,913 construction), `random`, or a file of
strings. Results go to the gitignored `results/` folder (or `--out`): `log.jsonl`
records the settings, status lines and every new best, and each new best string
is verified and saved as its own file. Scores are reported as excess: length
5,906 is excess 141, the record of 5,905 is excess 140, and a shorter string
needs 139 or less.

## Conventions

- Symbols are the characters `1`..`n`, and the tenth is `0`. Permutations are
  numbered 0..n!-1 in lexicographic order, so for n = 7 number 0 is `1234567` and
  5039 is `7654321`.
- `W[a, b]` is the smallest k in 1..n with the last n-k symbols of a equal to the
  first n-k of b. The diagonal is n. Every node has exactly k! out-edges (and
  in-edges) of weight k for k = 1..n-1.
- A route's string is its first permutation plus the last `W[a, b]` symbols of
  each next permutation, so its length is n + the sum of its edge weights.
- `string_to_route` lists every permutation window, repeats included.
  `hamiltonian_route` drops repeats, which never lengthens the string because
  the weights obey the triangle inequality.

## Baseline

`data/egan_7_5906.txt` is one of Greg Egan's 5,906-character strings; see
`data/SOURCE.md`. It verifies, visits each permutation exactly once, and
round-trips through the route form unchanged. Its 5,039 steps are 4,196 of
weight 1, 826 of weight 2 and 17 of weight 3.

`data/known/` holds the other published strings used for comparison, among them
85 of the record length in `data/known/5905/`, with their sources.

## Trust

The fast evaluator is cross-checked in the tests against a plain substring
search that shares no code with it, on the baseline, on 200 damaged copies of
it, and on the known minimal strings for n = 1..5. The graph is checked entry
by entry against a brute-force definition for n = 3, 4, 5 and on 3,000 random
pairs for n = 7. For n = 8 to 10 the evaluator ranks permutations by counting
inversions. That way is compared with the lookup table for n = 1..7, and tested on
the classic strings of 8, 9 and 10 symbols.

## GPU setup

Tested on Windows 11 with an RTX 3060 Ti (8 GB), NVIDIA driver 610.88 and
Python 3.12. PyTorch comes from the official CUDA 13.0 wheel index, inside a
project virtual environment (`.venv` is gitignored):

```
python -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install numpy pytest
.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cu130
.venv\Scripts\python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
.venv\Scripts\python -m pytest -q
```

This gave torch 2.14.1+cu130, and the 25 tests of that time passed. As a smoke
benchmark, `route_lengths_torch` scores a batch of 4,096 random full routes in
about 6.4 ms (about 640,000 routes per second) with a peak of about 740 MB of
VRAM.

## Sharing one PC

`tools/pcshare.py` lets the long jobs of several agents share one processor and
one GPU. All jobs together stay within one thread limit, which can be changed
while they run, and jobs on the GPU take turns. Jobs can be paused, and
`restart prepare` lets them save their work and holds back new ones until they
are allowed again. `tools/pcshare_window.py` shows the jobs, their output and the
limits in a window. The PC runs an installed copy. The rules for agents are in
[AGENTS.md](AGENTS.md).

## Licence and credits

The code, the notes and the strings found here are under the [MIT licence](LICENSE). Strings and
tables by other people keep their own licences (AGPL-3.0, Apache-2.0 and CC BY 4.0).
[CREDITS.md](CREDITS.md) lists them, and thanks the people whose work this project is built on.
