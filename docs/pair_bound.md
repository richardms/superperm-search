# A weighted coverage check for the 38 short pairs in #246

**All 38 pairs remain open.** The aim was to reject a partial choice of supports before enumerating the remaining sets of seven. The new formula gives smaller upper bounds on many fixed examples. A simpler comparison with independently chosen weights detected just as many contradictions. There is no evidence here for deploying this in the production search.

## Inventory

The [published count table](../data/open_pairs/mains.tsv.gz), [profiles](../docs/n7_restrictions/mixed_options.csv) and [option masks](../experiments/open_pairs/options.txt) agree on 38 remaining pairs with 9 to 36 main rows. This takes the 49 provisional results reported in [#246](https://github.com/richardms/superperm-search/issues/246#issuecomment-8269144995) as the starting point.

| Companion | Options | Main and option combinations |
|---|---:|---:|
| Ordinary | 119 | 55,403 |
| One join of length four | 79 | 13,094 |
| Total | 198 | 68,497 |

There are 35,897 main entries before pairing with options. In particular 35:190 has 14,497 mains with one option apiece. The 3,206 mains at 36:196 each have three loop counts. These are inventory sizes, not estimates of running time. Counting only the ordinary companion would miss 79 options.

## Necessary inequality

Use the tree of rings and pieces in the seven-support model. Contract the main and any already fixed supports. Keep distinct components separate. Give each untouched ring a nonnegative integer weight and all other rings weight zero. Write W for the total. A proposed support, loop or row cannot visit a contracted component twice without creating a cycle.

* Orient the final tree away from the main. Each remaining support of 30 rings and each pure loop of six has one parent ring. Bound its contribution by the sum of its weights less the smallest weight. A contact with a fixed component has weight zero, so it is safe to subtract zero whenever such a contact occurs.
* A is the sum of the largest 7 − i admissible support contributions after i fixed supports. A support cannot occur twice. L is the largest admissible pure loop contribution.
* A companion row follows a contiguous run on one of the 840 insertion circles. Q is the largest weight of such a run hitting each fixed component at most once. For each starting position keeping just the longest legal prefix suffices by nonnegativity. Changing the join between rows does not change this within-row condition.

With r main rows, B pure loops and companion excess y, the companion has 97 − r − y − B rows. Every untouched ring must be supplied as a child of some piece. Charging the entire companion to its rows can only overestimate its contribution. Thus a completion requires

    W ≤ A + (97 − r − y − B) Q + B L.

A negative right side minus W excludes that fixed configuration. The comparison uses the largest unrestricted full circle Q0 and the top 7 − i support sums without parent subtraction, plus (97 − r) Q0. Both formulas allow incompatible maxima. The comparison is a simple relaxation, not a benchmark against the complete group solver. Q0 ≥ Q ≥ L, so for a fixed main and weights even the most permissive option fails if y = B = 0 fails.

## Test on fixed examples

[The 38 words](../experiments/pair_bound/fixtures38.json) have the specified row and ring counts and no repeated ring. They include substrings of longer paths and short patterns. They are illustrative and may fail other production filters. Only the two singleton cases 9:52 and 13:74 are matched directly to their published list digests. At each step take the first compatible support in lexicographic ring order. Test one prefix per word at depths 0, 2, 4 and 6. Each line below has 198 option checks.

| Fixed supports | Strictly tighter at equal weights | Negative comparison | Negative new | Negative comparison with its own weights |
|---:|---:|---:|---:|---:|
| 0 | 186 | 0 | 0 | 0 |
| 2 | 196 | 0 | 0 | 0 |
| 4 | 186 | 0 | 3 | 3 |
| 6 | 160 | 4 | 4 | 4 |

The two proposal runs maximise the same surrogate, W minus the top 7 − i **full** support masses, under unit caps on legal rows or unrestricted circles respectively. Neither proposal optimises the parent subtraction or the option-specific loop term. Those enter only in the integer evaluation. Equal rejection counts therefore compare these proposal methods and do not establish equal strength at optimal weights.

The C++ program proposes weights by alternating price and weight updates with 2,500 steps per attempt. Python recomputes the inequality using integers. The final column proposes weights separately with unrestricted circles. No negative margin was found for a four-letter option. One cannot extrapolate the observed rates to all mains.

For the 36:196 example with four supports fixed there are five individually compatible remaining supports and seven compatible triples. The saved weights give W = 76,898,667, A = 14,996,975 and Q = L = 1,000,001. All three loop counts fail by 901,631. The separately tuned simpler test also fails by 900,631. This rejects just the illustrated branch. It leaves other choices of four supports and other paths untouched.

## Replay

From `experiments/pair_bound`, run `python pair_probe.py` with assertions enabled. It checks the inventory, words, both exact weight vectors and the seven triples without a compiler. To repeat the comparison, build `c++ -O3 -std=c++17 pair_probe.cpp -o pair_probe` and run `python pair_probe.py --propose`. Floating-point proposals may vary with compiler. No search executable, live checkpoint or paid service is used.

The next useful comparison would enforce joint compatibility among high-weight supports or between adjacent companion rows. The independent maxima discard both constraints. Test a proposed improvement against the independently tuned comparison before scaling up.
