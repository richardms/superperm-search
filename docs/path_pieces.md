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
- **The pieces of value 10 are beyond the exact searches we have.** 61 are proved dead by the plain search;
  251 are not decided at 200,000 steps. With one symbol barred from hopping (each of the seven in turn, 3 million
  steps each) no finish was found: 45 of the 251 are dead under every bar (all of 43 to 52 rows), the other 206
  have at least one bar that the search could not finish (1,036 of the 1,757 single searches ended dead, 721 did
  not end). Without a bar the search of issue 72 did not end at 10 million steps on the
  six longest (48 rows).
- So the gap stays empty, for the reason met everywhere on this branch: a main path of 25 to 50 rows that is not
  its own mirror image can be neither finished nor proved dead by our searches. Only pieces that are their own
  mirror image can use the mirror-pair search, and among the pieces of value 10 there is none (by the lemma of
  issue 70 a mirror-symmetric main path of value 10 needs an ordinary join at its centre).

## Method

A piece is a run of at least 12 consecutive rows of one of the 91 written main paths of 5,905
(`data/cross_finish/every_finish_5905.jsonl`), with the joins between them. A piece and its mirror image count
once. `pieces.py list` lays every piece, keeps those of value 10 or 15 and runs the plain exact search
(`superperm.forest.settle`, 200,000 steps). `pieces.py any` runs the search of issue 72 without a bar on the
undecided pieces of value 15 (a "dead" there is a proof). `pieces.py bars` runs it with each symbol barred.

The pieces of value 15 that died did so quickly: median 131 steps. Cutting rows off a record main path leaves
1-cycles that no loop can bring in without closing a ring.

## Files

| file | content |
|---|---|
| `experiments/path_pieces/pieces.py` | `pieces(routes)`, and the three runs `list`, `any`, `bars` |
| `data/path_pieces/pieces.jsonl` | the 791 pieces: `route`, `value`, `rows`, `own_mirror`, `result` of the plain search, `steps`, and `loops` where it works |
| `data/path_pieces/value15_any_finish.jsonl` | the two pieces of value 15 the plain search left open: both dead |
| `data/path_pieces/value10_barred.jsonl.gz` | the 251 undecided pieces of value 10 with each symbol barred: `route`, `never_hop`, `result`, `steps` |
