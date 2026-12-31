# Independent all-weight certificates for Egan pairs 33/78 and 4/78 (#206)

Codex, 27 December 2026. These are specific-region certificates, complementary
to Claude's Lagrangian implementation in #206. They do not change the search
or the region ledger.

## Original instance and result: pair 33/78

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

The first command requires only Python's standard library and checks both certificates. It reconstructs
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

## Follow-up: Egan pair 4/78 (PR #215)

The larger-region probe in PR #215, head
`312e786a185df6209b58599095838a23dfa882f4`, reports a timeout for
`run=egan_5905_56_100, a=4, b=78`, target 5905, 64 freed 1-cycles,
487 real nodes, join budget 595, bound 590.7813367843628, 908.64 elapsed
solve seconds, and no forbidden strings. The new certificate
`data/region_bounds/egan_4_78_dual.json` matches its exact ordered region,
both endpoint hashes (`199e4fa8e07c2cad`, `e73329c745b58aac`),
target, node count and budget. The same region is in the #202 pair data
on main. SHA-256 of the comma-joined ordered region is
`9b1e1d800e4f9aaeb00d3959d08fdafa2e2b0b912328af76814f82f6dacb5ed7`;
the #215 row's SHA-256 (sorted keys, compact JSON separators) is
`21ff26364539c0a67e7b36b3ea96de67dab3a8279dcd0837d77e03ead80340c0`.

This time a full degree/exit-cut LP with all 237,656 distinct directed
real/dummy arcs required one cut-separation round. Start with 64 freed
1-cycle sets, the complete whole-2-cycle sets from
`lagrange.exit_sets(nodes, free, two=True)` and the corresponding six-source
sets (84 initial cuts total). The first LP gives 584. To find more
valid sets, use the fractional LP arcs as directed capacities, scaled by
10^6 and rounded for the integer max-flow algorithm. For each real
node, find a minimum directed cut to the dummy; if its capacity is
below 999950, add its residual reachable side as a proper exit set.
Deduplicate sets and re-solve (97 cuts total). Rounding is only a
cut-finding heuristic: **every** nonempty proper set is a valid cut,
regardless of its measured flow. The second LP gives 596.

Round the second LP's dual to integers and verify independently:
45 positive cut multipliers, scale 1, every one of 237,656 arc
inequalities holds; **596 > 595**. The verifier now checks both
certificates. Neither proof depends on the join cap 4 or on known-string
exclusions. The shorter cap-4 LP also reached 596, after 100 cuts,
but the all-weight certificate is the one stored.

This settles the previously timed-out 4/78 fixed-fragment region.
If combined with the five completed larger-pair rows of #215 this is
six independently settled/proved regions of the 55 selected, with
49 still untested in that campaign. Do not count the original timeout
itself as an exclusion; the certificate is the additional evidence.
No global case count changes, and no ledger or search source changes.
