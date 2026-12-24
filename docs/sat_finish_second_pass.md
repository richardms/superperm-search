# The clause-learning finisher with minutes instead of seconds (issues 82, 48, 75, 70)

24 December 2026. Continues `docs/sat_finish.md`, which compared the finisher on a clause-learning solver
(`experiments/sat_finish/satfin.py`, PySAT with CaDiCaL 1.9.5) with our own search at 20 to 30 seconds a case
and found them about equal. This second pass gives the solver 5 to 15 minutes a case and runs it over the
cases that our own searches left undecided. New tool: `experiments/sat_finish/sat_list.py` (runs a list,
appends one line per main path, can be started again). Data: `data/sat_finish/`.

Words as in the earlier write-ups. A main path of value V gives a string of 5908 - V/5 symbols once it is
finished with loops: value 10 a 5,906, value 15 a 5,905. "Dead" rules out a finish in the requested family.
The initial formula requires exact coverage and also forbids two loops hanging from each other.
A zero cut count means no further ring constraints were added during solving. It does not by itself
establish infeasibility of exact coverage alone. "Open" means the time ran out. "Full" asks for any finish, "pairs" only for
finishes that are their own mirror image (the half-size problem of `docs/mirror_finish.md`).

## 1. The two undecided two-fold chains of issue 48: both dead

Issue 48 listed 6,803 closed chains with rotational symmetry that could give 5,904 to 5,906. None has a
symmetric finish, and 6,801 were proved to have no finish at all. Two stayed undecided after 25 minutes of
CP-SAT each, and later after 300 million steps of our own search and with each single symbol barred:

| chain | as a main path | rows | value |
|---|---|---|---|
| `364666466646666[4321]6666` twice | `6666364666466646666[4321]6666364666466646666` (cut at a four-letter join) | 38 | 15 |
| `4446664666446664666` twice | `44466646664466646664446664666446664666` | 38 | 10 |

A finish of the first would have been a string of 5,905 on a 38-row main path, far from the record's
construction. The solver settles both:

| main path | CaDiCaL 1.9.5 | Glucose 4 |
|---|---|---|
| `6666364666466646666[4321]6666364666466646666` | dead, 167 s, 1.89 million conflicts | dead, 354 s, 1.88 million conflicts |
| `44466646664466646664446664666446664666` | dead, 84 s, 1.16 million conflicts | dead, 223 s, 1.23 million conflicts |

Both solvers rejected the initial formula for each path. Beyond the exact-cover clauses, it contains
1,032 distinct two-loop exclusions on the first path and 940 on the second. These exclusions are
necessary for a tree. Thus **all 6,803 listed chains of issue 48 are dead**, and there is no
5,905 on that 38-row main path. For comparison, the plain search `superperm.forest.settle` with 120 random
orders at 2 million steps each (8 minutes a chain) decided neither. File `two_fold_chains.jsonl`.

Cutting the first chain just after row 15 starts the path at row 16. With this starting permutation,
the chain and path visit the same 210 classes and forbid the same loops. The second chain already
starts at the cut. Both closed values are 10. Removing a four-letter join raises the first open
value to 15, while removing a three-letter join leaves the second at 10.

## Files (`data/sat_finish/`)

| file | what |
|---|---|
| `two_fold_chains.jsonl` | section 1: one line per main path and solver |

The solver needs `pip install python-sat` (MIT licence). Nothing else in the repository depends on it, and the
tests of this write-up are skipped without it. Do not ask PySAT's Kissat for these runs: it stops the whole
program, because it cannot be called again after a limit on conflicts.
