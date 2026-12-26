# Between the kernel end and the Pantone end (issue 50)

What this is for and the results: `docs/between_ends.md`.

| File | What it does |
|---|---|
| `census6.py STRINGS.txt[.xz] [OUT.csv]` | step profile of every shortest six-symbol string, read as a main path with whole 2-cycles |
| `extend.py GOAL L DELTA JOINS CAP PROCS OUT.jsonl [STRIP]` | extends every known working main path at either end by up to L rows of total value DELTA and gives each extension to `settle` |
| `walk.py GOAL OUT.jsonl L DELTA0 JOINS CAP PROCS GENS BEAM` | repeats the extension on what was found, as long as something works |
| `build_strings.py IN.jsonl OUT.jsonl` | writes out and checks the strings of working main paths, one per distinct string |
| `usable.py [ROUTE N]` | how many whole 2-cycles could bring each 1-cycle that is off a main path |

Results are in `data/between_ends/`:

- `profiles_n6.csv`: the 14 step profiles of the 45,116 shortest six-symbol strings.
- `strings_5906_record_type.jsonl.gz`: new strings of 5,906 whose main path is a known main path of 5,905 with a few more rows. One per line: `length`, `route`, `rows`, `cycles` (1-cycles on the main path), `loops`, `score`, `repeats`, and the `string` in canonical form (symbols renamed in order of appearance, the smaller of the two reading directions).
- `extensions_*.jsonl`: the extensions that were not dead, for each run named in the write-up.

Needs `superperm/routes.py`, `superperm/forest.py`, `data/route_training_set/` and `experiments/sym_chains/chains.py` (for the list of joins), and numba.

Test: `python -m pytest tests/test_between_ends.py`.
