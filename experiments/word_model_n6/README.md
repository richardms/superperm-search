# n = 6 test: does a model help search in the token encoding? (6 Dec 2026)

Test bed: all 45,116 minimal n = 6 strings are known. Train on 5,000 of them, then try to build
872-letter strings and count how many optima outside the training set are found. Every string
produced is checked by the evaluator and against the complete list. Budget: 147 costly tokens.

Run from this folder with the repository root on PYTHONPATH. The scripts read the n = 6 list from
`/home/user/dl/halfar/words/n6/minimal-6-872.txt.xz`; the same file is
`data/known/n6_minimal_872_all45116.txt.xz`, so change the path at the top of each script.
Intermediate files go to `out/`. PyTorch (CPU) is needed for the learned models.

## Result

| Level of choice | Method | Outcome |
| --- | --- | --- |
| Words, left to right | no model, backtracking 5,000 steps | 169 of 720 permutations (median), none complete |
| Words, left to right | n-gram or transformer on the word history | about 500 to 520, none complete |
| Words, left to right | policy that sees the board (look-ahead features) | 580, best 646, none complete |
| Words + completability score | classifier on 625,000 proven dead ends | separates perfectly, search still stalls (473) |
| Detours inserted into a growing string | random, hand rule or learned scorer | 0 of 2,000 complete, 3 to 5 detours short of 25 |
| Unordered set of 2-cycles, fragments may join later | random choice | 0 of 2,000 complete |
| Unordered set of 2-cycles | most-constrained hand rule | 0.5% of attempts complete |
| Unordered set of 2-cycles | learned scorer (imitation, 1,500 optima) | 5.0% to 7.5% of attempts complete |

On the commonest skeleton (147 letters, carries 23,000 optima), 5,000 attempts of the learned
scorer gave 320 distinct optima, 285 of them outside the training set. The hand rule over all 963
training skeletons, 1,000 attempts each, gave 3,577 distinct optima, 2,943 outside the training
set, completing 943 skeletons. No string outside the known list ever appeared, as expected.

Structure found on the way: every one of the 45,076 optima without a repeated permutation is a
skeleton plus detours, where a detour is the fixed token phrase `4 55555 5` x 4 then `4`
(written for n = 6) inserted between a permutation and its rotation. There are 4,487 skeletons.

## Scripts

| File | What it does |
| --- | --- |
| w2, w4 | word-level search with n-gram and transformer models (w3_train trains the transformer) |
| w5, w6, w7 | state-aware word policy: training and sampling, backtracking, beam |
| v1, v2 | completability classifier and search pruned by it |
| m1, m2 | three-level grammar (promised detours): parse check and left-to-right search |
| i1 | split all optima into skeleton + detours |
| i2, i3, i4 | insertion into a growing string: random, backtracking, learned |
| i5 | unordered set of 2-cycles with random or most-constrained choice |
| i6 | learned scorer for the unordered set |
