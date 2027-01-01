# Between the kernel end and the Pantone end

Work for [issue #50](https://github.com/richardms/superperm-search/issues/50), 23 December 2026. The issue asks whether short strings exist between the two known kinds: main-path strings such as the record (64 shifts of three), and Pantone-type strings (123 shifts of three, repeated permutations). Its first step is a census at six symbols, where every shortest string is known.

In short:

- At six symbols every one of the 45,116 shortest strings is a main path with whole 2-cycles. The main path has 4 to 12 rows and never more than half of the 1-cycles; 94% have the shortest one, `5555`. The middle of the scale and the Pantone end are empty at the optimum.
- At seven symbols the known main paths of 5,905 already sit at that edge (49 to 57% of the 1-cycles), and they do not continue: 30,508 longer versions were tested and none is new.
- The same test one letter up gives 70 new strings of 5,906 on main paths of 68 to 76 rows. They are in `data/between_ends/strings_5906_record_type.jsonl.gz`.

Words as in `docs/route_training_set.md` and `docs/symmetric_chains.md`: a row is 1 to 6 consecutive 1-cycles of one 2-cycle, a join is a step of three or more letters between rows, the value of a main path is V = 1-cycles - 5 x (rows + join letters beyond three), and finished with whole 2-cycles it gives a string of 5908 - V / 5 letters.

## The scale is the number of rows

A string made of a main path with R rows on M 1-cycles and B = (720 - M) / 5 whole 2-cycles has

- 4320 - B shifts of one, since every 2-cycle hung on the tree interrupts one 1-cycle,
- M - R + 6 B shifts of two,
- R - 1 heavier shifts, one for each join.

These counts treat each join as one step. When a 132 or 213 join passes through a repeated permutation, the observed steps are a one-letter shift and a two-letter shift. To recover the counts above, subtract one from each of those two columns and add one to the shifts of three for each such repeat. The corrected number of heavier steps is R - 1. The six-symbol census below uses the same convention.

| String | Rows | 1-cycles on the main path | Whole 2-cycles |
|---|---:|---:|---:|
| Egan 5,908 | 1 | 5 (1%) | 143 |
| Egan 5,906, 7 main paths | 18 to 26 | 100 to 140 (14 to 19%) | 116 to 124 |
| 5,907 `jupiter` | 20 | 120 (17%) | 120 |
| 5,905, 91 main paths | 62 to 74 | 350 to 410 (49 to 57%) | 62 to 74 |
| 5,906, 70 extensions below | 68 to 76 | 375 to 415 (52 to 58%) | 61 to 69 |
| Pantone-type 5,907 (our rebuild) | 141 | 715 (99%) | 1 |
| Standard 5,913 | 120 | 720 | 0 |

The line for the Pantone-type string comes from its step counts alone (596 shifts of two, 123 of three, 1 of four, 16 repeats), with each repeat read as a join 132 or 213: the counts fit a main path of 141 rows with one whole 2-cycle. The new 5,906 strings include 16 paths of 75 rows and eight of 76. These results leave the interval from 77 to 140 rows unresolved.

## Six symbols: the census (`census6.py`)

The same counts at six symbols: 600 - B shifts of one, M - R + 5 B shifts of two, R - 1 heavier ones, M = 4 + 4 (R + X) for a string of 872.

| Rows of the main path | 1-cycles on it (of 120) | Whole 2-cycles | Shifts of three | Shifts of four | Repeats | Strings |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 20 | 25 | 3 | 0 | 0 | 42,288 |
| 6 | 28 | 23 | 5 | 0 | 0 | 940 |
| 7 | 32 | 22 | 6 | 0 | 0 | 38 |
| 8 | 36 | 21 | 7 | 0 | 0 | 18 |
| 8 | 40 | 20 | 6 | 1 | 0 | 1,544 |
| 9 | 40 | 20 | 7 | 0 | 1 | 8 |
| 9 | 40 | 20 | 8 | 0 | 0 | 58 |
| 10 | 44 | 19 | 7 | 0 | 2 | 4 |
| 10 | 44 | 19 | 8 | 0 | 1 | 24 |
| 10 | 44 | 19 | 9 | 0 | 0 | 4 |
| 10 | 48 | 18 | 8 | 1 | 0 | 36 |
| 11 | 48 | 18 | 10 | 0 | 0 | 6 |
| 12 | 52 | 17 | 10 | 0 | 1 | 4 |
| 12 | 60 | 15 | 9 | 2 | 0 | 144 |

- **14 profiles, and each fits the counts of a main path with whole 2-cycles.** `docs/route_training_set.md` already has the decoding: the 45,116 strings come from 40 main paths. So no shortest six-symbol string is of another kind.
- **Repeats are joins we have.** The 40 strings that repeat a permutation are main-path strings with a join 132 or 213, which passes through a permutation that is visited elsewhere. The tools have had these joins since 12 December, so "repeats allowed" is not a new freedom, at least at six symbols.
- **The optima sit at the short end.** 42,288 strings have the main path `5555`, one whole 3-cycle and the shortest main path of the right value. The longest main paths have 12 rows; the three with 60 1-cycles are three whole 3-cycles joined by four-letter joins, a whole 4-cycle.
- **Nothing beyond 12 rows.** The route training set has every main path of the right value up to 20 rows: 10,664 of 13 to 20 rows, all dead. Longer ones cannot work either, since the list of shortest strings is complete.

The six-symbol scale runs from 1 row (the Egan-type 873, with 29 whole 2-cycles) to 24 rows with no 2-cycle (the standard 873). The shortest strings occupy 4 to 12 rows, at most half of the 1-cycles. On the test the issue set itself, the middle is empty.

## Seven symbols: the known main paths do not extend (`extend.py`)

The 91 working main paths of 5,905 in `data/route_training_set` have 62 to 74 rows. The earlier search for their ends was complete for ends of up to 14 rows, so longer ends were open.

Each main path was extended at either end by one or more rows whose values sum to 0, so that the string would stay at 5,905. A row of 5 is worth 0, a 6 and a 4 together are worth 0, and so on. Every extension that lays without meeting a 1-cycle twice went to the exact solver `settle`.

| Joins | Rows added | Extensions | Work | New |
|---|---:|---:|---:|---:|
| the five of three letters | up to 10 | 30,508 | 13 | 0 |
| all 28 | up to 6 | 3,339 | 13 | 0 |

The 13 that work are known main paths: a known end that is a longer version of another known end. That is the check that the method finds what is there. As a second check, the last three rows of every main path were cut off and their value asked back in one to three rows: 182 ways, 28 different ones work, all known.

So the family stops where the known list stops. Ends that are long and not a longer version of a working end are not covered by this test.

## New strings of 5,906

The same extension with total value -5 gives strings one letter longer. With up to 5 more rows and the five joins of three letters there are 57,605 extensions, and 70 work. With up to 4 more rows and all 28 joins there are 37,973, and the same 70 work. Their strings were written out and checked (`build_strings.py`): 70 different strings of 5,906, on main paths of 68 to 76 rows.

Each of these 70 strings extends a known 5,905 main path with a short tail that loses 5. Their paths are longer than Egan's seven main paths of 18 to 26 rows. Similar step profiles already occur in the annealer data. The 116 strings of length 5,906 in `harvest_from_5905.txt.gz` have 64 to 68 three-letter shifts and five four-letter shifts. Step counts alone do not establish how a string was constructed. None of the 70 new strings is among the 86 strings of `data/corpus/first_corpus/strings_5906.txt` or the 120 strings of 5,906 in `data/tsp_chain/`.

The original `walk.py` run tried 1,169 value-neutral extensions of the 60 longest paths, adding up to four rows with three-letter joins. None worked.

## Why the family stops there (`usable.py`)

A whole 2-cycle can be hung on the tree only if at most one of its six 1-cycles is on the main path. The longer the main path, the fewer such 2-cycles are left:

| Main path | 1-cycles on it | Usable 2-cycles | Needed | Usable per needed |
|---|---:|---:|---:|---:|
| Egan 5,908 | 5 | 835 | 143 | 5.8 |
| 5,907 `jupiter` | 120 | 636 | 120 | 5.3 |
| Egan 5,906 | 140 | 581 | 116 | 5.0 |
| record 5,905 | 390 | 188 | 66 | 2.8 |
| six symbols `5555` | 20 of 120 | 112 | 25 | 4.5 |
| six symbols, three whole 3-cycles | 60 of 120 | 54 | 15 | 3.6 |
| six symbols `553553[132]452555` | 52 of 120 | 54 | 17 | 3.2 |

On the record 18 of the 330 off-path 1-cycles have exactly one usable 2-cycle. If the 1-cycles of a main path were spread at random, a path on 54% of them would leave about one usable 2-cycle for each off-path 1-cycle. The record's path is arranged far better than that (3.3 on average), but some working paths have even less choice. For example, one of the new 76-row paths has 168 usable 2-cycles for 61 needed, against 188 for 66 on the record. These ratios suggest why extensions are difficult. They cannot rule out a finish.

At the other end a string needs almost no 2-cycles, so the argument does not apply there. What it suggests is that the stretch between about 60% and nearly 100% is hard for any string of this kind: the off-path 1-cycles must be exactly the five-sets of a few 2-cycles that the main path avoids.

One more fact from the same tools: a main path made of whole 3-cycles (`66666`) joined by four-letter joins stops after 4 of them, one whole 4-cycle, because the fifth needs a join of five letters (3 at six symbols). So that family cannot walk along the scale.

## Reading

- Step 1 of the issue answers its own question with no: at six symbols there is no shortest string in the middle or at the Pantone end.
- The premise that our tools cannot make repeats is out of date. Joins 132 and 213 make the repeats of every six-symbol optimum.
- At seven symbols the one known family of 5,905 does not continue into the middle, by this test.
- Steps 2 and 3 of the issue (a re-solve with a forced profile, and hybrids with Pantone's selection) are not started. After this I rate them unlikely to give even a new 5,905.

## Running it

```
cd experiments/between_ends
python census6.py ../../data/known/n6_minimal_872_all45116.txt.xz profiles.csv
python extend.py 5905 10 0 all3 100000 2 ext.jsonl              # value-neutral extensions of the known main paths
python extend.py 5905 3 0 all3 100000 2 ctl.jsonl 3             # control: cut three rows and find the ends again
python extend.py 5905 4 -5 all3 100000 2 ext5906.jsonl          # one letter up
python extend.py 5905 0 0 all3 100000 2 bare.jsonl 3 --include-empty  # just zero-row replacements after a cut
python build_strings.py ext5906.jsonl strings.jsonl             # write out and check the strings
python walk.py 5905 walk.jsonl 4 -5 all3 100000 2 12 60         # extend what was found, as long as something works
python usable.py
```

## Limits

- Six symbols says nothing certain about seven. The census is exhaustive; the reading for seven symbols is an analogy plus one test.
- The original extension test is nonempty (one to L added rows). After a positive cut, use `--include-empty` to also test bare truncations whose replacement value is zero; L=0 tests just those. The historical counts use the default nonempty mode. The extension test covers ends that are longer versions of working ends, up to 10 more rows. It does not cover new long ends, changes inside a main path, or main paths outside the known family.
- Nothing here is a lead on 5,904.
