# Pieces cut out of the record's main paths (issue 79)

24 December 2026. Tool: `experiments/path_pieces/pieces.py`. Data: `data/path_pieces/`. Tests:
`tests/test_path_pieces.py`.

## Summary

The census of issue 77 shows a gap: every stored string of 5,906 or 5,907 is either the record's structure with
small damage or a short main path with many loops. The most direct way into the gap is a main path that is a
**piece of a record main path**: some rows cut off one or both ends. The piece is shorter and needs more loops.
Its value says what a finish would give: 15 a string of 5,905 on a shorter main path, 10 a string of 5,906.

| pieces | value | rows | would give | proved dead | work | not decided |
|---|---|---|---|---|---|---|
| 479 | 15 | 48 to 72 | 5,905 | 443 | 36 (the known main paths in other spellings) | 0 |
| 312 | 10 | 23 to 59 | 5,906 | 61 | 0 | 251 |

- **No new string of 5,905.** Every piece of value 15 is proved to have no finish, except the 36 that are known
  main paths written another way; their strings are among the 98 published ones. This includes the record's
  middle with both ends cut off, `666466636666[4321]666646646666[4321]666646646666[4321]666636664666`
  (48 rows): it is its own mirror image with a four-letter join at the centre, has no mirror-pair finish
  (7,879 steps) and no finish at all (725,901 steps).
- **Value 10.** The plain search proved 61 pieces dead and left 251 open, ranging from 23 to 54 rows.
  The 200,000-step limit applies to the final attempt. Earlier attempts at 3,000 and 100,000 and the
  step that triggers each stop explain the recorded 303,003 steps on capped cases.
- Barring one symbol at a time on those 251 pieces gave 1,036 dead and 721 capped searches out of
  1,757, at a limit of 3 million steps per symbol. For 45 pieces (43 to 52 rows) every single bar is
  impossible. A whole-loop tree finish on any of these would need **all seven** hopping symbols among
  its loops. For the other 206 pieces at least one bar remains open. All 251 remain open without a bar.
- The additional unbarred trials on six 48-row pieces stopped at 10 million steps. These are separate
  from the archived plain run. The archive includes five longer undecided pieces of 54 rows.
- None of the 312 value-10 pieces equals its mirror route. Among the 244 with 25 to 50 rows the
  plain search proved 21 dead and left 223 open. Asymmetry rules out using the mirror-pair search
  on these routes. It does not prevent an exact search from deciding some of them.

## Method

A piece is a proper run of at least 12 consecutive rows of one of the 91 written main paths of 5,905
(`data/cross_finish/every_finish_5905.jsonl`), with the joins between them. The full source route is omitted. A piece and its mirror image count once.
`pieces.py list` lays every piece, keeps those of value 10 or 15 and runs the plain exact search
(`superperm.forest.settle`, 200,000 steps). `pieces.py any` runs the search of issue 72 without a bar on the
undecided pieces of value 15 (a "dead" there is a proof). `pieces.py bars` runs it with each symbol barred.

For the 441 value-15 pieces proved dead in the plain run, the median was 131 steps. Cutting rows off a record main path leaves
1-cycles that no loop can bring in without closing a ring.

## Files

| file | content |
|---|---|
| `experiments/path_pieces/pieces.py` | `pieces(routes)`, and the three runs `list`, `any`, `bars` |
| `data/path_pieces/pieces.jsonl` | the 791 pieces: `route`, `value`, `rows`, `own_mirror`, `result` of the plain search, `steps`, and `loops` where it works |
| `data/path_pieces/value15_any_finish.jsonl` | the two pieces of value 15 the plain search left open: both dead |
| `data/path_pieces/value10_barred.jsonl.gz` | the 251 undecided pieces of value 10 with each symbol barred: `route`, `never_hop`, `result`, `steps` |
