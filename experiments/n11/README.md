# Starting plans at n = 11 (issue 349), 31 December 2026

Goal: a string on 11 symbols shorter than 43,929,494 letters (W-0439, Andrei Teodorescu, 26 December 2026). **Not reached.**

Model as in [`../n10_swaps`](../n10_swaps/README.md) with nine letters and 40,320 loops: length = 43,908,488 + Q + J.

- `ex.cpp` checks a word (all 39,916,800 permutations) and reads its plan. W-0394: Q 21,002, 10 pieces. W-0435: Q 21,001, 10 pieces.
- `base11.py` takes the majority over the symmetries. Under W-0394 lies a plan with 168 symmetries (240 orbits of loops), Q 20,832, 376 walks (`data/base_w0394.sel.xz`);
  under W-0439 another with the same Q and 504 walks. W-0394 is its plan plus about 350 free four-loop exchanges and five paid joins (four of 18, one of 98).
- With h symmetries Q moves in steps of h, so one step less at h = 168 would beat the record. That was the main search:
  `cyc.cpp` lists closed walks of loop orbits (blocks), `price.cpp` lists only those that can help by LP prices, `cg.py`, `split11.py`, `dive.py` and `blns.py` look for exact covers.
- Traps: circles of eight full rows cost about 11 letters each to join, not 7. Joins that break a walk into fragments look cheap (116 letters for everything) and are not.

## What was searched (31 December, container with 4 cores)
Limit: Q + 9 letters for each piece (11 for a circle of full rows) at most 21,060. The record's plan has 21,066 on that scale.

- **60 groups of order 120 and more** (`data/g9.txt`), blocks of at most 18 orbits: 46 have no exact cover within the listed blocks (also limited by cost per orbit) (`data/run18.log`); one more (g1344_34) fell to column generation.
- **The other 13**, with more blocks of up to 36 orbits found by price (`grp.sh`): in five (g336_139, g192_253, g168_55, g120_71, g120_258) no plan exists **among the blocks found**.
  That is not a proof: the pricing hit its node limit on part of the starts, and only blocks near the best price were kept. Two more are mostly searched, nothing found: g240_248 98.3% and g120_164 96.2% of the search.
  Six were hardly touched (3% or less of the search): g192_72, g168_45, g168_43, g120_106, g120_252, g120_81.
- **The record's own group** (order 168): areas of up to about 200 of its 240 orbits were freed and covered again. Nothing cheaper. Under two smaller subgroups (order 24 and 21)
  only 5 areas of about 70 orbits were finished, so that says little. There the cost of blocks taken one at a time is higher than that of the plan (883 against 877.75, `chk_blns.py`),
  because pieces of different blocks merge. A cover that looks cheaper block by block must be scored as a whole.
- **Joins**: joins that stay valid when assembled cost about 9 letters for each walk they bring in. The record's own long join (98 letters, 25 walks) is better than any found here.
  200 other plans of the same cost and number of pieces join no better.
- **MAP-Elites** (`me11.cpp`), one to one and a half minutes: 21,211 from the symmetric plan, no gain from the plan of W-0435. A run of 29 minutes on one core from the plans of W-0439, W-0435 and W-0394 together found nothing better than the plans it was given.

These are statements about blocks up to the given size and price, not about all plans.
