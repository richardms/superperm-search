# Does a model help search in the token form? A test at six symbols

The test behind the last part of [docs/token_encoding.md](../../docs/token_encoding.md), first run on 6 December 2026.

The published list of the shortest strings on six symbols has 45,116 strings of 872 letters
(`data/known/n6_minimal_872_all45116.txt.xz`). The models learn from at most 5,000 of them. Then they build strings of
872, and what counts is how many come out that were not among the 5,000. Every string is checked and looked up in the
list. A string of 872 may have 147 tokens below 5.

## Result

The numbers come from a second run on 26 December. A search for words goes back at dead ends and stops after 5,000
steps. Its outcome is the largest number of the 720 permutations that it reached: the median of 40 searches, and the
best one. "Strict" and "free" say how closely the search keeps to the model's first choice (0.5 and 1.0 on the command
line).

| What is chosen | Method | Outcome |
|---|---|---|
| Words, left to right | no model | 168, best 231, none complete |
| Words, left to right | table of which word follows the last 3, 7 or 11 words | free 405 to 432, strict 471 to 544, best 655, none complete |
| Words, left to right | transformer on the words so far | free 358, strict 420, best 520, none complete |
| Words, left to right | network that sees what is left | free 541, strict 580, best 630, none complete |
| Words, left to right | the same network, keeping the 200 best beginnings at each word | all are dead after 118 words |
| Words, with a second network for dead ends | trained on 624,000 proved dead ends | separates them perfectly, but the search does not get further: free 457, strict 495, best 541, none complete |
| Words and whole loops, left to right | at random | 269, best 424, none complete |
| Words and whole loops, left to right | by how often each choice occurs in known strings | free 517, strict 612, best 665, with ten times the steps 619 and 686, none complete |
| Loops hung into a growing string | at random, by a rule, or by a network | 0 of 2,000 complete, 3 to 5 loops short of the 25 |
| Loops as a set, pieces may join later | at random | 0 of 2,000 complete |
| Loops as a set | rule: the piece with the fewest choices first | 0.5% of the attempts complete |
| Loops as a set | network trained on 1,500 strings | 5% to 7% of the attempts complete |

- The transformer had six rounds of training. It then predicts strings it has not seen only as well as the table of the
  last 3 words: 200 bits a string, against 201 for that table and 143 for the table of the last 7. More rounds may do
  better.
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
| `w4.py dfs uniform,4-gram,8-gram,12-gram 40 5000 0.5`; `w2.py` is an earlier version | words with no model and with tables of word sequences |
| `w3_train.py 5000 6 n6_5k`, then `w4.py dfs transformer 40 5000 0.5` | words with a transformer. On four free cores the training takes 2.5 minutes and the 40 searches 3 |
| `w5.py train 1000`, then `w6.py policy 40 5000 0.5`, `w7.py 200 0 1` | words with the network that sees what is left: going back at dead ends, or the best 200 at each word |
| `v1.py`, then `v2.py 40 5000 0.5 0` | the network for dead ends, and the search that uses it |
| `m1.py`, then `m2.py uniform 40 5000 1` or `m2.py prior 40 5000 0.5` | words and whole loops together, left to right |
