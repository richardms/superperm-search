# Descent from far strings of 5,907 to 5,906

GitHub issue 217 (27 December 2026, Claude, own container only). The stored strings of 5,906 are two families with
nothing between (issue 77, `docs/structure_census.md`), and issue 214 found no string of 5,905 next to Egan's family
(`docs/descent.md`). The stored strings of 5,907 are more varied: of the 3,313 stored classes, 3,008 lie at least 62
walked 2-cycles from every stored class of 5,906. A string of 5,906 next to one of them that is not stored would start
a third family of 5,906. This search takes one string from each structure group of those 3,008 classes (628 groups),
frees regions of 100 1-cycles (a seventh of the string) around it, 2 a string, and asks, exactly, for any string of at
most 5,906 letters in each region other than the 742 stored classes of 5,906. Of the 1,256 regions, 1,167 answered
"none" (170 settled by the Lagrangian bound of issue 206 alone, 997 by SAT) and 89 ran out of time after 2 minutes.
The 47 of these with the fewest joins (at most 5,986) were run again with 15 minutes each: 26 answered "none" and 21
ran out of time again; the other 42 were not run again. No region gave a string of 5,906 or less.

## The start strings

- The stored classes of 5,907: every string of 5,907 that the data wrote out on 27 December (pull request 218), as
  `experiments/region_walk/stored_strings.py 5907` lists them, with the three island files of issue 86 skipped
  (`--skip data/mirror_finish/islands_corpus_path.jsonl.xz data/mirror_finish/islands_one_3cycle.jsonl.xz
  data/mirror_finish/islands_three_3cycles.jsonl.xz`): walks of four-loop flips from a few hundred seeds, 44,971
  strings on the corpus's main path alone, which would fill the groups with flips of each other. 3,313 classes.
- The distance is the census's (issue 77, `experiments/structure_census/structure.py`): how many walked 2-cycles of
  the larger set the other string lacks, under the best renaming and direction. For each class, the distance to the
  nearest of the 742 stored classes of 5,906 and to the nearest published 5,905: 3,008 classes are at least 62 from
  every stored 5,906 (and then also at least 62 from every 5,905).
- Groups by structure, with the census rule `classes(..., part=0.75)` (linked when two classes share at least three
  quarters of the larger set of walked 2-cycles, and chains of such links): 628 groups, the largest of 1,408, 140, 76
  classes, 377 of a single class. In each group the class farthest from every 5,906 (then the larger name) is the
  start string: 62 to 90 walked 2-cycles from the nearest stored 5,906 and 63 to 100 from the nearest published 5,905.
- `data/far_descent/far_picks_5907.txt.xz`: the 628 start strings in the order of `family_relink.family` (unpack it
  with `xz -dk` to run the tools on it). `data/far_descent/far_groups.json`: every stored class (name, distance to the
  nearest 5,906 and to the nearest 5,905, group or none) and the picks.
- A first look and a probe started from issue 95's symmetric finishes instead (`data/group_finish`): its 864 strings
  of 5,907 at least 62 from everything then stored (field `apart_stored` of `different_finishes.jsonl.gz`), which fall
  into 405 of the groups, and 6 of the farthest of them. 395 of the picks are among those 864.

## The blocked classes

- `lagrange_sweep.py --known data/far_descent/known_5906.txt` (unpacked from `known_5906.txt.xz`): the 742 classes
  that `stored_strings.py 5906` listed then, Egan's 83 and the census's 522 among them. 45 of them are a published
  5,905 with one letter more at the end. Their name, `known` in every line, is `0f2c84f86f17158e` (the sha256 of the
  sorted classes joined by newlines, first 16 hex digits).
- Nothing is forbidden from the start: a route that spells a blocked class would be counted (`again`) and blocked, and
  the search would go on. None was met in any region.

## The regions

`experiments/region_walk/lagrange_sweep.py around FILE 100 5906 120 OUT --every 360 --novel 20 --known KNOWN` (issue
206; `--known` from issue 216): for each string the regions of `region.sweep` (issue 191) grown from every 360th
1-cycle, 1234567 and 1523467, joins of at most 4 letters, at most 120 seconds a region (900 in the probe and in the
second try), up to 20 strings listed a region. The bound runs compiled (pull request 218).

- Each start string has 5,907 letters and the target is 5,906, so its own joins cost one letter more than the region's
  budget: the bound has to climb above the budget to settle a region.
- The runs' field `a` numbers the strings of the family as `family_relink.family` does (sha256 of the canonical form);
  `a_sha` is the string's name.

| Run | Regions | Decided by the bound alone | By SAT | "none" | Found | Out of time | Minutes of solving | Median seconds | Most seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sweep: one string of each of the 628 groups, 2 minutes a region | 1,256 | 170 | 1,086 | 1,167 | 0 | 89 | 442 | 9.3 | 303.2 |
| The sweep's regions out of time, again with 15 minutes each | 47 | 0 | 47 | 26 | 0 | 21 | 507 | 782.1 | 959.7 |
| First look: issue 95's 864 far strings (the first 65 regions) | 65 | 4 | 61 | 62 | 0 | 3 | 22 | 11.1 | 138.6 |
| Probe: 6 of issue 95's farthest strings, 15 minutes a region | 12 | 2 | 10 | 10 | 0 | 2 | 47 | 12.2 | 933.3 |

- The sweep went over the 628 picks in shares of 4 and later 8 processes (`shares` in the summary); every region of
  the grid is in exactly one line.
- 35 regions were run twice, once in the first look or the probe and once in the sweep: they agree in every field but
  the time.
- In the sweep, the 89 regions that ran out of time had 3,576 to 9,242 joins left for SAT (median 5,882), with the
  bound 0.95 to 2.99 letters below the budget; the regions SAT settled in 2 minutes had at most 5,193 (median 2,867).
  With 15 minutes SAT settled 26 more, of 3,576 to 5,986 joins; the 63 regions still open have 4,683 to 9,242 (median
  6,410). 72 of the 89 lie around strings whose main path the data records as `66666[4321]66666` (a main path of 10
  rows with 132 loops on it, in the census), 4 around `66666[4321]66666[4321]66666[4321]66666`, 1 around
  `6664[312]5[213]46666[4321]66664[132]5[312]4666`, 1 around `56663[213]6[312]46666[4321]66664[312]6[132]36665`; for
  the other 11 the data records no main path.

## What it says

- The far strings of 5,907 do not descend where it was decided: around the 628 picks, no region of 100 1-cycles that
  was decided holds a string of 5,906 that is not stored, and 63 regions are still open. No third family of 5,906
  showed up within these re-solves.
- With issue 214: neither Egan's family of 5,906 nor the far strings of 5,907 came one letter shorter within a region
  of 100 1-cycles. The only shorter strings that these descents met were in issue 214's control, around strings 1
  walked 2-cycle from a published 5,905.

## What it does not show

- Joins of at most 4 letters only.
- Only the regions tried: 2 of the 720 seeds of each string, one string of each group. A group's other strings and
  other seeds were not tried.
- The regions still out of time are open.

## Files

- `data/far_descent/far_picks_5907.txt.xz`, `far_groups.json`, `known_5906.txt.xz`: the start strings, how they were
  picked, and the blocked classes.
- `data/far_descent/far_descent_runs.jsonl.gz`: one line per region (fields `run`, `family`, then the line of
  `lagrange_sweep.py around`; the second try adds `first_seconds` and `first_joins`);
  `data/far_descent/far_descent_summary.json`: per run the settings, the counts and the shares.
- `tests/test_far_descent_data.py`: the start strings derived again (the picks from `far_groups.json`, the first
  look's from issue 95's data), the distances of some picks computed again, the blocked classes, every region once,
  the counts, and a few regions decided again.
