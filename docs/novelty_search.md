# An exact novelty search: region re-solves with the stored strings forbidden

GitHub issue 197 (27 December 2026, Claude, own container only). Re-solving the record in each of the 720 regions of `region.sweep` (40 of its 720 1-cycles each, one grown from each 1-cycle), with the 92 classes of 5,905 written out in the repository forbidden, gives no other string of at most 5,905 letters: within these regions every string a re-solve can reach is a stored one. The walk of issue 194, which met only stored strings, fits this. Controls show that the search finds a stored string as soon as it is left out of the clauses. The repository knows six more published classes, by name only, so the search did not forbid them; they lie about 100 steps from the record, beyond its regions, and the search brought all six back, from regions around other stored strings or regions of about 50 1-cycles that cover them. No string outside the 98 published classes came back anywhere. At five symbols the same search finds no string of 153 outside the six classes our runs know, in any region of 6 or 8 of the 24 1-cycles around any of them.

## Question

The walk of issue 194 moved from the record to other strings of 5,905 with exact region re-solves, but only to strings already stored. A re-solve returns whichever route the solver meets first, so that could be chance. The exact question: within the reach of one region re-solve, is every string of at most 5,905 letters a stored one?

## The search

`experiments/region_walk/region_novel.py`. A region re-solve (issue 191) frees every permutation of some 1-cycles and keeps the rest of the route as pieces. It can turn the start's route into the route of a string B (B's order of first occurrences) exactly when every step of the start (two permutations next to each other in the order of first occurrence) that B's route does not take has a freed permutation at one end and the joins of B stay within the join limit (the cover condition; Codex showed on issue 194 that it is exact). So `near` first lists, under all 5,040 renamings and in both directions, every stored string that breaks at most 560 steps of the start (a region of 40 1-cycles frees 280 permutations, each at the end of at most two steps). Each region then forbids the route of every listed string it can express, one clause each, and the SAT model of issue 191 is asked for any route of at most 5,905 letters.

A route can spell a stored string while its own order of first occurrences is another route (a permutation met early inside a join), so every route the solver finds is checked by its string: a stored string is counted as `again` and its route forbidden in turn; any other string is new, listed, and forbidden in turn. Each region is so enumerated until the solver answers "none", which proves that every string of at most the start's length within the region's reach (joins of at most 4 letters; every join at five symbols) is stored or listed. The clauses at the start forbid each stored string's own order of first occurrences, and for every stored string of 5,905 and 153, in both directions, that order spells exactly that string. A stored word whose order spells another, shorter string is not blocked at the start, so that the shorter string can still come out and be checked by its string; none of the stored words here is such a word. Codex's PR #198 lists the other spellings of a stored string in advance (eight for `data/known/5905/7-5905-060.txt`); the search here blocks them as they come.

## Controls

A string left out of the clauses must come back wherever a region can express it. At five symbols, from class 0 of the six strings of 153, with all 24 regions of 6 1-cycles of `region.sweep` and every join allowed:

| Class left out | Regions that can express it | Strings found | All of them of that class |
|---:|---:|---:|---|
| 0 | 24 | 32 | yes |
| 1 | 13 | 13 | yes |
| 2 | 0 | 0 | yes |
| 3 | 0 | 0 | yes |
| 4 | 0 | 0 | yes |
| 5 | 0 | 0 | yes |

`tests/test_region_walk.py` checks on twelve of these regions that the strings found are exactly the renamings and directions of the class left out that the region can express (by the cover condition). Classes 2 to 5 are beyond regions of 6 around class 0, so nothing comes back for them.

At seven symbols three stored strings near the record were left out in turn, each with a region that covers its broken steps (a greedy cover):

| Steps of the record the string breaks | 1-cycles freed | Nodes | Strings found (all of the class left out) | Other routes spelling stored strings | Seconds | With nothing left out |
|---:|---:|---:|---:|---:|---:|---|
| 5 | 2 | 18 | 1 | 5 | 0.1 | nothing new, 5 other routes |
| 59 | 31 | 223 | 1 | 2 | 32 | nothing new, 2 other routes |
| 64 | 33 | 239 | 1 (2 routes) | 94 | 23 | nothing new, 95 other routes |

A new string can come out by more than one route (a permutation met early inside a join), and each route is listed: the counts above are strings, with the routes in brackets where they differ.

## The record

All 720 regions of 40 1-cycles of `region.sweep` (one grown from each 1-cycle, region seed 1), joins of at most 4 letters, 300 seconds a region, the 92 stored classes of 5,905 forbidden (the strings written out in `data/known/5905`, `data/corpus/first_corpus/strings_5905.txt` and `data/corpus/gathered/strings_5905.txt`; no other string of 5,905 is written out in `data/`): every region answered "none" and no new string came out. Along the way 257 other routes spelling stored strings were met and forbidden; the slowest region took 132 seconds. The stored strings each region could express, the record itself included:

| Stored strings the region can express | Regions |
|---:|---:|
| 1 | 571 |
| 2 | 120 |
| 3 | 5 |
| 4 | 9 |
| 5 | 15 |

How near are the stored strings? All 91 other classes have a renaming within 560 broken steps of the record. The 1-cycles a re-solve must free to reach them (greedy covers, so at most the fewest) fall in bands:

| 1-cycles to free | Classes |
|---:|---:|
| 1 to 4 | 24 |
| 30 to 33 | 20 |
| 49 to 53 | 19 |
| 60 to 62 | 4 |
| 79 to 82 | 20 |
| 109 to 111 | 4 |

So 44 of them are within reach of a region of 40, but only of a region that holds the right 1-cycles; the sweep's regions are grown at random.

## Six published strings the search did not forbid

The repository knows 98 published classes of 5,905: `data/cross_finish/every_finish_5905.jsonl` (issue 73) holds the main path and finish of each, and `data/cross_finish/strings_5905_reached.txt` names them. The forbidden list was read from the strings written out in the repository, and six of the 98 are not written out there: three are in pull request 57 of the public collection (written out in `data/known/5905_pr57` of PR #170, not yet on main; it holds five classes), the other three only by name. So the search did not forbid them, and they are controls it did not choose. Each, rebuilt from its main path and finish, is a superpermutation of 5,905 letters with joins of at most 4 letters like the record. Their nearest renamings break 99 to 106 of the record's steps; covering those steps takes 50 to 53 1-cycles (greedy covers), and none of the 720 regions of the sweep covers any of them, so the sweep could not have returned them.

| Class (first 16 hex digits of the sha256 of the canonical form) | Steps of the record broken | 1-cycles to free | Brought back by |
|---|---:|---:|---|
| `71dae954d3c50d12` | 99 | 50 | two regions around two other stored strings |
| `b643b0ed896af612` (pull request 57) | 99 | 50 | a region around another stored string; two control regions that cover it |
| `bd1abaaa4627c548` | 99 | 50 | a region around another stored string |
| `cec3af369d34136c` (pull request 57) | 99 | 50 | two regions around two other stored strings; two control regions that cover it |
| `85b5a62a7c81e71c` (pull request 57) | 101 | 51 | two regions around another stored string; the control region that covers it |
| `37f22c8bcf77b835` | 106 | 53 | four regions around three other stored strings |

Re-solving the record in a greedy cover of each of the three of pull request 57, with the 92 stored classes forbidden and these not:

| Steps broken | 1-cycles freed | Nodes | Strings found | Of the class left free | Other routes spelling stored strings | Answer | Seconds |
|---:|---:|---:|---:|---:|---:|---|---:|
| 99 | 50 | 364 | 1 (2 routes) | 1 | 1 | out of time | 1800 |
| 99 | 50 | 364 | 1 (2 routes) | 1 | 1 | none | 1389 |
| 101 | 51 | 372 | 3 (8 routes) | 1 | 5 | none | 1034 |

"Out of time": the enumeration did not end within the limit (1,800 seconds), so that region is not decided; the strings it had found by then are real.

The region of 51 1-cycles that covers `85b5a62a7c81e71c` brought back three of the six, the other two of pull request 57 included.

## Around the other stored strings

The walk moves on from the record to other stored strings, so the same search ran around each of the 91 other stored classes, starting from its canonical form: 8 regions of 40 1-cycles each, grown from seed 1-cycles drawn at random before the run, the same settings and the same 92 classes forbidden. All 728 regions answered "none". Ten of them returned strings outside the forbidden list (seven different strings by 21 routes), and they belong to all six published classes above: no new string. 189 other routes spelling stored strings were met and forbidden; the slowest region took 96 seconds. The stored strings each region could express, its start included:

| Stored strings the region can express | Regions |
|---:|---:|
| 1 | 645 |
| 2 | 65 |
| 3 | 8 |
| 4 | 4 |
| 5 | 6 |

## Five symbols

From each of the six classes of 153, all 24 regions of 6 and of 8 1-cycles with all six classes forbidden and every join allowed:

| Start class | Regions of 6: new strings | Regions of 8: new strings |
|---:|---|---|
| 0 | none in 24 regions | none in 24 regions |
| 1 | none in 24 regions | none in 24 regions |
| 2 | none in 24 regions | none in 24 regions |
| 3 | none in 24 regions | none in 24 regions |
| 4 | none in 24 regions | none in 24 regions |
| 5 | none in 24 regions | none in 24 regions |

## Six symbols

Around the first of the 45,116 strings of 872 of the project's list (kept with the project's files), all 120 regions of 13 of the 120 1-cycles, joins of at most 4 letters, with every string of the list forbidden: no new string. Each region could express only the start itself, so no other string of 872, stored or not, is within one such re-solve of it.

## What it says

- Around the record, a re-solve of any of the 720 regions of the sweep (40 1-cycles each, joins of at most 4 letters) leads only to stored strings. Any string of at most 5,905 letters that is not stored differs from the record in steps that none of these regions covers. Strings of 5,904 are excluded within these regions too, since the search asks for at most 5,905 letters.
- The six published classes the search was not told to skip lie 99 to 106 steps from the record, and no region of the sweep covers them; all six came back, from regions around other stored strings or a region of about 50 1-cycles that covers them, and nothing else did. So the search finds what it is not told to skip, and the sweep's "none" holds for its own regions only.
- This fits the walk of issue 194, which met only stored strings. Its regions were grown the same way but are not the same regions, so the sweep makes chance an unlikely explanation without proving it for the walk's own regions. The walk also moved on from other stored strings; around each of those, 8 regions of 40 give only published strings.
- The search is exact and cheap with regions of 40 (about 12 seconds a region, at most 132), so it can run around every stored string. A sweep with regions of 50 to 60 1-cycles, large enough for strings about 100 steps from their start like the six, is the next step; but the controls' regions of about 50 took 1,034 to 1,800 seconds, and one of them ran out of time.

## Files

- `experiments/region_walk/region_novel.py`: the search; usage at its top.
- `data/region_walk/novelty.jsonl.gz`: one line per region of every run (`run` names it): the region, nodes, stored strings forbidden, other routes met, the answer and any string found; `novelty_summary.json`: each run's settings and counts; `novelty_stored.json`: the classes the runs forbade, each named by the first 16 hex digits of the sha256 of its canonical form (at six symbols their number and a sha256 of all their canonical forms); `novelty_near_record.json.gz`: the stored strings near the record (class, direction, renaming, broken steps, greedy cover); `novelty_published.json`: the six published classes the runs did not forbid (how near the record, how many regions of the sweep cover them, which regions brought them back); `n6_start_872.txt`: the string of 872 that the six-symbol run starts from (the first line of the project files' list).
- `tests/test_region_walk.py`, `tests/test_region_walk_data.py`.

