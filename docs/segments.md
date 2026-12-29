# Whole segments of the record's main path: added, dropped, swapped

GitHub issue 281 (29 December 2026, Claude, own container only). Tools: `experiments/glue/stack.py`, `experiments/glue/glue_keys.py` and `experiments/between_ends/other_middles.py` (this issue), with `glue.py` (issue 273), `bare_middle.py`, `two_ends.py` and `finish_all.py` (issue 267) and the SAT finisher `experiments/sat_finish/sat_list.py` (issue 82). Data: `data/segments/`. Tests: `tests/test_segments.py`, `tests/test_segments_data.py`.

Every one of the 91 spellings of the 28 known main paths of 5,905 has exactly five joins of four letters, all [4321], and between them the same four middle segments: A = `6666466636666`, B = `666646646666`, B, C = `6666366646666` (C is A read backwards), between end parts of their own. Issue 277 (`docs/gap_walk.md`) found main paths that drop whole segments. Can a segment be added, dropped or replaced?

In short: with the pieces that stored main paths are made of, no segment can be added. Of the 66 different pieces between joins [4321] in the main paths of `data/menu`, `data/glue`, `data/pantone_menu` and `data/record_range`, these runs (pieces one after the other, joined by [4321]) lay: 66 of one piece, 1,516 of two, 683 of three, 37 of four and none of five. With each piece read backwards as well (109 pieces, Codex's control in pull request 282, counted again here): 109 of one piece, 4,061 of two, 1,424 of three, 51 of four and none of five. No stored string of 5,905 to 5,909 read as one main path has more than five joins [4321]. Gluing the record with itself with all 28 joins as glue gives no main path worth 5,904 that lays, only the 28 known main paths at 5,905, and at 5,906 and 5,907 nothing that works among what was decided. In place of the record's four middle segments, 10 of the 36 other runs of four fit between its end parts, and 4 more with a piece read backwards; with both ends laid anew none gives a string of 5,905, and one and two letters longer at 5,906 35 working main paths (M 365 to 395, 16 of them in other data files) and 79 new strings; at 5,907 87 working main paths (M 345 to 370, none of them in other data files) and 276 new strings.

## Runs of pieces

`stack.py` lays every run of pieces joined by [4321] (a run lays only if the run without its last piece lays, so the runs of each length are found from those one shorter). Of the record's three middle pieces these runs lay: 3 of one piece, 9 of two, 6 of three, 7 of four and none of five; the runs of four are ABAB, ABBC, BABA, BABB, BBCB, BCBC, CBCB.

The stored strings read as one main path (`gather.main_path_of`, both directions; the larger count of the two):

| Length | Classes | Read as one main path | Most joins [4321] | With five |
|---|---:|---:|---:|---:|
| 5,905 | 98 | 98 | 5 | 98 |
| 5,906 | 4,931 | 4,744 | 5 | 646 |
| 5,907 | 21,363 | 21,187 | 5 | 563 |
| 5,908 | 1,878 | 1,824 | 5 | 4 |
| 5,909 | 551 | 423 | 4 | 0 |

## The record glued with itself, all 28 joins as glue

`glue_keys.py` (the gluings of `glue.py`: both readings of each spelling, every cut, at least 8 rows from each, worth 5,904 to 5,907; each main path once by its value and its order of 1-cycles; `settle` with 100,000 nodes), then the SAT finisher at 60 seconds on the open ones of 36 rows or more. 4,806,900 gluings:

| Worth | Gluings with a join of three letters as glue | with a join of four | Different main paths | Verdicts |
|---|---:|---:|---:|---|
| 5,904 | 0 | 0 | 0 | none lays |
| 5,905 | 1,702,456 | 150,332 | 42 | 14 dead; 28 work (the known ones) |
| 5,906 | 315,560 | 146,608 | 297 | 283 dead; 14 open, then dead in the SAT finisher |
| 5,907 | 783,216 | 1,708,728 | 1,456 | 1,030 dead; 168 open, then dead in the SAT finisher; 38 open in both; 220 open, under 36 rows (not given to the SAT finisher) |

## Other middles

`other_middles.py` puts each other run of four pieces that lays in place of A B B C in the record's middle (`record_middle.MIDDLE`: `6666[4321]` A B B C `[4321]66664`) and lays both ends anew around it with `bare_middle.py`'s search (ends of up to 6 rows each at 5,905 and 5,906 and of up to 4 at 5,907, as in `b0_l6`, `b5_l6` and `b10_l4` of `docs/menu.md` for the record's own middle; joins of three letters). The record's own middle in the same script gives back the 5,684 main paths and 12 working ones of `b0_l6` in `docs/menu.md`.

| Middle | Value | M | 5,905: laid | works | 5,906: laid | works | 5,907: laid | works |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B B `666631[231]46646666` B | 8 | 328 | 0 | 0 | 1,408 | 0 | 22,071 | 0 |
| B B C B | 14 | 329 | 2,988 | 0 | 569,486 | 0 | 798,013 | 0 |
| B `66664664[231]136666` B B | 8 | 328 | 0 | 0 | 621 | 0 | 11,425 | 0 |
| B A B B | 14 | 329 | 1,642 | 0 | 312,995 | 0 | 449,745 | 0 |
| B `6666466[3241]536666` B B | 8 | 328 | 0 | 0 | 471 | 0 | 8,284 | 0 |
| `66664664[231]136666` B B `666631[231]46646666` | 2 | 332 | 0 | 0 | 0 | 0 | 4 | 0 |
| `66664664[231]136666` B B C | 8 | 333 | 0 | 0 | 1,736 | 24 | 21,714 | 67 |
| A B B `666631[231]46646666` | 8 | 333 | 0 | 0 | 1,726 | 20 | 21,706 | 36 |
| `6666466[3241]536666` B B `666631[231]46646666` | 2 | 332 | 0 | 0 | 0 | 0 | 4 | 0 |
| `6666466[3241]536666` B B C | 8 | 333 | 0 | 0 | 1,726 | 3 | 21,702 | 16 |
| B B `666635[2431]6646666` B | 8 | 328 | 0 | 0 | 846 | 0 | 14,653 | 0 |
| `66664664[231]136666` B B `666635[2431]6646666` | 2 | 332 | 0 | 0 | 0 | 0 | 4 | 0 |
| A B B `666635[2431]6646666` | 8 | 333 | 0 | 0 | 1,726 | 3 | 21,702 | 16 |
| `6666466[3241]536666` B B `666635[2431]6646666` | 2 | 332 | 0 | 0 | 0 | 0 | 4 | 0 |

The last 4 rows are the runs of four with a piece read backwards that fit (each has `666635[2431]6646666`, the piece `6666466[3241]536666` read backwards), from Codex's pull request 282, run here in the same way. At 5,906 the 3 that work are the main paths of the three strings of that pull request (the same by `extend.ident`); they are left to it and not packed here. At 5,907 they give 16 working main paths and 4 new strings. A main path can come from two middles, read from either end: 60 of the 122 working main paths here do. Already in other data files: 12 main paths in `data/glue/main_paths.jsonl.xz`; 4 main paths in `data/record_range/stored_5906_main_paths.jsonl.xz`.

## Files

- `segments_summary.json`: the counts above.
- `glue_record.jsonl.xz`: every main path of the glue (the `glue.py` fields, value, length, rows, M, `settle`'s result and nodes, `known`, the SAT finisher's verdict and seconds).
- `pieces.json`: the record's pieces and their runs of four; the pieces of the stored main paths and their counts of runs; the same closed under mirror images, with the runs of four that are not runs of the stored pieces; the census of joins [4321] by length.
- `other_middles.json`: `directed`, each of the 36 other runs of four: whether it lays in the frame, its value and M, and what laying both ends gave at 5,905, 5,906 and 5,907; `backwards`, the same for the 4 with a piece read backwards (with the routes of the three main paths of 5,906 that work); `control`, the record's own middle at 5,905.
- `main_paths.jsonl.xz`: the working main paths with another middle (length, route, rows, M, the middles it came from, `stored_in` where a data file already held it) with every finish (loops; `new`: the line in `new_strings.txt.xz`, or the file that holds the string).
- `new_strings.txt.xz`: the new strings (canonical forms, by length and then sha256), not added to `data/corpus/`.
