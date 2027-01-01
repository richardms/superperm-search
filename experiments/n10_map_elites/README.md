# MAP-Elites and starting plans at n = 10 (issues 345 and 342)

**Result: a new string of 4,034,842 letters, which ties the record** (W-0483, Bruno Bucciotti, 29 December 2026; still the shortest on
superpermutations.com on 31 December). None shorter. The string is `data/tie_4034842_word.txt.xz`, its plan `data/tie_4034842_plan.sel`.
Two separate programs (`verify.cpp` and a few lines of Python) find all 3,628,800 permutations in it. SHA-256 of the unpacked file:
`a9f437dde6e1d1123ac84f4ef304b5504adff89ab7d258fbf7a684bd3141176c`.

It is not the known string renamed: over all 40,320 renamings of the eight letters and the reversal, its plan shares at most about 4,213 of the
5,040 rows with W-0483, and similar numbers with W-0482 and W-0479 (`same.py`; it tests a sample of rows first, so the maximum is approximate).
It was found from a different symmetric plan, without the record as input. The kind of plan, the starting group of symmetries and the walk types
were learnt from the published strings of Andrei Teodorescu and Bruno Bucciotti, and the model is Jay Pantone's construction.

The model (rows, cost Q, pieces, J) is explained in [`../n10_swaps`](../n10_swaps/README.md): length = 4,032,007 + Q + J. The tie has Q 2,832, 4 pieces, J 3.

**Submitted on 31 December by Richard: [W-0505](https://superpermutations.com/w/W-0505), verified and listed as a tie.** `data/tie_4034842.detour` is the same string with its symbols renamed to start `0123456789`, in the Almanac's Detour format
(letters' SHA-256 `534ddbeda2eca7b679d3f732dc6e5140297080bb29d2f19a2e8683552aca38ef`); `almanac_note_draft.md` is a draft note. `endetour.py` is our own encoder,
written from the format page: it gives the same tokens as the site's own W-0483 file and as its 11 fixtures without literals, and `undetour.py` decodes our file back to the string.

## MAP-Elites (`me.cpp`)
The archive keeps the cheapest plan for each number of pieces, each number of untouched walks and each number of rows shorter than 6.
Moves: small swaps; round trips that join up to 120 walks, found afresh on the plan as it is; connected parts of the difference to another plan
of the archive, under a random relabelling. The piece count is compared with a full count every 1,024 evaluations.

| start (cost 2,688) | time | best | real string |
|---|---|---|---|
| `start_2688_3.sel` with `start_2688_0.sel` | 20 min, 2 cores (tie seen by minute 13) | Q 2,832, 4 pieces, both seeds the same plan | **4,034,842** |
| `start_2688_2.sel`, the record's own base | 20 min, 2 cores | Q 2,832, 6 pieces | 4,034,847 |
| `start_2688_0.sel` alone, older score | 100 s, 2 cores | Q 2,872, 16 pieces | not built |
| `start_2688_3.sel` alone, later run | 55 min, 1 core | Q 2,832, 6 pieces | 4,034,845 |
| `start_2688_2.sel`, later run | 55 min, 1 core | Q 2,832, 6 pieces | not built |
| `start_2688_0.sel`, later run | 20 min, 1 core | Q 2,880, 3 pieces | not built |
| `start_2688_1.sel`, later run | 20 min, 1 core | Q 2,888, 7 pieces | not built |
| the empty plan, older score | 105 s, 4 cores | far off | not built |

**The score.** J is at least pieces - 1, but often more. A closed walk that nothing has touched leaves seven tiny pieces, and these cost about 1.4
letters each. The first version charged this only for walks of 7 rows. It then reported Q 2,816 with 18 pieces as "2,834, below the record", and
Q 2,824 with 13 pieces as one letter above it. Built for real, both give 4,034,853 (`build.py`; `join.cpp` shows that no path of 17 or 18 letters meets
the 18 pieces). Always build the string before believing a score. `build.py` gives a valid string, not always the shortest from a plan.

**Exact test.** A record needs Q + pieces of at most 2,835. The final archives of the two 55-minute runs hold four such plans (Q 2,816 with 15, 17 and 18 pieces, 2,824 with 11).
`join2.cpp` shows that none can be joined cheaply enough, by a path with or without closed cycles: 10 of the 14 needed joins at most. The first one, built, has 4,034,853 letters.

## Starting plans
Every good plan so far is a tiling of the 5,040 loops by closed walks made of a repeated unit. `tiles.cpp` lists such walks of rows 6 and 8 (units of
up to 22 rows with (cost + 3.5) / rows at most 0.75, up to 28 rows at most 0.60: 11,660 kinds), `cols.cpp` places them under a group.
Score here: Q + 2.8 for each walk (10 for an untouched 7-row walk); the record's base has 2,834.

- With the record's group and its two walk types (112 rows of cost 56, 63 of cost 42) there are **exactly 4** tilings (`tilenum.py`, search complete). One is
  the record's base. All four are different under renaming and reversal. Two join well (2 and 3), two badly.
- Groups of order 36 to 180: 31 of 32 solved to the end, none below 2,966 except where no tiling exists at all (`data/tilings_large_groups.txt`). Order 42 ran out of time.
- 24 groups of order 18 to 30, every pair of walk types with 30 rows or more (`two.py`, limit 3,000): only the record's pair works. Three groups were not finished
  (`data/tilings_pairs.txt`). 
- **Every kind of walk at once** (`full.py`, any number of kinds, known pair excluded, 31 December evening): 15 of the 24 groups have no tiling with a score of 2,840 or less.
  Nine were not settled in 8 minutes each, among them g024_91, the record's group (`data/tilings_all_kinds.txt`).
- **The nine, split into parts** (`split.py`, evening and night, limit 2,840): 8 of the 9 searched to the end, no new plan, the record's group included.
  g021_42 stopped at 99.99% of the search, nothing found. So within this walk list the 4 known plans are the only ones in the record's group.
  Groups of less symmetry: g042_63, g015_1, g012_187 and g012_188 searched to the end, none; g012_69 and g012_8 above 99.98%, none so far;
  g012_106, g012_133, g014_126, g012_159, g012_172 hardly begun (under 20%), g012_102 and g012_109 not started.
  Control: with the known pair of walk kinds allowed, the search keeps all 4 known plans and finds them again (`split_control.py`).
  Progress of every group is in `data/split_results.txt`.
- These statements hold for this list of walks, not for all plans. `exact.py` (no walk list) found nothing cheaper either, with time limits.

Older results on the 1,680 and 2,352 plans: `dfs3.cpp`, `iter.py`, `cover.py`. The 1,680 plan gets to Q 2,194 with 659 pieces and stalls.

## Run it
    g++ -std=c++17 -O3 -march=native -w -o me me.cpp ; g++ -O2 -o verify verify.cpp ; xz -dk data/small_swaps.txt.xz ; mkdir out
    ./me data/small_swaps.txt data/relabellings.txt out 0 290 1200 data/start_2688_3.sel data/start_2688_0.sel   # id, seed, seconds
    python3 build.py out/best_0.sel word.txt 40 && ./verify word.txt
Runs depend on the speed of the machine and on the other processes sharing `out`, so a seed does not repeat exactly.
