# Finishing short main paths: what fails, and the rule behind the 5,908 string

23 to 24 December 2026.  Issue 47.  Tools in `experiments/rule_finish/`, data in `data/rule_finish/`,
tests in `tests/test_rule_finish.py`.

Words as in `docs/symmetric_chains.md`: a 1-cycle is a ring of 7 rotations (720 of them), a 2-cycle is six
1-cycles (840), the main path is the kernel, a loop is a whole 2-cycle hung on the tree, and a finish is a
set of loops that brings in every 1-cycle off the main path exactly once.  A 1-cycle is a cyclic order of the
7 symbols.  A 2-cycle is "one symbol hops": take a symbol out and put it back in each of the six gaps.

## Why look at this

The exact solver (`superperm/forest.py`) finishes long main paths in a moment and stalls on short ones.
The route training set knows only nine short main paths that work (seven of 5,906, one of 5,907, one of
5,908), all found by other people with symmetric searches or by construction.  With three-letter joins there
are 206 ways to write a main path of at most 20 rows with value 10 or more, and 2,544 of at most 22 rows
(a path and its mirror image both counted, and a few paths can be written in two ways), so most short
candidates for 5,906 have never been decided.

## 1. Finishers that do not search exactly

All tested on the record's main path (66 loops needed) and on Egan's 5,906 main path
`666646664466646666` (124 loops needed).

| tool | idea | record's main path | Egan's 5,906 main path |
|---|---|---|---|
| `repair.py` | forest of loops; add a loop, take out the ones in its way | finished in 4 to 8 million moves (1.4 to 3.5 s) | stops at 121 of 124 loops (10 to 40 million moves, any setting) |
| `lns.py` | the same, then exact re-solving of small regions | | no gain in 120 s (two runs ended at 117 and 115) |
| `color.py` | every 1-cycle names the loop that brings it in; annealing | penalty 9 left after 20 million moves | penalty 13 left after 300 million moves |
| `grow.py` | keep the loops of a known finish, change the main path at one end, repair exactly | | 119 to 122 of 123 loops kept, repair failed for all 4 changed paths |
| `cuts.py` | CP-SAT on the bare cover model, cuts for floating pieces | | no cover found in 600 s on 4 threads |

Also: the exact search with one symbol barred from hopping stays open (300,000 nodes, 6 orders, each of the
7 symbols) on `666646664466646666`, `666646646636636646646666` and `5`, with one exception: for
`666646646636636646646666` it proves that no finish exists in which symbol 2 never hops, and none in which
symbol 4 never hops (symbols named so that the string starts 1234567).

Reading: a state that is 3 loops short is not near a finish.  Each loop is a rigid set of six, so mending
one hole opens others, and neither random repair nor exact repair of a region closes them.  `repair.py` is
still useful as a quick finisher for long main paths.  Nothing here is a proof about any main path.

## 2. The rule behind Egan's 5,908 string

`read_rules.py` reads a finish as "which symbol hops in the loop that brings each 1-cycle in".
For Egan's 5,908 string (main path `5`, 143 loops) the answer is a rule with no exceptions:

> One symbol s never hops.  For a 1-cycle, look at the symbol b right after s.  The loop that brings the
> 1-cycle in is the one in which the symbol f(b) hops, for a fixed table f.

For that string s = 5 and f is 1→6, 2→1, 3→2, 4→3, 6→7, 7→4 (a single cycle through the six other symbols).
This is the tree that Egan took from Williams' construction; the point here is that it can be stated, and
varied, in one line.

**Any table works as a cover.**  Take any f with f(b) ≠ b.  The 1-cycles in which s is followed by b, and
which agree once f(b) is taken out, are the six places of f(b) in one 2-cycle, less the place between s and
b (there s is followed by f(b), so that 1-cycle belongs to another set).  So every 1-cycle lies in exactly
one set of five, the sets are 2-cycles less one 1-cycle, and there are 144 of them: 24 for each b.  The
1-cycle left out is where the loop hangs.  The same holds with "right before s".

**Rings.**  Following a loop to the loop it hangs from moves f(first symbol after s) to the place right
after s.  This walk ends in a ring of loops that hang from each other.  A cycle of f of length ℓ gives
(6 − ℓ)! rings, so a table has a single ring exactly when it has one cycle of length 5 or 6.  A main path
must break every ring.  One row of five that is a rule set breaks one ring.

**Result for the main path `5`.**  `rulefit.py 5` finds every rule the main path fits and builds the string
with no search for loops: 12 checked strings of 5,908, 6 up to renaming and reversal.  One is Egan's (f a
6-cycle).  The other five (f a 5-cycle with the sixth symbol feeding into it) are not among the 1,377
strings of 5,908 in `data/corpus` and `data/known`.  They are in `data/rule_finish/strings_5908_by_rule.jsonl`.

## 3. How far the plain rule goes

- **Other known finishes.**  The best single rule explains 70% of the 600 1-cycles of the known 5,907
  (`data/known/5907-jupiter.txt`, main path of four whole 3-cycles), so that string is this kind of rule with
  exceptions.  For the first finish of each of Egan's seven 5,906 main paths, the best rule
  explains 31.5% to 41.0% of off-path 1-cycles. Only hops different from both s and b count.
  For `666646646636636646646666`, allowing f(6) = 6 gave 250 matches out of 590. The best
  legal table gives 242.
- **A whole 3-cycle fits the rule.**  `66666` (30 1-cycles, value 5) is a union of six rule sets when f
  swaps the two symbols that can hop in it and sends the symbol after s to one of them.  But a swapped pair
  makes 24 rings, the 3-cycle breaks one, and 23 stay.  `rulefit.py 66666`: 10 fitting (s, side) pairs, no
  string.  Dropping one loop of every ring and asking the exact search to repair gave nothing either
  (0 of 60 rules for `66666`, 0 of 84 for the chain of four 3-cycles).
- **Census** (`rule_census.py`, exact; rows of 3 to 6, three-letter joins, count of 1-cycles a multiple
  of 5, one fixed start so a path and its mirror image both count):

  | rows at most | value at least | main paths | fit a rule |
  |---|---|---|---|
  | 12 | 5 | 1,057 | 1 (`66666`) |
  | 16 | 10 | 4 | 0 |
  | 20 | 10 | 206 | 0 |
  | 22 | 10 | 2,544 | 0 |
  | 26 | 15 | 0 | |

- **Why rows of five do not chain.**  A row of five entered at a1…a7 is a rule set only if a5 = s and
  f(a6) = a7.  After it, a three-letter join reaches another rule set only when f swaps a6 and a7, and that
  set is the other half of the same ring (worked out from the join tables by hand; in agreement, `55` fits
  no rule, `5[132]5` and `5[213]5` fit rules but give no string, and the other two joins collide).  This rules out
  joining several rings by such rows alone. The best string found with the plain rule has length
  5,908. The census gives no bound for paths outside the listed ranges.

## 4. What this suggests

The good short finishes are not random covers, and the 5,907 is a rule with exceptions.  The next step is to
read those exceptions (the 30% of the 5,907 that the plain rule misses) as a second line of the rule, for
example a table that also looks at the order of two more symbols.  A rule of that kind would give a 5,906 if it covers the off-path 1-cycles
of a value-10 path and every loop attaches back to that path. Whether one exists is open.

## Not covered

Rules that look at more than one neighbour of s; main paths with four-letter joins in the census; general finishes
of the 206 short paths of value 10. The census tests only the plain rule. For example,
`666646664466646666` has a known finish even though it fits no such rule.
