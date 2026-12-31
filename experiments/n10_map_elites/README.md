# MAP-Elites and better starting plans at n = 10 (issues 345 and 342)

Goal: a string on 10 symbols shorter than 4,034,842 letters. **Not reached.** The model (rows, cost Q, pieces T) is explained in
[`../n10_swaps`](../n10_swaps/README.md). With the cheapest possible joining the length is 4,032,007 + Q + T - 1, so the record is Q + T = 2,836
and a new one needs 2,835.

## MAP-Elites (`me.cpp`)
The archive keeps the cheapest plan for each number of pieces, each number of untouched short walks and each number of rows shorter than 6.
Moves: small swaps; round trips that join up to 120 walks, found afresh on the plan as it is; and connected parts of the difference to another
plan of the archive, under a random relabelling. The piece count is compared with a full count every 1,024 evaluations.

An untouched 7-row walk gives 7 pieces and a loop without a row gives 1. These cost about 1.4 letters each to join instead of 1 (taken from
Halfar's published plan: Q 2,352, 350 pieces, J 495), so the score adds 0.435 for each. A first run without this looked like a record and was not.

| start | time | best score |
|---|---|---|
| the record's bare symmetric plan (Q 2,688), and two other plans of the same cost | 25 min, 3 cores, 29.9 million plans counted | 2,837 (Q 2,824, 13 pieces) |
| the same archive with the three latest record plans added | 3 min, 2 cores | 2,836, the record's own level |
| Halfar's plan and a tiled plan of the same cost | 25 min, 1 core, 16.2 million | about 2,848, where it started |
| all good starting plans together (1,680, 2,016, 2,352, 2,688) | 4 min, 4 cores | 2,837, from the record's bare plan; plans grown from the 1,680 and 2,016 starts stay above 3,000 |
| the empty plan | 105 s, 4 cores | 6,672 |

What this says: the control gets within one letter of the record without being shown it, but not to the record. The older search with a hand-made
list of joins (`../n10_swaps/units.cpp`) does reach 2,836. From nothing MAP-Elites gets nowhere in this time: it needs a good starting plan.

## Starting plans
- `plan2.cpp`, `exact.py`: symmetric plans that also keep the forwards-backwards symmetry. With the record's group and no walk shorter than 30 rows,
  `exact.py` finds a plan with Q 2,688 and 52 walks from nothing in 90 seconds. It has the walk lengths of the record's plan but is a different plan,
  and the same joining run ends at 2,929 instead of 2,836. Starting from the record's plan with less symmetry or more row lengths: nothing cheaper in
  110 seconds a case. Other groups (orders 18 and up, not all of them, 40 to 75 seconds each): nothing near 2,688. Time limits, not proofs.
- `tiles.cpp`, `cols.cpp`, `cover.py`: all closed walks of rows 6 and 8 made of a repeated unit of up to 28 rows with a cost per row of at most 0.6
  (7,597 kinds, `data/closed_walks.txt.xz`), then exact tilings of the 5,040 loops, for groups of order 20 and up. Best: Q 1,680 with 192 walks and
  Q 2,352 with 96 walks. 14 of the 60 groups ran out of time without a tiling.
- `dfs3.cpp`, `iter.py`: round trips on a plan with more than 64 walks. The older `dfs2.cpp` marked walks in 64 bits and was wrong there, so the 2,968
  reported earlier for the 1,680 plan was too high: it reaches Q 2,194 with 659 pieces (Q + T = 2,853). It then stalls, and 88 short walks are left.

## Run it
    g++ -std=c++17 -O3 -march=native -w -o me me.cpp ; xz -dk data/small_swaps.txt.xz ; mkdir out
    ./me data/small_swaps.txt data/relabellings.txt out 0 40 100 data/start_record_base.sel      # id 0, seed 40, 100 seconds
    python3 chk.py 10 out/best_0.sel
