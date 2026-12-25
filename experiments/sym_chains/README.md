# Closed chains with rotational symmetry (issue 48)

What this is for, the proofs and the results: `docs/symmetric_chains.md`.

| File | What it does |
|---|---|
| `symforest.py UNIT K CAP [SEED] [N]` | finishes the closed chain UNIT x K with whole 2-cycles chosen in orbits of its symmetry; prints works / dead / open and the string |
| `chains.py JOINS MMAX VMIN_UNIT VMIN TMAX SHARD NSHARDS OUT.npz [KLIST]` | lists every closed symmetric chain with units of up to MMAX rows, and makes the first test |
| `decide.py OUT.jsonl CAP SHARD NSHARDS CHAINS.npz ...` | each listed chain once: first test, then `settle` (any whole 2-cycles) |
| `cp_open.py DECIDED.jsonl OUT.jsonl SECONDS WORKERS` | CP-SAT on the chains `settle` left open |
| `cp_route.py ROUTE SECONDS [WORKERS]` | CP-SAT for one route, with levels up to the number of 2-cycles (a proof when it says dead) |
| `small_units.py JOINS MMAX VMIN OUT.jsonl [CAP] [SEEDS]` | symmetric strings from short units |
| `verify_sym.py FILE.jsonl` | checks strings and their symmetry without the repository's code |

Results are in `data/sym_chains/`:

- `symmetric_strings.jsonl`: one string per line with `length`, `k` (order of the symmetry), `unit`, `relabel` (the images of 1 to 7), `V`, `rows`, `classes`, `joins`, and `repeats` (permutations visited again, for strings with a join 132 or 213).
- `chains_all4_m24*.jsonl`: the verdict for every listed two-, three- and four-fold chain and for the five-fold chains of value 20 (`first` = passes the first test, `any` = dead / works / open with any whole 2-cycles). `chains_all4_m20_fivefold_low*`: the five-fold chains of value 10 and 15. `*_cp.jsonl`: the ones decided by CP-SAT.
- `small_units_*.jsonl.gz`: every chain of the two scans of short units with all joins, with `res` = works / dead / open for a symmetric finish.

The search in `symforest.py` depends on the random order: a chain can stay open with one seed and be finished in a second with another. `small_units.py` tries several.

Tests: `python -m pytest tests/test_sym_chains.py` (about a minute; needs numba, and ortools for two of the tests).
