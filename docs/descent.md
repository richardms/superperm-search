# Descent from Egan's family of 5,906 to 5,905

GitHub issue 214 (27 December 2026, Claude, own container only). The stored strings of 5,906 are two families with
nothing between (issue 77, `docs/structure_census.md`): the record-type family, 0 to 22 walked 2-cycles from the
nearest string of 5,905, and Egan's family, 75 to 96 apart. A string of 5,905 next to Egan's family would be a second
construction of 5,905. This search frees regions of 100 1-cycles (a seventh of the string) around each of 251 strings
of Egan's family, 8 around each, and asks, exactly, for any string of at most 5,905 letters in each region. Of the
2,008 regions, all 2,008 answered "none": 1,532 were settled by the Lagrangian bound of issue 206 alone and 476 by
SAT. No region holds a string of 5,905 or less. Around record-type strings of 5,906, 1 walked 2-cycle from a 5,905,
the same search does find the published string of 5,905 next to them: in all 70 regions grown from 1-cycle 1234567,
where they differ from it. The 70 regions grown from 1-cycle 1523467 hold nothing shorter.

## The strings

- Egan's 83 classes of 5,906 (`data/known/egan_7_5906_all83.txt`).
- The 168 strings of 5,906 that the crossings and flips of issue 73 made (`data/cross_finish/strings_new.jsonl.gz`)
  whose census distance to the nearest 5,905 is 75 or more (field `nearest_5905` of
  `data/structure_census/strings.jsonl.gz`): `data/descent/issue73_far_5906.txt`, in the order of
  `family_relink.family`. The other 70 strings of 5,906 there, issue 73's complete lists, are 1 apart: record-type,
  and the control (`data/descent/control_record_type_5906.txt`).
- Each string spells its own order of first occurrences, so its route is the string itself.
- The tools number the strings of a file as `family_relink.family` does, by the sha256 of their canonical form: field
  `a` of each line, with `a_sha` the first 16 hex digits of that sha256 (the string's name).

## The regions

`experiments/region_walk/lagrange_sweep.py around FILE 100 5905 900 OUT --every 90` (issue 206): for each string, the
regions of `region.sweep` (issue 191) grown from every 90th 1-cycle, 8 a string, as issue 197 did around the published
strings. Joins of at most 4 letters, as before; at most 900 seconds a region.

- The target is 5,905 and each start string has 5,906 letters, so its own joins cost one letter more than the region's
  budget. The bound cannot stop at the start's own cost as it did around the record: it has to climb above the budget
  to settle a region.
- Nothing is forbidden, so "none" proves that the region holds no string of 5,905 or less at all, published or not.
  The published strings are far from all these strings anyway: 75 or more walked 2-cycles in the census, and issue 202
  found none within 560 broken steps of Egan's strings.
- The bound runs compiled (pull request 218), with the same numbers as the plain Python code to the last bit. A region
  the bound alone settles takes a median of 0.4 seconds, one that needs SAT a median of 8.5 seconds (Egan's strings).
- Egan's regions were first run with the bound in plain Python, which changed to the compiled bound part way through,
  then all again with the compiled bound. The table reports the second pass. 593 regions have both: 591 agree in every
  field but the time, and the other 2 ran out of time in the first pass, where the plain bound used most of the 900
  seconds (string 34 (`680cc9a7a060a469`) around 1-cycle 1567234: "time" after 916 seconds, now "none" by SAT in 784
  seconds; string 34 (`680cc9a7a060a469`) around 1-cycle 1734256: "time" after 914 seconds, now "none" by SAT in 326
  seconds).

| Run | Regions | Decided by the bound alone | By SAT | "none" | Found | Out of time | Minutes of solving | Median seconds | Most seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Egan's 83 strings, regions of 100 | 664 | 532 | 132 | 664 | 0 | 0 | 95 | 0.5 | 783.7 |
| Issue 73's 168 far strings, regions of 100 | 1,344 | 1,000 | 344 | 1,344 | 0 | 0 | 197 | 1.9 | 729.6 |
| Control: record-type strings of 5,906, regions of 100 | 140 | 70 | 70 | 70 | 70 | 0 | 3 | 1.3 | 3.0 |
| Egan's strings, first pass (plain bound, then compiled) | 593 | 509 | 84 | 591 | 0 | 2 | 450 | 7.8 | 916.3 |
| Control, first look (plain bound) | 10 | 0 | 10 | 0 | 10 | 0 | 24 | 145.8 | 169.2 |
| Probe: Egan's strings, regions of 60 (plain bound) | 2 | 2 | 0 | 2 | 0 | 0 | 0 | 0.8 | 1.0 |
| Probe: issue 73's strings, regions of 60 (plain bound) | 2 | 2 | 0 | 2 | 0 | 0 | 0 | 2.1 | 2.6 |
| Probe: Egan's strings, regions of 100 (plain bound) | 2 | 2 | 0 | 2 | 0 | 0 | 1 | 23.8 | 41.3 |
| Probe: Egan's strings, regions of 150 (plain bound) | 2 | 1 | 1 | 1 | 0 | 1 | 20 | 607.5 | 940.1 |

- The bound passed the budget by as little as 0.000014 letters; the last bound is computed again in integers (issue
  206), so even that proves the region. Where it stayed at or below the budget (by at most 1.85 letters), SAT settled
  the region with the joins whose reduced cost fit.
- Control: the same regions around the 70 record-type strings of 5,906 (issue 73's complete lists, 1 walked 2-cycle
  from a string of 5,905), every 360th 1-cycle (2 a string): each of the 70 regions grown from 1-cycle 1234567, where
  every stored string starts, gives back a published string of 5,905 (by SAT), so the place where the string differs
  from a 5,905 lies in it; the 70 regions grown from 1-cycle 1523467 answer "none", all by the bound alone (such a
  region does not hold that place). Nothing else was found. A first look with the plain bound (every 90th 1-cycle, the
  first 10 regions of one worker in 56, all grown from 1-cycle 1234567) found a published string in 10 of them. The
  search does descend where a string of 5,905 is near.
- Probes before the sweep, with the published strings forbidden: regions of 60 and 100 all settled by the bound alone;
  of the 2 regions of 150, 1 settled by the bound alone in 275 seconds, 1 ran out of time. So the sweep uses regions
  of 100.

## What it says

- Egan's family is tight in the sense of these re-solves: around each of its 251 strings, no region of 100 1-cycles
  holds a shorter string. In every region tried, no shorter way to join the string's own pieces exists.
- With issue 202 (no string of 5,905 between close pairs of Egan's strings) this rules out a second construction of
  5,905 within these moves of Egan's family. Such a construction, if there is one, differs from every string of the
  family in more than one region of 100 1-cycles, or in regions grown from other 1-cycles.

## What it does not show

- Joins of at most 4 letters only.
- Only the regions tried: 8 of the 720 seeds of each string, grown by `region.sweep`'s rule. This is not a global
  exclusion of 5,905 near Egan's family.

## Files

- `data/descent/issue73_far_5906.txt`: the 168 far strings of issue 73; `data/descent/control_record_type_5906.txt`:
  the 70 record-type strings of the control.
- `data/descent/descent_runs.jsonl.gz`: one line per region (fields `run`, `family`, then the line of
  `lagrange_sweep.py around`); `data/descent/descent_summary.json`: per run the settings, the counts and how the bound
  was computed (`bound_code`).
- `tests/test_descent_data.py`: the strings derived again from the census, every region once, the counts, the two
  passes over Egan's strings, and a few regions decided again.
