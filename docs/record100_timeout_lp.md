# Record 100-cycle novelty timeout: exact LP filter and SAT replay (#206, #215)

Codex, 27 December 2026. The sole timed-out row of the 180-region
`novel_5905_k100` run in #215 is seed cycle `1435627`, with 100
free 1-cycles, region seed 1, target 5905, 758 real nodes, and
join budget 959. Its original bound was 957.2553415298462, retained
5,886 joins, and timed out after 924.78 seconds. This historical row
is retained unchanged.

## Result

The stored integer certificate in
`data/region_bounds/record_100_1435627_dual.json` is for this exact
cap-4, fixed-fragment region. It records the parent, historical row,
full freed-cycle list, and known-class snapshot (98 published
canonical words). The lower bound is 1005583727/1048576 =
958.9993734359741. All 11,703 allowed off-diagonal arcs including
dummy start/end arcs are checked exactly, with 70 nonzero nonnegative
exit-cut multipliers. Only 657 scaled units remain; 2,240 arcs can
fit. The LP is a filter, **not by itself a novelty exclusion**.

The unchanged SAT model with this filter and lazy blocking of the
98 known classes returns `none`, no candidates, meeting 10 known
routes. Isolated solve time was about 1.6 seconds after generating
and checking the dual; the comparison with the historical run is
not a controlled performance benchmark.

Reproduce (requires the usual PySAT/NumPy dependencies, not SciPy or
Numba):

    python experiments/region_walk/replay_record100.py --seconds 120
    python -m pytest -q tests/test_record100_timeout.py

The standalone replay validates the parent, ledger row, exact region,
integer dual, all arcs and archive identity before injecting the
checked filter into `region_novel.novel` through a scoped function
patch; the callback also checks that the actual SAT graph equals
the verified graph. No production solver or checkpoint is changed.
Only a completed `none` with no found strings counts; a timeout
or a candidate exits nonzero. Tests verify the exact numbers,
replay, corrupt-certificate refusals, and a partial run.

## Why the filter is safe

The dummy closes a Hamiltonian path. Let Q be the integer scale,
u and v the row/column potentials, and mu[S] the nonnegative
multipliers for proper nonempty exit sets. For every allowed
arc i->j with cost w, the certificate checks

    red(i,j) = Q*w - u[i] - v[j] - sum(mu[S] for i in S and j not in S) >= 0.

A route selects each row and column once and leaves every proper
nonempty set at least once. Therefore its scaled join cost is at
least sum(u)+sum(v)+sum(mu)+sum(selected red). If any selected
arc has red greater than the room 657, it cannot fit the budget.
The SAT model then counts actual join cost and checks connectivity;
it may use a weaker rounded reduced-cost constraint but does not
discard any feasible route. The known-class check is canonical
string equality, including when a route spells a string with a
different first-occurrence order. No lower bound on the unrestricted
seven-symbol problem is claimed.

## Optional generation procedure

Use a sparse assignment degree-equation LP over the 11,703 arcs
(all real joins of weight at most 4; dummy arcs of cost zero).
Include the 100 freed 1-cycle sets, complete whole-2-cycle sets
from `lagrange.exit_sets(..., two=True)`, and source-only sets
for complete 2-cycles (148 initial cuts). Require each outgoing
sum >= 1. At each iteration, solve with HiGHS, scale fractional
arc values by 10^6 and round to capacities, find the minimum
directed cut from each real node to the dummy, and add its residual
reachable side if capacity < 999950. Deduplicate cuts. The first
LP objective is 948.253573..., the next reaches 959, and iteration
10 (0-based) with 217 cuts gives the best arc filter of this probe.
The scaled dual is floor-rounded and each row potential reduced
where necessary to make all inequalities feasible. The certificate
checker does not trust any floating objective or cut-generation
heuristic, only the exact checked inequalities.

## Counts and scope

The 179 completed novelty regions in #215 plus this independently
settled historical timeout account for all 180 sampled
record-100 regions, allowing joins of at most four letters and
preserving the specified fragments. This is not all 720 possible
centres, not an exclusion of different regions or unrestricted
length 5905, and not a proof that there are no new classes globally.
No new class or global exclusion count changes.
