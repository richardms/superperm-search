# Starting plans at n = 11 (issue 349), work in progress

Goal: a string on 11 symbols shorter than 43,929,494 letters (W-0439, Andrei Teodorescu, 26 December 2026). **Not reached.**

Model as in [`../n10_swaps`](../n10_swaps/README.md) with nine letters and 40,320 loops: length = 43,908,488 + Q + J.

- `ex.cpp` checks a word (all 39,916,800 permutations) and reads its plan. W-0394: Q 21,002, 10 pieces. W-0435: Q 21,001, 10 pieces.
- `base11.py` takes the majority over the symmetries. Under W-0394 lies a plan with 168 symmetries (240 orbits of loops), Q 20,832, 376 walks (`data/base_w0394.sel.xz`);
  under W-0439 another with the same Q and 504 walks. W-0394 is its plan plus about 350 free four-loop exchanges and five paid joins (four of 18, one of 98).
- With h symmetries Q moves in steps of h, so one step less at h = 168 would beat the record. That is the main search:
  `cyc.cpp` lists closed walks of loop orbits (blocks), `price.cpp` lists only those that can help by LP prices, `cg.py`, `split11.py`, `dive.py` and `blns.py` look for exact covers.
- Traps: circles of eight full rows cost about 11 letters each to join, not 7. Joins that break a walk into fragments look cheap (116 letters for everything) and are not.
