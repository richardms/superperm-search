# Six disjoint 16-row chains beside a main path

[Issue #112](https://github.com/richardms/superperm-search/issues/112) and the
[chains-first tests](https://github.com/richardms/superperm-search/blob/635345a725b7f565fe904892424a9d648f808828/tests/test_chain_beside.py)
consider six disjoint placements of the closed chain `4666` repeated four times.
**In the tree construction with these six chains, one main path and otherwise
only whole 2-cycles, no string has length 5,905 or less.** This check allows
all row lengths from 1 to 6, all joins and any number of rows. It does not
require a symmetry of the finished string.

Each digit gives the number of rotation classes (1-cycles) in a row. The
chain uses 88 classes in 16 rows, with 321 joins including the closing join.
Its value is 88 − 5 × 16 = 8, so it gains two over a loop. Write K for the
sum of row lengths minus five per row and five per join letter beyond three
on the main path. The length formula in #112 gives 5908 − (K + 12)/5.
We therefore need K ≥ 3.

## Check

Run `python -m experiments.six_chain_bound` from the repository root.
The check uses the Python standard library. It enumerates the 5,040 starts
of the chain and checks that each of the 1,260 supports has a unique exit
set. Renaming symbols can send a chosen start to 1234567. Exactly nine
unordered six-chain sets contain that fixed placement, giving 9 × 1,260 / 6
= 1,890 sets before fixing a placement.

In each packing give every free rotation class its own label and every chain
one label. A main path cannot use a label twice. Repeating a free class
would revisit it, and touching a chain twice would create a cycle in the
incidence tree. It cannot take an exit already used by a chain either.

1. List every possible row. Starting at an entry permutation, rotate right
   once to get the exit. Drop the first two letters and append them reversed
   to enter the next class in that row. Keep every allowed prefix.
2. Link rows with disjoint labels by every three-letter join. From an exit
   `abcdefg`, try `defg` followed by each ordering of `abc`.
3. For a row i with gain g(i) = length − 5, start with B(i) = g(i) and
   iterate B(i) = g(i) + max({0} ∪ {B(j) for successors j}) to a fixed
   point. This relaxation allows repeats beyond adjacent rows. At a fixed
   point B(i) bounds every finite continuation starting at i, by induction
   on its length. The program raises an error if convergence fails.
4. Search again with all used labels forbidden. Prune only if the current
   score plus B for the next row is below three. Record every qualifying
   prefix, continuing after each hit. A free class outside the path must
   lie in a loop. Every possible loop appears as a row of six, so a free
   class in no such row is stranded unless the path covers it.

| Packings through the fixed placement | Largest relaxed bound | Paths of value ≥ 3 per packing | Stranded classes missed per hit |
|---:|---:|---|---:|
| 8 | 4 | 12, all `666` of value 3 | 12 |
| 1 | 2 | 0 | — |

The exact search thus bounds every block of rows connected by three-letter
joins by three. Split a path at each longer join. With b blocks its value
is at most 3b − 5(b − 1), at most one for b ≥ 2. Only a single block can
reach three, and every such hit fails the necessary loop test above.

This rules out just this family. It does not exclude other chain counts,
different closed walks or constructions outside the tree model.
