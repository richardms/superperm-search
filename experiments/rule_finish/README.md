# Rule finish and repair finishers (issue 47)

Write-up: `docs/rule_finish.md`.  Everything runs from the repository root and needs numba; `cuts.py` needs
ortools.

| file | what it does |
|---|---|
| `rulefit.py TEXT [TEXT ...]` | rules that a main path fits, and the checked strings they give with no search for loops |
| `read_rules.py STRINGS.txt` | reads known strings as rules: share of 1-cycles the best rule explains |
| `rule_census.py LMAX VMIN OUT.jsonl` | exact list of short main paths that fit a rule |
| `repair.py TEXT [MOVES TEMP SEEDS]` | random repair on a forest of loops (finishes long main paths in seconds) |
| `lns.py TEXT [SECONDS SEEDS]` | random repair, then exact re-solving of small regions |
| `color.py TEXT [MOVES SEEDS]` | every 1-cycle names its loop; annealing on the penalty |
| `grow.py` | `Problem`, `carry`, `start_before`: carry the loops of one finish over to a changed main path |
| `cuts.py TEXT [SECONDS WORKERS]` | CP-SAT on the cover model with cuts for floating pieces |

"works" always comes with loops that build a checked string.  No tool here proves that a main path has no
finish, except `cuts.py` when CP-SAT itself reports the model infeasible.

Data in `data/rule_finish/`: `strings_5908_by_rule.jsonl` (6 strings from the main path `5`: `still` symbol,
`side`, the table `hops`, and `known_before`), `rule_census_*.jsonl` (main paths that fit a rule).
