# Mirror search: later passes (issue 70)

24 December 2026. Continues `docs/mirror_finish.md` (the first pass). Tool: `experiments/mirror_finish/second_pass.py`.
Data: `data/mirror_finish/strings_second_pass.jsonl`, `data/mirror_finish/verdicts_second_pass.jsonl.gz`.

The first pass left cases open: the search had reached its limit on steps. Here they are run again with another
random order of the search and a higher limit. Every new string is measured with the structure census of
issue 77 (`apart`: walked 2-cycles from the nearest string stored before; 0 means the same loops and long rows
as a stored string).

## Summary

| family | open after the first pass | limit now | proved dead | finish | still open |
|---|---|---|---|---|---|
| 5,906, plain mirror pairs, up to 34 rows | 139 | 30 million steps | 68 | 2 | 69 |
| 5,906, one symbol never hops, up to 34 rows | 4 | 300 million | 4 | 0 | 0 |
| 5,906, two symbols never hop, up to 34 rows | 0 (7 were closed in the first pass) | 300 million | confirmed | | 0 |
| 5,907, two symbols never hop, 19 to 23 rows | 1,154 main paths with an open case | 20 million | 720 cases | 18 cases | 125 cases (pass still running: 340 of the 1,154 main paths done) |

- **One new main path of 5,906**: `666636[312]4664666446664664[312]636666` (28 rows). The second finishing
  path, `6666365[213]4664666446664664[132]5636666` (30 rows), is the same main path in another spelling: its
  strings walk the same 2-cycles. It has the middle 16 rows of Egan's `6664664666446664664666` with other ends.
- It has **three structures**: two finishes that are their own mirror image (8 walked 2-cycles apart), and a
  third that is not, 4 from each, found with the four-loop flip of issue 73. All are 52 to 56 walked 2-cycles
  from the nearest stored string (one of Egan's), so they are new in substance. Six new strings in all (three
  per spelling).
- Eight further random orders finish both spellings every time (3 to 16 million steps) and always give one of
  the same two finishes. The region search of issue 73 (150 regions of about 40 loops, every completion listed)
  gives nothing beyond the flip. So this main path has few finishes, like the others of this family.
- The plain mirror-pair count for 5,906 up to 34 rows is now: 3 finishing main paths (the 24 rows of the first
  pass and this one in two spellings), 3,475 proved dead, 69 open.
- The 24-row main path of the first pass, `66664664663[312]66[312]36646646666`, finished in none of eight
  further random orders at 30 million steps (the first pass needed 11.9 million with its one order). Finding it
  was luck, so the 69 open cases may hide more of its kind. A third pass (another order, 100 million steps) is
  started on them.
- The cases that died needed 3.5 to 25 million steps (median 13 million): the first pass's limit of 5 million
  was too low for them, the random order mattered less.
- **5,907**: 18 new strings on 13 main paths so far, 11 of the main paths new. By the census 11 strings are new
  structures (56 to 74 from every stored string) and 7 walk the same 2-cycles as strings of the first pass
  (they are re-readings: rows of 5 at the ends, as in issue 75).
- Nothing at 5,905 or below: those lists were complete in the first pass.

## Files

`strings_second_pass.jsonl`: one line per string: `length`, `route` (the main path), `rows`, `value`,
`never_hop` (symbols barred from hopping), `mirror` (the string is its own mirror image), `known_before`
(stored anywhere in the repository before this pass), `steps`, `loops`, `found_by` (`mirror search` or `flip`),
`walked`, `apart`, `nearest_source`, `nearest_length` (structure census), `string`.

`verdicts_second_pass.jsonl.gz`: the last verdict of every case of these passes: `route`, `never_hop`,
`result` (`works`, `dead`: a proof for that family, `open`), `steps`, `limit`.

To rebuild from the result files of `run_list.py` and `more_seeds.py`:

```
python3 experiments/mirror_finish/second_pass.py --flips OUT_STRINGS.jsonl OUT_VERDICTS.jsonl.gz RESULTS.jsonl ...
```

The strings were compared with every string stored in this repository, not with other public collections, and
they are not added to `data/corpus/`.
