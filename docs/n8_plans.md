# First tests at n=8 (23 December 2026)

Question: does the route work carry over to n=8, and does n=8 teach us anything for n=7?

A *plan* is the skeleton of a string of the record's kind (46,173 letters): see `experiments/n8_plans/README.md`.
Length = 46,085 + Q + J, where Q is the cost of the rows and J the letters spent joining the closed trails.
The record has Q 64 and J 24. A string of 46,172 needs Q + J = 87.

## Cutting and repairing the best plans
- I cut one stretch from the first walk of each plan: 4 to 12 rows at every third start, 18 rows at a few, and 25 of the
  record walk's 27. Each cut left exactly one
  refill with the same number of rows and the same cost: the original. In the cuts where I also allowed up to two rows
  more or fewer and some change of cost, nothing else appeared.
- So exact search repairs a cut in well under a second and a network is not needed. The n=6 network and the habit table
  gave the same counts on every setting that finished (`net_on_cuts.py`; both rebuild all 4 to 12 row cuts, and 10 of 14
  cuts of 16 rows with one guess). The run was stopped before the longest cuts of the second plan.
- The exact loop solver (`superperm/forest.py`), which settles n=7 routes in milliseconds, did not finish the simplest
  n=8 route (one row) in 400,000 steps. The kernel method at n=8 would need a new finisher first.

## A fast search for plans
- One move: undo one row's link, repair at the loose ends until the plan is closed again. About 25,000 to 40,000 complete
  plans a second on one core. The December search priced about 8 a minute, though each was fully priced.
- Searching only plans that a relabeling group leaves unchanged makes it much stronger. The record's plan has such a
  group, of order 4, and with it the search finds that plan from an empty start within 8 seconds. Without any
  group it did not find it in a minute.
- New kinds of plan (Q, number of trails, shortest string built from them so far): (78, 10) 46,184; (84, 7) 46,186;
  (56, 27) 46,190; (48, 30) 46,198. None beats 46,173.
- Joining costs roughly 2 letters for each short trail (6 slices) and 1 for each long one. This is a rough fit on about 14
  plans. The long run uses it to choose plans.

## The same move on whole strings, for n=7
`experiments/tour_anneal/tour.py` gives every permutation one successor (steps of 1 to 4 letters) and repairs in the same
way, with no kernels, rows or loops assumed.
- n=5: 153, the shortest possible, in about a second.
- n=6: 873 from nothing. With a symmetry of order 3 the six best of 14 runs all gave 873, about 3 seconds a run; without symmetry
  2 of 4 runs gave it with a constant weight and none of 4 with a rising weight. It has not found 872.
- n=7: complete strings from nothing, no kernels involved. In 7 minutes on four cores (37 runs of 12 million moves): 5,908 three
  times with a relabeling that cycles six symbols (order 6), and 5,909 once with cycle type 3.2.2. Tours left separate at the end are
  opened and joined exactly. Every string is checked. The 5,908 strings use 2-letter steps only, like Egan's; the 5,909 string repeats
  two permutations. Runs: `experiments/tour_anneal/results/first_runs.jsonl`.
- Other symmetries were weaker at this run length: order 3 reached 5,914; orders 10 and 12 stayed at 5,936 or more.
- Counting (issue 48 has the full table): only cyclic groups can leave one closed tour unchanged. Cut at a 3-letter step, 5,904 needs
  order 2, 4, 5 or 10; cut at a 4-letter step, order 3 or 7. Order 6 cannot give 5,904 or 5,905 this way.
- `run_tours.py` is the long run over all cyclic symmetries.

## Overnight run, 23 to 24 December (PC, 3 to 4 threads each; `experiments/tour_anneal/results/overnight/`)
- n=8: 8,891 runs, 11.5 thousand million moves, 76 joins of 20 distinct plans up to renaming the six symbols. The shortest
  strings had 46,174 letters, including one from the known plan, which thorough joining takes to 46,173. Next came
  (80, 9) at 46,178, new in our searches, (88, 6) at 46,180 and (92, 4) at 46,181. No joined string reached 46,172.
- One gap: a worker crashed at 02:34 on a plan that falls into a single trail, with Q at most 96, and the plan was not saved.
  It would have beaten the record only with Q of 87 or less. About 800 shorter runs aimed at such plans did
  not find it again. Two-trail plans with Q 96 (46,182) are common. The crash is fixed and plans are now saved before joining.
- n=7: 415 runs. 35 strings of 5,908, 6 of 5,909 and 6 of 5,910, all checked; none shorter. 5,908 came from relabelings of types 3,
  3.3, 4, 4.2, 6 and 3.2.2. Orders 5, 7, 10 and 12 did not get below 5,911. Most use 2-letter steps only (862 of them).

## Second long run, 25 to 26 December (PC, 5 threads, 17:18 to 08:25; `n8_plans2.jsonl.gz` in the same folder)
- 19,849 runs, 25.6 thousand million moves (2.2 times the first run), 96 joins, no crash. Shortest 46,174 again.
- Of the 27 distinct plans joined, seven were absent from the first log. These were four with (Q 92, 2 trails), shortest
  46,178, and three with (Q 92, 3 trails), shortest 46,180. To compare plans as in `run_plans.py`, take each `plan`
  record's selected (start, row length) pairs, sort after each of the 720 renamings and use the least list as the key.
- The best plan of each kind was joined again elsewhere and its string checked with separate code: same lengths, all 40,320 permutations.

## Reading both n=8 logs
- Each `run` gives Q and E at the first minimum of Q + A × E in that run (`sworm.sanneal`). A varies between runs.
  This pair can differ from the final state and can miss a smaller Q + E. The lowest Q + E among these records was
  91 in both logs. The pair (64, 27) occurred in 52 and 92 run records respectively, twice in each with no imposed
  symmetry. The pair alone does not identify the record plan. Each log contains two distinct joined plans with that pair.
- Neither log records a single trail with Q at most 96. Among run records with E = 0 the lowest Q was 108 in both.
  Each worker retains at most six new plans per run from a limited buffer, so the lost plan could have recurred unseen.
- These runs suggest trying other moves. E only estimates J and the joiner searches trail orders heuristically.
  The logs cannot rule out a better join or a shorter string from the same search.
