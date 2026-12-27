# Strings as next-letter tokens

A way to write a string without naming its symbols, what the known strings look like in it, and a test at six
symbols: does a model that learned from known strings help to build new ones? Done on 6 December 2026. The
numbers below come from a second run of the scripts on 26 December.

## Result in short

- **A string is its first letter and one token for every later letter.** The token says how many different other
  letters were used since this letter was last used, from 1 to 6 on seven symbols. All 5,040 renamings of a string
  have the same tokens.
- **The length is a count of tokens.** Every permutation ends on a six, and five more sixes come before the first one
  is complete. So a string has at least 5,045 sixes, and only the other letters are waste. A 5,905 has 859 wasted
  letters, a 5,904 would have 858.
- **The known strings look random letter by letter and are far from random as a whole.** The tokens of a 5,905
  compress to 188 bytes, those of a random string of that length to 2,390.
- **At six symbols, building a string from left to right failed with every model.** No attempt completed a string of
  872 letters. Choosing an unordered set of loops works: a simple rule completes 0.5% of its attempts, and a small
  network that learned from 1,500 strings completes about 7%. What is chosen, and in which order, mattered more than
  the model.

No new string came out of this. The later networks of this repository ([route_net.md](route_net.md)) work on main
paths and loops, not on tokens.

## The encoding

`superperm/tokens.py` encodes and decodes. Token 6 is the letter unused for longest, token 1 the letter before the
previous one. A token of 0 would be the same letter twice in a row. On n symbols the tokens go from 1 to n - 1.

- A window of seven letters is a permutation exactly when its last six tokens are at least 1, 2, 3, 4, 5 and 6, in
  that order. So every permutation ends on a 6, and a step to the next permutation that costs one letter is a 6.
- The distance back to the same letter would not do as the token: once letters are wasted it can be more than 7 (it
  reaches 9 in all 83 of Egan's strings), while the token always has the same six values.
- `data/tokens/n7_known_tokens.tsv` holds the 314 different strings of 5,905 to 5,913 letters that were known here
  on 6 December, one per line. Strings found since then are not in it.

## The known strings as tokens

Average number of each token in a string:

| Strings | Number | 6 | 5 | 4 | 3 | 2 or 1 |
|---|---:|---:|---:|---:|---:|---:|
| 5,905, Teodorescu and Theo H. | 7 | 5,045.9 | 784.1 | 69.0 | 5 | 0 |
| 5,905, Halfar | 85 | 5,048.0 | 784.0 | 67.0 | 5 | 0 |
| 5,906, Egan | 83 | 5,045 | 841.7 | 18.3 | 0 | 0 |
| 5,906, derived from others | 134 | 5,045.5 | 840.6 | 19.0 | 0 | 0 |
| 5,907 | 1 | 5,045 | 839 | 19 | 3 | 0 |
| 5,908, Egan | 1 | 5,045 | 862 | 0 | 0 | 0 |
| 5,912, built from an 872 | 1 | 5,045 | 719 | 144 | 3 | 0 |
| 5,913, the old construction | 1 | 5,045 | 719 | 119 | 23 | 6 |

- **The 5,905 strings trade many cheap steps for a few deep ones.** Four of the 92 have exactly 5,045 sixes. They have
  57 fewer fives than Egan's strings, 51 more fours and five threes: one wasted letter less in all.
- **The other 88 have one to four sixes more.** Such a six either ends a permutation that was there before, or follows a
  single 4 and ends none. Either way it is a wasted letter. 72 of the 92 strings have a repeated permutation, one to
  three times, so a search that forbids repeats finds only 20 of them.

**Words.** Cut the tokens before every token below 6 that follows a six. A word is then some tokens below 6 and the
run of sixes after them. `5|7`, a five and seven sixes, is one full turn through a 1-cycle: seven new permutations for
one extra letter. A string of 5,905 has about 786 words, 587 of them `5|7`. Every string from 5,905 to 5,912 opens
its words with 5, 45 or 345 only, apart from a rare single 4.

**The words nest like brackets.** A word with fewer than seven sixes leaves its 1-cycle early, and a later word comes
back for the rest. In all these strings, and in a sample of 200 of the shortest strings on six symbols, a 1-cycle that
was left is finished before one that was left earlier is taken up again. Egan's strings leave about 120 of the 720
1-cycles and have up to 17 waiting at once. The 5,905 strings leave 66 and have up to 10 waiting. This is the main
path with its loops, seen from the tokens. [crossed_loops.md](crossed_loops.md) looks for strings that break the rule.

**Neighbours share nearly everything short.** Of the stretches of 40 tokens in one of Egan's strings, 99% also occur in
another one of them, and 78% occur in some string of 5,905. What differs is the order of the same pieces over long
distances.

## How much order there is

| | 5,905 (Halfar) | 5,906 (Egan) | 5,908 | random, no letter twice in a row | tokens of a 5,905 shuffled |
|---|---:|---:|---:|---:|---:|
| bits per letter | 2.806 | 2.807 | 2.807 | 2.807 | 2.807 |
| bits per letter, the one before known | 2.584 | 2.585 | 2.585 | 2.581 | 2.566 |
| letters compressed, bytes | 872 | 978 | 836 | 2,447 | 1,254 |
| bits per token | 0.66 | 0.62 | 0.60 | 2.58 | 0.66 |
| tokens compressed, bytes | 188 | 255 | 78 | 2,390 | 765 |

- **Single letters carry no signal.** All letters are equally common, and the letter before tells no more than in a
  random string.
- **The order of the tokens matters more than their mix.** Shuffled tokens need four times the space.
- **A predictor needs about 1,100 bits for a string it has not seen.** It counts which token follows the last k
  tokens. Trained on 60 of Egan's strings and tried on the other 23, it needs 3,665 bits with k = 0, 1,307 with k = 8
  and 1,124 with k = 48. A free choice of tokens is 15,264 bits. On six symbols it needs 184 of 2,022 bits.
- **It does not carry over between families.** Trained on the 5,906 strings and tried on Teodorescu's and Theo H.'s
  5,905 strings it needs at least 2,106 bits, and more with a longer memory.

**Remainders on division by 7.** Tokens below 6 usually stand 8 letters apart (70% of the gaps in Egan's strings, 76%
in Halfar's), so each word moves the pattern on by one place, and their positions are spread evenly over the seven
remainders. A letter equals the one seven places later 71% to 73% of the time. Six symbols behave in the same way with
6, so nothing here depends on 7 being prime. Constructions that calculate with the symbols modulo 7 were not tested.

## Does a model help? The test at six symbols

The published list of the shortest strings on six symbols has 45,116 strings of 872 letters. The models learned from
at most 5,000 of them and then had to build strings of 872. What counts is how many strings come out that they had not
seen. The table of all methods and the commands are in
[experiments/word_model_n6/README.md](../experiments/word_model_n6/README.md).

- **Left to right, word by word, nothing works.** With no model the search stops at 168 of the 720 permutations (median
  of 40 searches), with a table of which word follows which at 405 to 544, and with a network that also sees which
  permutations are left at 541 to 580. A small transformer with little training did worse than the table, 358 to 420.
  Taking a whole loop as one step gets to 612, and with ten times the steps to 619. The best of all these searches
  reached 686.
- **The strings have a level above the words.** Each of the 45,076 strings without a repeated permutation is a shorter
  string, its skeleton, with loops hung in, each walked from a permutation of the skeleton or of another loop and back.
  There are 4,487 skeletons. The most common one is the main path `5555`: 23,000 of the strings are this path with 25
  loops, each walked in one go. (The [census](structure_census.md) is less strict about loops and counts 42,288 strings
  with four rows of 5.)
- **Hanging the loops in one after another fails as well**, at random, by rule or with a model: 0 of 2,000 attempts,
  3 to 5 loops short of the 25.
- **Choosing the loops as a set works**, where pieces may form apart and join later. On the main path `5555` the rule
  "take the piece with the fewest choices left" completes 0.5% of its attempts, and a small network completes 5% to
  7%. In 5,000 attempts it gave about 310 different strings, nine in ten of them not seen in training. Every one is in
  the published list.

## Running it

```
python experiments/token_analysis/explore1.py     # tokens and words; 2 to 6 for the other tables above
```

`experiments/token_analysis/README.md` says which script gives what. The strings of five symbols and some smaller
groups of six are not stored here; the scripts add them when `SUPERPERM_COLLECTION` names a clone of
[the public collection](https://github.com/superpermutators/superperm). The tests are `tests/test_tokens.py`,
`tests/test_wordgen.py` and `tests/test_insertgen.py`.
