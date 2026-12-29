# Between the kernel end and the Pantone end (issue 50)

What this is for and the results: `docs/between_ends.md`.

| File | What it does |
|---|---|
| `census6.py STRINGS.txt[.xz] [OUT.csv]` | step profile of every shortest six-symbol string, read as a main path with whole 2-cycles |
| `extend.py GOAL L DELTA JOINS CAP PROCS OUT.jsonl [STRIP]` | extends every known working main path at either end by up to L rows of total value DELTA and gives each extension to `settle` |
| `walk.py GOAL OUT.jsonl L DELTA0 JOINS CAP PROCS GENS BEAM` | repeats the extension on what was found, as long as something works |
| `build_strings.py IN.jsonl OUT.jsonl` | writes out and checks the strings of working main paths, one per distinct string |
| `usable.py [ROUTE N]` | how many whole 2-cycles could bring each 1-cycle that is off a main path |
| `two_ends.py GOAL L DELTA JOINS CAP PROCS OUT.jsonl STRIP` | cuts STRIP rows off both ends of every given main path and lays both ends anew at once (issue 267) |
| `bare_middle.py L DELTA JOINS CAP PROCS OUT.jsonl` | the record's middle alone (every known main path of 5,905 that holds it, cut back to it) with both ends laid anew, either possibly empty (issue 267) |
| `record_middle.py ROUTE...` | reads a main path as the record's middle with a left and a right end (issue 267) |
| `decide_open.py RUN.jsonl CAP` | settles the open main paths of a run again with a bigger node cap |
| `finish_all.py OUT.jsonl RUN.jsonl...` | every finish of every working main path of the runs, the strings, and which classes are new against `data/` (issue 267) |

Results are in `data/between_ends/`:

- `profiles_n6.csv`: the 14 step profiles of the 45,116 shortest six-symbol strings.
- `strings_5906_record_type.jsonl.gz`: new strings of 5,906 whose main path is a known main path of 5,905 with a few more rows. One per line: `length`, `route`, `rows`, `cycles` (1-cycles on the main path), `loops`, `score`, `repeats`, and the `string` in canonical form (symbols renamed in order of appearance, the smaller of the two reading directions).
- `extensions_*.jsonl`: the extensions that were not dead, for each run named in the write-up.

Issue 267 (`docs/menu.md`) is in `data/menu/`: the runs one and two letters longer and at 5,905 with both ends at once, every working main path with its reading and finishes, and the new strings.

Needs `superperm/routes.py`, `superperm/forest.py`, `data/route_training_set/` and `experiments/sym_chains/chains.py` (for the list of joins), and numba.

Tests: `python -m pytest tests/test_between_ends.py tests/test_two_ends.py tests/test_menu_data.py`.
