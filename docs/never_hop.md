# A symbol that never hops

Issue 72. Tools: `experiments/never_hop/`. Data: `data/never_hop/`. Tests: `tests/test_never_hop.py`.
Found on 24 December 2026 while working on mirror-image main paths (issue 70, `docs/mirror_finish.md`).

## Summary

* A symbol **hops** when the string takes a 2-letter step away from a permutation that starts with it
  (`abcdefg` then `cdefgba`: `a` has moved one place on among the other six). This is read off the string
  alone. No main path and no loops are needed.
* **In every string of the original published 5,905 family in the 24 December census exactly one symbol never hops.** The same holds for the 70 strings of
  5,906 of the record's kind and for all 1,377 stored strings of 5,908. Of 1,410 corpus strings of 5,907,
  1,409 have two such symbols and one has one. Of Egan's 83 strings of 5,906, 44 have one or two and 39 have none. At six symbols 16,494 of
  the 45,116 shortest strings (37%) have one or two.
* **Why, on the original record family's main paths.** Each of the 91 known main paths of 5,905 is built on three symbols in
  turn: one hops along the rows, one stands second where a 3-letter join leaves, one stands third where a
  4-letter join leaves. The third one is the symbol that never hops, in 91 of 91. The main path already holds
  two or more 1-cycles of nearly every loop of that symbol, so those loops cannot be used: none is usable on
  55 main paths, 4 on 30, 8 on 6. Every other symbol keeps 18 to 58 usable loops.
* **A test that needs no names for the symbols.** "One symbol has at most 8 usable loops, never stands in
  front, and every one of its rings is touched but not completed" holds for all 91 working main paths and for
  2.7% of the 32,949 proved-dead ones that pass the old fast test (section 6). With that symbol deleted, the
  main path alone already runs through every arrangement of the other six.
* **The bar retains the known examples.** With that one symbol barred from hopping, the exact search gives
  back all 98 published strings from the 91 main paths. Barring any other symbol is proved dead in all 546
  cases.
* **What is left when the symbol is deleted.** A string on six symbols in which every arrangement of the six
  occurs at least six times. The observed lengths are 5,039 for the record, 5,039 to 5,042 for the
  5,906 families, 5,041 to 5,045 for the 5,907 families and 5,044 for the 5,908. The length of the full string is the
  letters left plus the times the symbol stood (866 for the record).
* **A picture for it.** Seen from the symbol that never hops, the 720 1-cycles lie on 120 rings of six, one
  ring over each 1-cycle of the six-symbol problem, and the loops of the other symbols are exactly the 720
  edges of those rings (section 5).
* This has not produced a string below 5,905. It explains one feature of the original record family and
  gives a smaller search that recovers the known examples. Section 7 says what it does not show.

**Update, 1 January 2027.** The second 5,905 family (issue 344) includes the Almanac's
[W-0500](https://superpermutations.com/w/W-0500) and [W-0506](https://superpermutations.com/w/W-0506).
Both have exactly 5,040 permutation windows, with no repeats. Reading the digits 0–6 in order, their hop counts
are respectively (30, 18, 0, 59, 0, 96, 450) and (30, 18, 0, 119, 0, 24, 450).
Thus exactly **two** symbols never hop in each. To reproduce, add one to each Almanac digit and use
`hop_counts(word, 7)` in `experiments/never_hop/hops.py`. The original census, barred-symbol tests
and main-path shape test below are historical and scoped to the examples studied on 24 December;
they are not restrictions on every optimal string. No new exclusion is claimed.

## 1. Reading hops off a string

Take two neighbouring permutations in the string. If the second starts two letters after the first, the
string has moved the first symbol of the first permutation one place on in the cyclic order of the others:
that symbol hops. A loop (a 2-cycle) is one symbol hopping six times in a row, and a row of a main path is a
stretch of such a loop, so this one count covers the rows and the loops together.

`hops.py` counts the hops of each symbol (`hop_counts`), lists the symbols with none (`never_hopping`) and
describes what is left when one is deleted (`less`).

For the record string built from the first known main path the counts are 72, 48, 90, 66, 0, 24 and 416 for
the symbols 1 to 7: symbol 7 makes the rows, symbol 5 never hops.

## 2. Census

`census.py` prints this historical table. The original 5,905 family consists of the 100 different strings in the 102 published files
(98 classes when a string and its mirror image count once); `data/known/5905` contains 85 string files plus `SOURCE.md`.

| Family | Strings | No symbol | One | Two | More |
|---|---|---|---|---|---|
| 5,905, original published family | 100 | 0 | 100 | 0 | 0 |
| 5,906 of the record's kind (issue 50) | 70 | 0 | 70 | 0 | 0 |
| 5,906, Egan | 83 | 39 | 42 | 2 | 0 |
| 5,906, new in issue 70 | 5 | 1 | 4 | 0 | 0 |
| 5,907, stored (one main path) | 1,410 | 0 | 1 | 1,409 | 0 |
| 5,907, new in issue 70 | 59 | 3 | 1 | 55 | 0 |
| 5,908, stored (one main path) | 1,377 | 0 | 1,377 | 0 | 0 |
| 5,912, built from an 872 | 1 | 0 | 0 | 0 | 1 |
| 5,913, textbook | 1 | 0 | 0 | 0 | 1 |
| six symbols, all 45,116 of 872 | 45,116 | 28,622 | 16,340 | 154 | 0 |

Issue 70 bars symbols in added loops only. The main path can still use them in 2-letter steps.
Three of its 59 strings of 5,907 use all seven symbols as hoppers despite two loop bars. In the two
textbook strings only one symbol hops at all.

## 3. The known main paths of 5,905

`known_5905.py` takes the 91 working main paths of value 15 from the route training set and, for each, bars
each of the seven symbols in turn (`whole.py`, cap 2 million steps). Result, in
`data/never_hop/known_5905_paths.jsonl`:

* every main path has exactly one symbol that can be barred (symbol 5 on 85 main paths, symbol 4 on 6);
* the other 546 cases are proved dead: half of them within 41 steps, none needs more than 1,457;
* 40 seeds with the right symbol barred give 98 different strings, and they are the 98 published classes.

The 91 paths span 62 to 74 rows, counting each bracketed join as a separator. The bar preserves all
known finishes. The 546 negative cases do not rule out finishes in which every symbol hops.

`blocked.py` shows why. A loop can be used only if at most one of its 1-cycles is on the main path. Counting
the usable loops by symbol:

| | Usable loops (of 120) |
|---|---|
| The never-hopping symbol | 0 on 55 main paths, 4 on 30, 8 on 6 |
| Any other symbol | 18 to 58 |

And the main path shows which symbol it will be. In all 91:

| Place in the build | Symbol on 85 main paths | On the other 6 |
|---|---|---|
| Hops along the rows | 7 | 6 |
| Second where a 3-letter join leaves | 6 | 5 |
| Third where a 4-letter join leaves | 5 | 4 |
| Never hops | 5 | 4 |

The first two also hop in loops (the second one only about 24 times in a string). The third never does. This
is the nesting that the textbook string has at every level (7 at 2-letter steps, 6 at 3-letter steps, 5 at
4-letter steps, and so on), kept for three levels.

Seen ring by ring (section 5): the first of the known main paths has 2, 3, 4 or 5 of the six 1-cycles of
every one of the 120 rings of its never-hopping symbol (28, 54, 18 and 20 rings). For the other symbols the
same count runs from 0 to 6.

On the short main paths (Egan's 5,906, the 5,907 and 5,908 families) the reason is a different one: the main
path blocks few loops, and it is the finish that leaves a symbol alone. For the 5,908 that is the rule of
`docs/rule_finish.md`.

## 4. What is left when the symbol is deleted

Delete a never-hopping symbol z from the string. The table counts (string, z) pairs, so a string with
two choices contributes twice. It gives the commonest cases (`census.py`).

| Family | (string, symbol) pairs | Letters left | Times z stood | Arrangements of the other six |
|---|---|---|---|---|
| 5,905, published | 20 | 5,039 | 866 | each of the 720 occurs 6 times |
| 5,905, published | 36 | 5,039 | 866 | 719 occur 6 times, 1 occurs 7 times |
| 5,905, published | 44 | 5,039 | 866 | 716 to 718 occur 6 times, the rest 7 times |
| 5,906 of the record's kind | 70 | 5,039 or 5,040 | 867 or 866 | 714 to 720 occur 6 times, the rest 7 times |
| 5,906, Egan | 44 | 5,042 | 864 | each occurs 6 times |
| 5,906, Egan | 2 | 5,040 | 866 | each occurs 6 times |
| 5,907, stored | 1,410 | 5,042 | 865 | each occurs 6 times |
| 5,907, stored | 1,409 | 5,041 | 866 | each occurs 6 times |
| 5,908, stored | 1,377 | 5,044 | 864 | each occurs 6 times |
| six symbols, 872 | 11,872 | 721 | 151 | each of the 120 occurs 5 times |
| six symbols, 872 | 3,962 | 722 | 150 | each occurs 5 times |
| six symbols, 872 | 768 | 723 | 149 | each occurs 5 times |

**Why at least six times.** Fix an arrangement of six symbols. The original string must cover all
seven ways to insert z. Each of the five internal positions requires a different occurrence of the
arrangement after deletion, since the six surviving letters determine where z lay between them.
The two end positions need at least one further occurrence. They can share it only if the six letters
were contiguous with z on both sides. This lower bound holds for any deleted symbol.

For reconstruction, check that the insertions actually realise all seven positions for every arrangement.
The multiplicities alone do not ensure coverage. To require that z never hops, check the 2-letter steps
as well. The spacing observed in these examples is not a general restriction.

The length is the letters left plus the number of z. In all 100 record strings the 866 z are made up the same
way: one in the first permutation, 720 for the 1-letter steps that leave the 720 permutations starting with
z (every one of them is left by a 1-letter step), and 145 that other steps carry: 130 to 132 hops of other
symbols over z, 8 to 10 3-letter steps and 5 4-letter steps with z in third or fourth place. For Egan's 5,908
the last number is 143. For the corpus strings of 5,907, the counts of z are 865 or 866.

A string of 5,904 built the same way (every permutation that starts with z left by a 1-letter step) would
need letters left plus carried z to come to 5,183. The record has 5,039 + 145 = 5,184.

## 5. Rings

Delete z from a 1-cycle (a cyclic order of the seven symbols) and a cyclic order of the other six is left, a
1-cycle of the six-symbol problem. It has six gaps where z can stand, so over each of the 120 six-symbol
1-cycles there are six 1-cycles of ours. Going round the gaps is the loop in which z hops: call it the ring.

`cover.py` checks, for every z and for 5, 6 and 7 symbols:

* a loop of another symbol x holds exactly one pair of 1-cycles from the same ring, and they are neighbours
  on it (x stands just before z in one and just behind z in the other);
* its other four 1-cycles lie on four other rings, and the five rings it touches are the six-symbol loop
  "x hops through the order of the other five";
* every pair of neighbours on every ring belongs to exactly one such loop.

So when z never hops there are 120 rings, 720 1-cycles on them, and 720 loops that are the 720 ring edges.
Each loop is one ring edge plus one 1-cycle on each of four other rings. The rings are never used as loops.
Each complete loop in a finish hops over z exactly once, which is one of the carried z of section 4.

## 6. A test for "built like the record"

Section 3 gives a description of a main path that does not depend on how the symbols are named
(`blocked.shape`). Take the symbol z with the fewest usable loops and ask:

1. has z at most 8 usable loops;
2. does z never stand in front: it hops in no row, and it is neither first nor second in the permutation that
   a join leaves;
3. does the main path touch every ring of z and complete none.

The third line says something simple: with z deleted, the main path alone already runs through every
arrangement of the other six symbols. It is a walk through the whole six-symbol problem with z put in, and the
loops only add the missing places of z.

On the main paths of the route training set (`blocked.py --table 15` and `--table 20`; the columns add the
three questions one after the other):

| Main paths | Checked | One symbol has at most 8 usable loops | and it never stands in front | and every ring of it is touched, none complete |
|---|---|---|---|---|
| value 15: works | 91 | 91 (100.0%) | 91 (100.0%) | 91 (100.0%) |
| value 15: dead, passes the fast test | 32,949 | 12,093 (36.7%) | 10,576 (32.1%) | 906 (2.7%) |
| value 15: dead, fails the fast test | 15,000 | 8 (0.1%) | 4 (0.0%) | 2 (0.0%) |
| value 20: works | 0 | 0 | 0 | 0 |
| value 20: dead, passes the fast test | 313 | 153 (48.9%) | 140 (44.7%) | 50 (16.0%) |
| value 20: dead, fails the fast test | 15,030 | 1,162 (7.7%) | 352 (2.3%) | 35 (0.2%) |

All 91 working main paths pass, and 2.7% of the proved-dead ones that pass the old fast test. For
comparison, the first route network (`docs/route_net.md`) put 1,069 (one seed) and 2,252 (the other) of the
same 32,949 dead main paths above its median working one. So this test is a strong description of the known family. It is not a
test for having a finish: 908 dead main paths of value 15 (906 + 2) and 85 of value 20 (50 + 35) pass it.

## 7. What this is good for, and what it does not show

Good for:

* A smaller exact search. The main path identifies a symbol whose bar keeps all known examples. In issue 70 the same bar is what made short mirror-image main paths solvable.
* A cheap reading of any main path: `blocked.shape` says in a millisecond whether it is built like the
  record. It can rank or prune main paths in a search that wants to stay in that family, and it is a baseline
  for any learned ranker.
* A second description of the target. "Every arrangement of six, six times, in about 5,039 letters, with z
  put back in" is a different object from "main path plus loops", and the six-symbol optima show the same
  shape one size down (721 to 723 letters with each arrangement of five occurring at least five times).

Not shown:

* No string of 5,904, and no new string of 5,905. All strings found with the bar on the known main paths are
  published ones.
* Not a law. 39 of Egan's 83 strings of 5,906 and 63% of the six-symbol optima have no such symbol.
* The original published strings of 5,905 are one family, so the original 98 classes are one structural observation, not 98 independent ones. The second family has a different hopping pattern (see the update above).
* The three-level build is a description of the known main paths. Whether main paths built another way can
  reach value 15 or 20 is exactly what is not known.

## Files

| File | What |
|---|---|
| `hops.py` | hops of each symbol in a string, never-hopping symbols, the string with one deleted |
| `census.py` | the tables of sections 2 and 4 |
| `whole.py` | exact search for a finish with symbols barred (`--all`: each symbol in turn) |
| `known_5905.py` | the table of the 91 known main paths |
| `blocked.py` | usable loops by symbol, the three symbols a main path is built on, the test of section 6 (`--table VALUE`) |
| `cover.py` | the ring picture and its check |
| `data/never_hop/known_5905_paths.jsonl` | verdict for each symbol on each known main path, and the summary line |
| `data/never_hop/census.md` | output of `census.py` with all published strings of 5,905 and all six-symbol optima |
