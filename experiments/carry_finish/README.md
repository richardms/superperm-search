# Carry a finish to a changed main path (issue 75)

Write-up: `docs/carry_finish.md`. Data: `data/carry_finish/`. Tests: `tests/test_carry_finish.py` (4 seconds).
Builds on `experiments/cross_finish` (`every.py` lists every finish that contains given loops).

```
python3 experiments/carry_finish/carry.py 666466646646664666 6664666466466646665 data/known/egan_7_5906_all83.txt
python3 experiments/carry_finish/pool.py          # the short main paths with stored finishes
python3 experiments/carry_finish/run.py [FOLDER]  # rebuild data/carry_finish (5 minutes); FOLDER: more stored strings to compare with
```

| file | what it does |
|---|---|
| `carry.py` | `end_changes(route, cut, add, gain)`: main paths with the right end changed; `carry(from, finish, to, extra)`: every finish of `to` that keeps the loops of `finish` that still fit; `backwards(route, loops)`: the same string read from the other end |
| `pool.py` | `known_finishes()`: stored finishes of the main paths with at most 40 rows |
| `run.py` | the runs of the write-up |

The short-path trials at 5,906 and 5,907 found only re-readings, including three loops replacing the
final rows `366`. A limited search can miss other finishes.
