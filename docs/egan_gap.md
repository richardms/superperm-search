# Price walks from Egan's side into the gap

GitHub issue 227 (28 December 2026, Claude, own container only). The stored strings of 5,906 fall into two families
with nothing between them (issue 77): Egan's kind, whose main paths hold at most 180 of the 720 1-cycles (285
classes), and the record's kind, with 350 to 415 (issue 226's harvest added 325 to 390). The price walks of issue 226
left the published strings towards shorter main paths but stayed on the line 4 L + Y = 23,686, which reaches the band
between the families only at longer strings. This note walks from the other side: from the 10 stored strings of 5,906
of Egan's kind with the longest main paths (180 1-cycles), with a price that makes longer main paths cheaper. No walk
took a step: of the 400 regions re-solved, 284 answered "none" at once and 116 ran out of time; given 300 seconds and
the smaller encoding of issue 230, 42 of the 81 of these with the fewest joins answered "none" too and 39 ran out of
time again, and the other 35 were not tried again.

## The walks

`experiments/price_walk/price_walk.py data/egan_gap/starts_m180.txt:J 3 -1 60 60 40 8000+J OUT` (the tool of issue
140), for J = 0 to 9: D 3 and MU -1, so a join of k letters costs 3 k - max(0, k - 2) and a string costs 3 L - Y,
where L is its length and Y the letters of its joins beyond two. With L = 5,909 + Y - M / 5 (issue 50's counts: M =
720 - 5 X, where X counts the visits to 1-cycles beyond one each; in a string built as a main path and pure loops, M
is the number of 1-cycles on the main path), a cheaper string of the same length has a larger Y and a longer main
path. Each start has L 5,906, Y 33, M 180 and 34 rows, so it costs 17,685, and a step needs 3 L - Y at most 17,684:

| Length of the cheaper string | Y at least | 1-cycles of the main path at least |
|---|---:|---:|
| 5,904 | 28 | 165 |
| 5,905 | 31 | 175 |
| 5,906 | 34 | 185 |
| 5,907 | 37 | 195 |
| 5,908 | 40 | 205 |

So a cheaper string of 5,906 has M of at least 185: it would enter the gap or cross it to the record's side (350 to
415 in the stored strings of that kind). A cheaper string of 5,905 or 5,904 needs M of only 175 or 165, which Egan's
family already reaches (up to 180). A cheaper string need not be new (published class 0, `006dc35ea776cc7c`, with L
5,905, Y 76 and M 400, costs 17,639; Codex's correction on pull request 236): a step would be checked for its class
and for where its main path lies, and any string of 5,904 would beat the record.

- The starts (`data/egan_gap/starts_m180.txt`, in `family_relink.family` order) are the stored strings of 5,906 of
  Egan's kind with M 180, found by scanning every data file of main: all 10 come from issue 112's chains
  (`data/chain_parts/`). The stored classes of Egan's kind by M: 100 (207), 105 (5), 110 (5), 120 (12), 130 (31), 140
  (2), 150 (7), 160 (6), 180 (10).
- Each walk re-solves 40 regions of 60 1-cycles (`lagrange_sweep.region_of`, from a 1-cycle and a region seed drawn
  from `random.Random(8000 + J)`), with joins of at most 4 letters, the Lagrangian bound of issue 206 on the changed
  costs, and SAT for at most 60 seconds (checked between SAT calls). A region holds 451 to 473 nodes.

| Walk | Start (first 16 hex digits of its sha256) | Regions | "none" by the bound | "none" by SAT | Out of time | Steps |
|---|---|---:|---:|---:|---:|---:|
| 0 | `37dcab4c236f08d8` | 40 | 6 | 18 | 16 | 0 |
| 1 | `44ac546bd0164dce` | 40 | 6 | 24 | 10 | 0 |
| 2 | `57fbf7a9a82cb87f` | 40 | 10 | 25 | 5 | 0 |
| 3 | `974305fad910308a` | 40 | 9 | 23 | 8 | 0 |
| 4 | `bedfc5652b2189e3` | 40 | 8 | 14 | 18 | 0 |
| 5 | `bfa1e22f9b378fd4` | 40 | 13 | 21 | 6 | 0 |
| 6 | `d8df8dddb7fb8726` | 40 | 5 | 15 | 20 | 0 |
| 7 | `e5c4593f250048ea` | 40 | 4 | 22 | 14 | 0 |
| 8 | `f615a9380b64dc0a` | 40 | 12 | 20 | 8 | 0 |
| 9 | `f8e50e07db27dd64` | 40 | 6 | 23 | 11 | 0 |
| All | | 400 | 79 | 205 | 116 | 0 |

- SAT settled regions of up to 3,362 joins kept; the regions that ran out of time kept 2,351 to 6,305.

## The regions out of time, again

Each region that ran out of time with at most 4,500 joins kept (81 of the 116), grown again from its 1-cycle and
region seed around the walk's start (no walk moved), was re-solved by `price_walk.resolve` with at most 300 seconds of
SAT and the k-simplified modulo totalizer of issue 230 (`card="kmtotalizer"`, pull request 231): 42 answered "none"
(up to 4,168 joins) and 39 ran out of time again (run `retry_kmt_300` in the data).

## What it says

- None of the 10 strings of 5,906 of Egan's kind with the longest main paths is one re-solved region of 60 away from a
  string that this price prefers: around them, no region tried and decided holds a string of 5,906 with M of 185 or
  more, nor a shorter string with the Y of the table.
- From Egan's side, as from the record's side in issue 226, the band between the families of 5,906 is not reached by
  single region re-solves at a price that moves along the families.

## What it does not show

- Only regions of 60, 40 a start, around 10 starts, and one price (D 3, MU -1); a price that weighs Y against L
  otherwise asks other questions.
- Joins of at most 4 letters only.
- 74 regions are open: the 39 that ran out of time again and the 35 with more than 4,500 joins kept, not tried again.

## Files

- `data/egan_gap/starts_m180.txt`: the 10 starts; `data/egan_gap/egan_gap_runs.jsonl.gz`: the lines of the walks
  (field `run`, then the walk's line; the first line of each walk names its start in the repository) and of the retry;
  `data/egan_gap/egan_gap_summary.json`: the settings and the counts.
- `tests/test_egan_gap_data.py`: the starts and where they are stored, every region grown again from its walk's seed,
  the counts, every answer against its bound, the retry choice of regions, and two regions decided again.
