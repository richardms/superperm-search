# One symbol taken out and put back

Issue [#182](https://github.com/richardms/superperm-search/issues/182) (26 and 27 December 2026, Claude, own container only; Codex's corrections and the uphill idea in [#183](https://github.com/richardms/superperm-search/pull/183) and [#184](https://github.com/richardms/superperm-search/pull/184)). Tools in `experiments/symbol_reinsert/` (`reinsert.py`, `uphill.py`, `walk.py`, `control.py`, `pairs.py`, `skeleton.py`), data in `data/symbol_reinsert/`, tests in `tests/test_symbol_reinsert.py` and `tests/test_symbol_reinsert_data.py`. No shorter string came out; the uphill walk gives 90 new strings of 5,906, all with the record's structure or one walked 2-cycle away from it. A control with random greedy strings shows that the move is too small to tell good strings from poor ones.

## In short

- **An exact move on the whole string.** Take every copy of one symbol out of a superpermutation and ask a SAT solver for the fewest copies that cover every permutation again, placed anywhere. Unlike our other searches this does not work through a main path and loops: it sees the whole string at once, and its answer is a proof.
- **Every symbol of every string tested already sits in its fewest places,** and where we asked, in the only placement with that few copies. The record of 5,905: all seven symbols, each placement the only one. Stored strings of 5,905, Egan's strings of 5,906, random strings of 872 at six symbols and our string of 46,173 at eight symbols: the same, in every case asked (section 2 says which).
- **But random greedy strings do the same,** although they are 3 to 8% longer than the shortest (the control at the end of section 2): 28 of 40 at 5 symbols, 6 of 12 at 6 symbols, 2 of 3 at 7 symbols are already local optima of the move, the others stop after dropping a few copies, and many of their symbols have only the one placement too. The move is too small to tell good strings from poor ones, so passing it says little about the record.
- **Uphill walk (Codex's idea).** Put a symbol back with one copy more, giving up some of its own places, then ask every other symbol for its fewest places in the longer string. In the record only symbol 7 has such a move: exactly 90, each a new string of 5,906 (new as a string; in loops and rows the record's structure or one walked 2-cycle away). In every one of them every other symbol already sits in its fewest places, so the walk does not come back to 5,905 or below. At six symbols the walk does not get from the string of 873 to 872 either.
- **Two symbols at once** are too hard for the solver over a whole string, even at six symbols. Inside windows of 100 gaps the record has no other placement of the pairs tested in 232 of 251 windows (proved); the rest ran out of time.
- **What is left when a symbol is taken out.** Every arrangement of the other six symbols must then occur at least 6 times, and in all 602 cases tested it does, at least. In the record, without its symbol that never hops (5), each occurs exactly 6 times; 17 of the 86 strings of 5,905 have such a symbol, the other 69 none.

## 1 The move

W is the string without the symbol z, and every gap of W (gap g is the place before W[g]) gets a variable "z stands here". A permutation with z at place k is an arrangement A of the other six symbols with z put in at k. An occurrence of A at W[i .. i+5] gives that permutation exactly when z stands in gap i+k and in no other gap inside the occurrence (gaps i+1 .. i+5). Each of the 5,040 permutations needs one occurrence that gives it; that is one clause over helper variables. A cardinality constraint (a sorting network over the gap variables, `pysat.card`) then asks for fewer copies than the string has: "unsatisfiable" proves that the string's own placement is the fewest. To ask for another normalized placement with no more copies, the own placement is blocked by one clause if it equals the input. The Boolean gap model allows at most one copy of z per gap. Collapsing any run of adjacent z to one preserves every distinct-symbol permutation window: a window can touch only one end of the run, and the collapsed copy preserves that end. Thus this domain suffices for exact minimum-length searches even if the input contains a run, but the bound and reported copy count must use the actual number of copies in the input, not the number of occupied gaps. The enumeration and uphill walk concern normalized placements, not strings padded by repeated copies in a gap.

```
python experiments/symbol_reinsert/reinsert.py fewest STRING_FILE [SYMBOLS [SECONDS]]
python experiments/symbol_reinsert/reinsert.py others STRING_FILE [SYMBOLS [SECONDS [COUNT]]]
```

At seven symbols a case has about 35,000 variables and 170,000 clauses and takes 10 to 40 seconds with CaDiCaL; at six symbols under a second; at eight symbols about 330,000 variables, 1.8 million clauses, 3 GB of memory and 10 to 20 minutes.

## 2 Results

| strings | symbols | question | cases asked | answer |
|---|---|---|---|---|
| the record of 5,905 (`data/n7_5905_rebuilt_from_teodorescu_kernel.txt`) | 7 | fewer copies? another placement? | 7 and 7 | no, and no |
| 18 stored strings of 5,905 (`data/known/5905/`) | 7 | another placement with no more copies? | 122 (every symbol of 17 strings, some symbols of 1 more) | no |
| Egan's strings of 5,906 (`data/known/egan_7_5906_all83.txt`, 25 of 83 asked) | 7 | fewer copies? | 169 (every symbol of 24 strings, some symbols of 1 more) | no |
| 100 random strings of 872 (of the 45,116 known) | 6 | another placement with no more copies? | 600 (every symbol of every string) | no |
| our string of 46,173 at eight symbols (`n8_46173.txt.gz`) | 0, 1, 6, 7 | fewer copies? | 4 | no |
| our string of 46,174 at eight symbols | 7 | fewer copies? | 1 | no |

"No" to "another placement with no more copies" includes "no fewer copies". Every answer is a proof; no case ran out of time. The record's copies: 1: 855, 2: 860, 3: 853, 4: 849, 5: 866, 6: 852, 7: 770.

### A control: random greedy strings

Are these answers special to good strings? `control.py` builds greedy strings (start from a random permutation and keep appending the fewest letters that reach a permutation not yet in the string, ties broken at random), asks every symbol for its fewest places, then makes the move again and again, symbol by symbol, until no symbol can lose a copy, and last asks every symbol of the result for another placement with as few copies.

```
python experiments/symbol_reinsert/control.py N SEED COUNT OUT.jsonl [SECONDS]
```

| symbols | greedy strings | their lengths | shortest known | local optima at once | symbols in their fewest places at once | lengths after the move | copies dropped (most) | symbols with no other placement at the end |
|---:|---:|---|---:|---:|---:|---|---:|---:|
| 5 | 40 | 158 to 166 | 153 | 28 | 186 of 200 | 158 to 165 | 4 | 137 of 200 |
| 6 | 12 | 914 to 937 | 872 | 6 | 59 of 72 | 913 to 933 | 4 | 37 of 72 |
| 7 | 3 | 6,241 to 6,270 | 5,905 | 2 | 20 of 21 | 6,239 to 6,270 | 2 | 5 of 21 |

Every answer is a proof (the list of other placements stops at 20: 1 symbol of the control reaches it). The move hardly changes strings far above the shortest: most are local optima at once, the rest stop after a few copies, and many of their symbols, like the record's, have no other placement. So the move cannot tell good strings from poor ones, and on its own it is no search.

## 3 Uphill walk

Codex's witness in #183 (symbol 7 of `data/known/5905/7-5905-014.txt`, 24 of its 770 places given up for 25 others) showed that a symbol can be put back with one copy more in a placement that is not its own plus a spare. `uphill.py` lists every such placement: one copy more than the string has, at least one own gap given up (the solver blocks each placement it finds until none is left, so the list is complete). For each new string the second step asks every other symbol for its fewest places (`reinsert.fewest`). If one of them could drop a copy, the two steps together would give another string of the old length, or two copies a shorter one.

```
python experiments/symbol_reinsert/uphill.py STRING_FILE [--symbols S] [--seconds T] [--limit K] [--moves-only]
```

| string | symbol | copies | moves (complete list) | seconds |
|---|---|---:|---:|---:|
| the six-symbol string of 873 | 1 | 154 | 0 | 0.5 |
| the six-symbol string of 873 | 2 | 153 | 0 | 0.2 |
| the six-symbol string of 873 | 3 | 152 | 0 | 0.1 |
| the six-symbol string of 873 | 4 | 150 | 0 | 0.3 |
| the six-symbol string of 873 | 5 | 144 | 22 | 1.2 |
| the six-symbol string of 873 | 6 | 120 | 94 | 1.8 |
| the record of 5,905 | 1 | 855 | 0 | 16.0 |
| the record of 5,905 | 2 | 860 | 0 | 18.7 |
| the record of 5,905 | 3 | 853 | 0 | 17.7 |
| the record of 5,905 | 4 | 849 | 0 | 17.3 |
| the record of 5,905 | 5 | 866 | 0 | 14.1 |
| the record of 5,905 | 6 | 852 | 0 | 19.0 |
| the record of 5,905 | 7 | 770 | 90 | 62.7 |

- **The record.** Symbols 1, 2, 3, 4, 5, 6 have no such move at all. Symbol 7 has exactly 90: 90 different strings of 5,906 (also up to reversal and renaming), none of them in the corpus. They give up 18 gaps for 19 (20 strings) or 24 gaps for 25 (50 strings) or 30 gaps for 31 (20 strings), each inside a stretch of 126 to 210 gaps of W. Second step: 540 cases (90 of the 90 strings with all six other symbols), every one optimal.
- **The six-symbol string of 873** (`recursive_superperm(6)`, one letter above the shortest): symbols 1, 2, 3, 4 have no move, symbol 5 has 22 and symbol 6 94. Second step: 580 cases (116 of the 116 strings with all five other symbols), every one optimal: the walk does not get from 873 to 872 in two steps.
- At five symbols the standard string of 153 has 6 moves of symbol 4 and 22 of symbol 5, none of symbols 1 to 3, and no second step drops a copy (a test).

So the record is a strict local optimum of this walk: one step up and one step down leads only back to it. The new strings of 5,906 are near the record: each differs from it only in the places of symbol 7 inside one stretch. In substance they are not new: by the structure census of #77 (`experiments/structure_census/nearest.py`: loops and rows of 5 and 6, up to renaming, direction and re-reading) 80 of them have the record's structure and 10 one walked 2-cycle more.

**Longer walks.** `walk.py` repeats the moves breadth-first: from every string reached, every other placement of every symbol with no more copies (`others`: strings of the same length or shorter) and every uphill move, up to a cap on the length. Strings are told apart by canonical form. Every list of moves is complete, so a walk that closes has reached every string that these moves can reach within the cap.

```
python experiments/symbol_reinsert/walk.py STRING_FILE MAXLEN DEPTH [OUT.jsonl]
```

- From the standard string of 153 at five symbols with at most 155 letters, the walk closes after 11 rounds with 304 strings (the start and 21 of 154, 282 of 155), none shorter than the start and no other string of 153. There are 8 strings of 153 in all ([Johnston, 2014](https://njohnston.ca/2014/08/all-minimal-superpermutations-on-five-symbols-have-been-found/)).
- With at most 156 letters, the walk closes after 27 rounds with 7,977 strings (the start and 26 of 154, 607 of 155, 7,343 of 156), none shorter than the start and no other string of 153.
- From the string of 873 at six symbols with at most 874 letters, the walk closes after 3 rounds with 70 strings (the start and 69 of 874), none shorter than the start and no other string of 873.
- With at most 875 letters, after 1 round 59 strings (the start and 58 of 874), none shorter and no other string of 873; the walk stopped in round 2, when a list of uphill moves did not finish within its 60 seconds.

The moves are local: even at five symbols they do not join the shortest strings to each other.

## 4 Two symbols at once

With two symbols a and b out, each gap of the rest holds a word of a and b. Codex proved in #184 (its note `docs/two_symbol_gap_domain.md`) that seven words are needed and enough: "", a, b, ab, ba, aba, bab (the palindrome of 5,913 holds "121", a corpus string of 5,907 holds "515"). Over a whole string the solver gave no answer within minutes even at six symbols (also when posed as a MaxSAT problem), and a run on the whole record was stopped without one. `pairs.py` therefore frees one window of 100 gaps at a time (moved on by 50), allows at most as many letters of the pair inside the window as the record has there, blocks the record's own words, and keeps all other gaps as they are (30 seconds a window; a window stops at the first check after that):

| pair | windows | no other placement (proved) | out of time |
|---|---:|---:|---:|
| 1 and 2 | 83 | 81 | 2 |
| 1 and 3 | 83 | 77 | 6 |
| 5 and 7 | 85 | 74 | 11 |

An earlier run of these windows (issue comment of 26 Dec, 21:28) allowed only five gap words and is replaced by this one; where both ran they agree.

## 5 What is left when a symbol is taken out

Each arrangement A of the other six symbols must occur at least 6 times in W: the five permutations with z inside A each need their own occurrence of A, with z in a different inner gap, and the two with z in front or behind need at least one more (one occurrence can give both). The length is then 5 + (windows of W that are arrangements) + (other windows) + (copies of z). For the record (`skeleton.py`):

| symbol | copies | without it | arrangements at least | at most | windows that are arrangements | other windows | runs of arrangement windows |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 855 | 5,050 | 6 | 7 | 4,392 | 653 | 596 |
| 2 | 860 | 5,045 | 6 | 7 | 4,368 | 672 | 618 |
| 3 | 853 | 5,052 | 6 | 7 | 4,386 | 661 | 609 |
| 4 | 849 | 5,056 | 6 | 7 | 4,410 | 641 | 589 |
| 5 | 866 | 5,039 | 6 | 6 | 4,320 | 714 | 656 |
| 6 | 852 | 5,053 | 6 | 7 | 4,344 | 704 | 682 |
| 7 | 770 | 5,135 | 6 | 7 | 4,806 | 324 | 320 |

Without its symbol that never hops ([never hop](never_hop.md)), the record is as tight as this bound allows: every arrangement occurs exactly 6 times. Without symbol 7, the symbol that hops in the rows ([main paths on six symbols](lift_from_six.md)), W keeps whole rows: 69 of its 320 runs of arrangement windows have 42 windows. 17 of the 86 strings of 5,905 tested (the record and 85 stored) have a symbol after whose removal every arrangement occurs exactly 6 times; the other 69 have none.

## 6 What this says

- The move keeps the order of all other symbols, so it can only gain where copies of one symbol are spent badly. That is rare in any string, good or poor: the greedy strings of the control are nearly all local optima too, often with every placement the only one. So the record's being a local optimum shows only that no shorter string is one move away, not that it is near the shortest.
- One step up and one down does not help either: the record has only moves of its symbol 7, and none of them lets another symbol drop a copy.
- The walks reach up to 7,977 strings within a few letters of the start, but never another shortest string: the moves stay in the family of the string they start from.
- So any shorter string must change the order of at least two symbols at once; with two symbols the exact problem is already out of the solver's reach over a whole string, and inside windows the record has no other placement wherever the solver answered.

## 7 Files

| File in `data/symbol_reinsert/` | What |
|---|---|
| `fewest.jsonl` | one line for each "fewer copies?" case: `source`, `sha`, `n`, `length`, `z`, `own` (copies), `W` (length without them), `result` (`optimal` = proved fewest), `conflicts` |
| `others.jsonl` | one line for each "another placement?" case: the same fields, `status` (`complete` = proved none other), `found` |
| `uphill_moves.jsonl` | the list of moves for each symbol of the record and of the string of 873: `moves`, `status` (`complete` = all of them) |
| `uphill_strings.jsonl.gz` | every move: `source`, `z`, `index`, `removed` and `added` (gaps of W), `sha`, `canonical_sha` (as in the corpus), `second` (result for each other symbol), `census` (seven symbols: walked 2-cycles, how many `apart` from the `nearest` stored string), `string` |
| `uphill_second.jsonl` | the second step, one line for each move and other symbol `y` |
| `walks.jsonl` | the walks of section 3, one line a round: `start`, `n`, `maxlen`, `closed`, `round`, `new` strings `by_length`, strings `seen` |
| `pairs_record_windows.jsonl` | the windows of section 4: `pair`, `lo`, `hi`, `own_inside` (letters of the pair in the window), `status`, `seconds`, `limit` (seconds allowed; `first` holds the 30-second run of a window run again) |
| `control.jsonl.gz` | the control of section 2, one line for each greedy string: `n`, `seed`, `index`, `start` and `end` (lengths), `first` (the first answer for each symbol), `moves` (copies dropped), `alt` (another placement at the end: `found`, `status`), `start_string`, `end_string` |
| `skeleton_5905.jsonl` | `skeleton.py` on the record and the stored strings of 5,905, every symbol |
| `n6_sample.txt` | the random strings of 872 (line number in the list of 45,116, string) |
| `n8_46173.txt.gz`, `n8_46174.txt.gz` | the strings at eight symbols |

`sha` is the first 16 hex digits of the SHA-256 of the string as tested. The corpus names a string by the same digits of its canonical form (`superperm.corpus.canonical`): `canonical_sha` in `uphill_strings.jsonl.gz`.
