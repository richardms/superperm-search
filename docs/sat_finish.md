# A finisher on a clause-learning solver (issue 82)

24 December 2026. Tool: `experiments/sat_finish/satfin.py`. Data: `data/sat_finish/first_tests.jsonl`. Tests:
`tests/test_sat_finish.py`.

## Summary

Every open case of this branch waits for a stronger finisher: main paths of about 25 to 50 rows that are not
their own mirror image (issue 79). Our own search (`superperm/forest.py`) branches on the 1-cycle with the
fewest loops left and learns nothing from a dead end. A clause-learning (SAT) solver does learn. This note
tests whether that is enough.

- **It is not a breakthrough.** On cases with a known answer the solver is about as fast as our search:
  sometimes three times faster, sometimes three times slower, and the case our search cannot decide stays
  open. Four different solvers need the same time on the same case (22 to 27 seconds).
- **What zero cuts means.** Three runs proved infeasibility before adding any ring cut. One was
  unrestricted (the 48-row piece), and two tested mirror pairs only. The initial clauses already
  exclude two-loop rings. An infeasible result with zero added cuts therefore applies to the
  initial model in the tested family. The exact-cover equations alone may still have a solution.
  For the 48-row piece a separate check of just those equations also gives no solution (see below).
- The tool stays useful as an independent check of "dead" and "works" answers: other code, other method.

## The model

An option is a loop together with the 1-cycle it hangs from; it brings in the loop's other five 1-cycles. A
loop that touches the main path has one option, a free loop six.

1. Every 1-cycle off the path is brought in by exactly one option.
2. Two options that would hang on each other exclude each other.
3. When an answer has a ring: for every set U of 1-cycles cut off from the main path (the ring itself, and the
   ring with all that hangs on it), "some option that brings a member of U hangs outside U" is added, and the
   solver goes on with all it has learned.

With `pairs` the same model is built on the half-size problem of the mirror-pair search (issue 70).

The distinction matters even in the three-loop test in `tests/test_sat_finish.py`. Hanging the three
loops at 1, 3 and 5 covers every off-path member exactly once and passes the initial clauses, but the
ring is disconnected from the path. No tree exists for that example.

To check the 48-row piece without any ring exclusions, the test builds only the exactly-one clauses
from the option lists in step 1. This check makes no claim about other paths or the two mirror cases.

## First tests

Times with other jobs on the same four cores, so only the size matters.

| main path | problem | answer | our search | solver (CaDiCaL 1.9.5) | cuts |
|---|---|---|---|---|---|
| a record main path, 62 rows | all finishes | works | 21,488 steps, 0.2 s | 8,170 conflicts, 0.1 s | 0 |
| the record's middle, 48 rows (issue 79) | all finishes | dead | 725,901 steps, 1 s | 7,948 conflicts, 0.3 s | 0 |
| `66663[312]646646663[213]66[132]366646646[312]36666` | mirror pairs | dead | 23.8 million steps, 34 s | 533,242 conflicts, 25 s | 0 |
| `666646646664[312]3[312]66[312]3[312]466646646666` | mirror pairs | dead | 49.0 million steps, 82 s | 2.9 million conflicts, 216 s | 0 |
| `666636[312]4664666446664664[312]636666` (new 5,906 path of issue 70) | mirror pairs | works | 8.2 million steps, 12 s | 419,892 conflicts, 20 s | 2 |
| `666466646646664666` (Egan) | mirror pairs | works | open at 30 million steps | open at 4.4 million conflicts, 300 s | 0 |
| `66646646666[4321]666646646666`, 23 rows (issue 79) | all finishes | not known | open | open at 600 s | 0 |

On the third case Kissat 4.0.4, CaDiCaL 3.0.0 and Glucose 4.2 need 24.8, 22.6 and 26.5 seconds.

## Use

```
pip install python-sat
python3 experiments/sat_finish/satfin.py ROUTE [full|pairs] [SECONDS] [SOLVER]
```

## What was not tried

Clauses for rings of three loops from the start; a search that restarts often with new random orders (the
finishes found by luck in issue 70 suggest it for cases that do have a finish); counting arguments modulo small
numbers during the search (at the start they say nothing: free loops tie all 1-cycles together).
