# Fast search for n=8 plans

The n=8 record, 46,173 letters, comes from a *plan*: for each of the 120 cyclic orders of six symbols either one row
(a start and a length 1 to 6) or none, with every row landing on the start of another. The plan costs Q (6 minus the
length, added over the rows). It falls apart into closed trails, and joining those costs J more letters:

    length = 46,085 + Q + J        record: Q 64, J 24        46,172 needs Q + J = 87

- `worm.py`, `sworm_core.py`: undo one row's link and repair at the loose ends until the plan is closed again.
- `sworm.py`: the same on plans that a chosen relabeling group of the six symbols leaves unchanged.
- `price3.py` (12 December): joins the trails and builds the string, which is checked permutation by permutation.
- `run_plans.py PROCESSES STOP_EPOCH OUTDIR`: the long run. `plan_summary.py OUTDIR`: what it found.
- `cut.py`: every way to refill rows cut out of a plan at a given cost.
- `pack_sel.json`: the record's plan. `echols_sel.json`: the plan of a 46,178 string (Q 92, J 1).

`run_plans.py` asks for more processes than it may get: under `pcshare` they share whatever processors are free.

`fill_free.py`, `fill_plans.py` and `../tour_anneal/fill_tours.py` started the long runs on a shared PC. They take
only the threads that nobody else asked for. The paths at their top belong to that PC, and they need its `pcshare` tool.
