# Mirror finish (issue 70)

Main paths that are their own mirror image, finished with loops in mirror pairs. A bar restricts only the added loops.
The main path can still move a barred symbol in a two-letter step. Write-up with all results: `docs/mirror_finish.md`. Strings and tables: `data/mirror_finish/`.
Tests: `tests/test_mirror_finish.py`.

Everything runs on one core in seconds to minutes; nothing here needs a GPU or the PC.

## Finish one main path

```
python3 experiments/mirror_finish/finish.py ROUTE CAP [SEED] [SYMBOLS]
```

- `ROUTE`: a main path as in `superperm/routes.py`, for example `666646646636636646646666` or `66666[4321]66666`.
- `CAP`: limit on search steps (about 700,000 steps a second).
- `SYMBOLS`: nothing = try every single symbol the mirror renaming keeps in place; `5` or `1,5` = bar these
  symbols in added loops; `two` = every pair (two kept symbols, or two the renaming swaps); `plain` = no bar, all
  finishes in mirror pairs.

```
python3 experiments/mirror_finish/finish.py 666646646636636646646666 6e6 0 5     # one of Egan's 5,906 strings, 6 s
python3 experiments/mirror_finish/finish.py '66666[4321]66666' 2e6 0 1,5          # a new 5,907 main path, 1 s
```

A result is `works` (the string is built and checked), `dead` (a proof, but only for that family: mirror pairs
with those symbols barred) or `open` (the limit was reached). A path that is not its own mirror image, or whose
mirror map keeps a 1-cycle in place, is refused with the reason (`mirror.setup`).

## Search many main paths

```
python3 experiments/mirror_finish/list_paths.py 13 10 all4 paths.jsonl        # value >= 10, up to 13 rows per half, all 28 joins
python3 experiments/mirror_finish/run_list.py paths.jsonl results.jsonl 5e6 4 0 99 1   # one barred symbol, 4 processes
python3 experiments/mirror_finish/collect.py strings.jsonl results.jsonl      # the strings, checked again, with novelty
python3 experiments/mirror_finish/verdicts.py verdicts.jsonl.gz one=results.jsonl
```

`run_list.py` appends to its output, so a run can be stopped and resumed, and a later run with a larger limit
redoes only the open cases. `more_seeds.py` reruns the cases that worked with other random orders: different
orders mostly give different strings.

## Files

| file | what it does |
|---|---|
| `mirror.py` | the mirror map of a main path, the centre lemma, the half-size problem of pairs, the search on it |
| `finish.py` | barred symbols, building and checking the string |
| `list_paths.py` | mirror-symmetric main paths grown from the centre, any joins, by value |
| `run_list.py`, `more_seeds.py` | many paths at once |
| `collect.py`, `verdicts.py`, `summary.py` | strings and verdict tables for `data/mirror_finish/`, and the tables of the write-up |
| `relatives.py` | how close a new finish is to the published ones: loops shared under the best renaming and direction |
| `given_levels.py` | how hard the rest is when part of a known finish is given |
| `tried/` | what did NOT work on the half-size problem: five solvers with one runner (`tried/run.py`), and `tried/budget.py`, the family "one symbol hops at most K times" |

## Data (`data/mirror_finish/`)

| file | content |
|---|---|
| `strings_mirror.jsonl` | every string found: length, main path, rows, value, symbols barred in loops (`never_hop`), steps, loops, `known_before`, the string |
| `verdicts.jsonl.gz` | one line per case (family, main path, barred symbols): works, dead or open, with the steps |
| `relatives.txt` | output of `relatives.py` |
| `paths_value10_to_35_rows.jsonl.gz` | 3,364 mirror-symmetric main paths of value 10 or 15, three-letter joins plus an optional central `4321` |
| `paths_value10_four_letter_joins.jsonl` | the 247 paths with a four-letter join (3 of them also in the list above) |
| `paths_value5_to_23_rows.jsonl.gz` | 5,012 mirror-symmetric main paths of value 5 or more, up to 23 rows |
| `paths_value15_to_41_rows.jsonl.gz` | 882 mirror-symmetric main paths of value 15: three-letter joins up to 41 rows, all 28 joins up to 39 rows |
| `paths_value20_to_52_rows.jsonl` | the 70 mirror-symmetric main paths of value 20 up to 52 rows, each with the verdict of the exact search for any finish (all dead) |
