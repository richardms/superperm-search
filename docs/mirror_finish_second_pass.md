# Mirror search: later passes (issue 70)

24 December 2026. Continues `docs/mirror_finish.md` (the first pass). Tool: `experiments/mirror_finish/second_pass.py`.
Data: `data/mirror_finish/strings_second_pass.jsonl`, `data/mirror_finish/verdicts_second_pass.jsonl.gz`.

The later passes include both retries and repeats of decided cases. The tables below compare the two
published archives on 24 December, keyed by main path and sorted barred symbols. A dead case rules out
only that mirror family. A step limit leaves the case open. The census of issue 77 measures distance to
the nearest previously stored walked set.

## Summary

| Family | Open before | Newly dead | Newly working | Still open |
|---|---:|---:|---:|---:|
| 5,906 plain mirror pairs | 139 | 68 | 2 | 69 |
| 5,906 one barred symbol | 12 | 4 | 0 | 8 |
| 5,906 two barred symbols, archived cases | 0 | 0 | 0 | 0 |
| 5,907 two barred symbols, all listed paths | 2,880 | 498 | 18 | 2,364 |

The 30 million step plain run revisited all 139 open paths. The 300 million step one-bar run resolved
the four open cases on paths of 27 to 34 rows and repeated five dead cases. Eight shorter cases remain
open in these archives. The two-bar reruns at 5,906 repeat 29 dead cases and one success.

At 5,907 the partial 20 million step archive has 863 cases on 378 paths of 19 to 23 rows. Of 720 dead
verdicts, 222 repeat earlier decisions. The other results are 18 successes and 125 capped searches.
In that row range 2,052 cases on 950 paths were open before and 1,536 cases on 666 paths remain open.
Across all 4,997 paths the combined totals are 24,022 dead, 45 working and 2,364 open **cases**.
A path can have several bar choices and more than one outcome.

- **Two successful route texts at 5,906** include `666636[312]4664666446664664[312]636666` (28 rows). The second finishing
  path, `6666365[213]4664666446664664[132]5636666` (30 rows), has matching walked sets
  for all three finishes found. It has the middle 16 rows of Egan's `6664664666446664664666` with other ends.
- It has **three structures**: two finishes that are their own mirror image (8 walked 2-cycles apart), and a
  third that is not, 4 from each, found with the four-loop flip of issue 73. All are 52 to 56 walked 2-cycles
  from the nearest stored string (one of Egan's), so they are new in substance. Six new strings in all (three
  per spelling).
- Eight further random orders finish both spellings every time (3 to 16 million steps) and always give one of
  the same two finishes. The region search of issue 73 (150 regions of about 40 loops, every completion listed)
  gives nothing beyond the flip. These trials do not bound the total number of finishes.
- The plain mirror-pair count for 5,906 up to 34 rows is now: 3 finishing main paths (the 24 rows of the first
  pass and this one in two spellings), 3,475 proved dead, 69 open.
- The 24-row main path of the first pass, `66664664663[312]66[312]36646646666`, finished in none of eight
  further random orders at 30 million steps (the first pass needed 11.9 million with its one order). Finding it
  was luck, so the 69 open cases may hide more of its kind. A third pass (another order, 100 million steps) and
  the SAT finisher followed, on the list to 40 rows ([second SAT pass](sat_finish_second_pass.md), section 3): the
  pair search left 46 main paths, the SAT finisher proved 14 of them dead and found known finishes on 3, and 23 are
  without any verdict. No new string came out of it.
- The plain 5,906 cases that died needed 3.5 to 25 million steps (median 13 million): the effect of the changed order cannot be separated
  from the change in limit here.
- **5,907**: 18 new strings on 13 main paths so far, 11 of the main paths new. Seven strings match previously stored walked sets.
  The other 11 are 56 to 74 from the earlier census and represent **10** distinct new walked sets.
  The two routes `6663[213]65[213]46666[4321]66664[132]56[132]3666` and
  `6664[312]55[312]46666[4321]66664[312]55[312]4666` give the same set up to symmetry.
- These passes did not test any new cases at 5,905 or below.

## Files

`strings_second_pass.jsonl`: one line per string: `length`, `route` (the main path), `rows`, `value`,
`never_hop` (symbols barred from hopping), `mirror` (the string is its own mirror image), `known_before`
(stored anywhere in the repository before this pass), `steps`, `loops`, `found_by` (`mirror search` or `flip`),
`walked`, `apart`, `nearest_source`, `nearest_length` (structure census), `string`.

`verdicts_second_pass.jsonl.gz`: one verdict per case, keeping a decision over later open attempts: `route`, `never_hop`,
`result` (`works`, `dead`: a proof for that family, `open`), `steps`, `limit`.

To rebuild from the result files of `run_list.py` and `more_seeds.py`:

```
python3 experiments/mirror_finish/second_pass.py --flips OUT_STRINGS.jsonl OUT_VERDICTS.jsonl.gz RESULTS.jsonl ...
```

The strings were compared with every string stored in this repository, not with other public collections. On
26 December they were added to [`data/corpus/`](../data/corpus/README.md) and compared with one such collection.
