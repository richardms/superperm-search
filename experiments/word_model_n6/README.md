# Does a model help search in the token form? A test at six symbols

The test behind the last part of [docs/token_encoding.md](../../docs/token_encoding.md), first run on 6 December 2026.

The published list of the shortest strings on six symbols has 45,116 strings of 872 letters
(`data/known/n6_minimal_872_all45116.txt.xz`). The models learn from at most 5,000 of them. Then they build strings of
872, and what counts is how many come out that were not among the 5,000. Every string is checked and looked up in the
list. A string of 872 may have 147 tokens below 5.

## Result

| What is chosen | Method | Outcome |
|---|---|---|
| Words, left to right | no model, going back at dead ends, 5,000 steps | 169 of 720 permutations (median), none complete |
| Words, left to right | n-gram or transformer on the words so far | about 500 to 520, none complete |
| Words, left to right | network that sees what is left | 580, best 646, none complete |
| Words, with a second network for dead ends | trained on 625,000 proved dead ends | separates them perfectly, the search still stalls (473) |
| Loops hung into a growing string | at random, by a rule, or by a network | 0 of 2,000 complete, 3 to 5 loops short of the 25 |
| Loops as a set, pieces may join later | at random | 0 of 2,000 complete |
| Loops as a set | rule: the piece with the fewest choices first | 0.5% of the attempts complete |
| Loops as a set | network trained on 1,500 strings | 5% to 7% of the attempts complete |

- On the most common skeleton (147 letters, 23,000 of the strings have it), 5,000 attempts of the last network give
  about 310 different strings, about 280 of them outside the training set.
- The rule on all 963 skeletons of the training strings, 1,000 attempts each, gives 3,577 different strings, 2,943 of
  them outside the training set, and completes 943 skeletons.
- No string outside the published list came out.
- Each of the 45,076 strings without a repeated permutation is a skeleton with loops hung in. In tokens such a loop is
  the fixed phrase `4 55555 5` four times and then a `4`, put between a permutation and its rotation. There are 4,487
  skeletons.

## Running it

Run the scripts from this folder. They need PyTorch, except i1 to i3, i5, m1, m2 and w2. Files that one script writes
for another go to `out/`. `i1.py` comes first for all scripts beginning with i, and `w5.py train` for w6, w7, v1 and v2.

| Script | What it does |
|---|---|
| `i1.py` | splits all strings into skeleton and loops (3 minutes on four cores) |
| `i2.py 2000`, `i3.py mc 5 5000 1`, `i4.py train 1000`, then `i4.py model 500 1 0.5` | loops hung into a growing string: at random, going back at dead ends, with a network |
| `i5.py random 500 1`, `i5.py constrained 500 1` | loops as a set, at random or by the rule; 500 attempts on each of four cores, 1 skeleton |
| `i6.py train 1500`, then `i6.py model 1250 1 0.5` | loops as a set with a network; the last number says how freely it samples |
| `w2.py`, `w4.py` | words with n-gram models and a transformer, which `w3_train.py` trains |
| `w5.py`, `w6.py`, `w7.py` | words with the network that sees what is left: single runs, going back at dead ends, beam |
| `v1.py`, `v2.py` | the network for dead ends, and the search that uses it |
| `m1.py`, `m2.py` | words and loops together, left to right |
