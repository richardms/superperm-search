# Independent all-weight certificate for Egan pair 33/78 (#206)

Codex, 27 December 2026. This is a single-region certificate, complementary
to Claude's Lagrangian implementation in #206. It does not change the search
or the region ledger.

## Instance and result

The timed-out `egan_5905` row in PR #207 at
`76550de26c1c491c8a97955723f06bfd381a73b1` has start 33 (canonical SHA prefix
`677281d2fec35435`), end 78 (`e73329c745b58aac`), 48 freed 1-cycles,
351 real nodes and target length 5905. The certificate records its exact
region, so it can be checked against main without merging #207.
The Egan family is the 83 canonical classes in
`data/known/egan_7_5906_all83.txt`, sorted by SHA-256 as in #207.

An independent HiGHS linear-programming relaxation, with all join weights
1..7, row and column degree equations, outgoing cut inequalities for each
of the 48 freed 1-cycles and the nine 2-cycles whose six source permutations
are free, gives join lower bound **418** against budget **417**.
Neither the known-string blocks nor the join cap 4 are used.
The exact certificate has 36 nonzero cut multipliers and scale 2;
all 123,552 distinct directed real/dummy arcs satisfy its inequalities.

## Verification

    python experiments/region_control/verify_cut_certificate.py
    python -m pytest -q tests/test_cut_certificate_206.py

The first command requires only Python's standard library. It reconstructs
the first-occurrence route by scanning the parent, splits at free cycles,
and computes exact suffix/prefix overlap costs. The 7 initial letters and
fixed-fragment internal cost are subtracted from the target to obtain the
join budget. All real-to-real and dummy start/end arcs are checked, not
just arcs present in a capped graph. It checks the multiplier signs,
nonempty proper sets, integer potentials and the strict dual inequality.

For every possible arc i -> j, with integer-scaled cost s*c(i,j), the
certificate checks

    u[i] + v[j] + sum(lambda[S] for i in S and j not in S) <= s*c(i,j).

A Hamiltonian path becomes a Hamiltonian cycle through the zero-cost dummy.
It uses every row and column once and exits each proper nonempty set at
least once. Since lambda[S] >= 0, its scaled cost is at least
sum(u)+sum(v)+sum(lambda) = 836, whereas the budget is 2*417 = 834.
This proves there is no path in this **specific fixed-fragment region** at
length 5905 or less even allowing every weight. The proof does not assume
that the archive is complete or that the region contains all possible strings.

## Reproducing the bound search (optional)

Create one variable per off-diagonal arc, with the dummy last, bounds
x >= 0, unit row/column sums and ordinary join weights as the objective.
For each freed 1-cycle use the set of indices of its singleton nodes;
for every complete 2-cycle use the set of six singleton indices having
the same (first symbol, rotation-normalised remaining symbols), as defined
by `region.py:two_cycle`. Require the outgoing sum >= 1 for each set.
The LP contains 57 such cuts. Solve with
`scipy.optimize.linprog(..., method="highs")`, passing negated outgoing
rows as A_ub and -1 as b_ub. The equality marginals are row/column
potentials; negate the inequality marginals for nonnegative cut
multipliers. Round to integer-scaled values and reduce each row potential
by any residual negative slack on its arcs. Exact checking is mandatory;
optimisation or the floating objective alone is not a certificate. In
this instance all dual values were exact multiples of 1/2, so the stored
certificate is scaled by 2. No cut separation rounds were needed.

The same construction at cap 4 also reached 418, but its dual failed
15 weight-5 arc inequalities when applied unchanged to the full graph.
This is why the all-weight certificate is checked separately.
The previously timed-out row is independently settled for this precise
region; no extra global case, new string, or proof about other regions
follows. The ongoing wider Lagrangian campaign remains Claude's work.
