# Works or dead at n=7, outside the record's family

Issue [#158](https://github.com/richardms/superperm-search/issues/158), 26 December 2026. It continues [the first route network](route_net.md), which told the 91 working main paths of 5,905 from dead ones but had only that one family to be tested on. The strings found since give working main paths of other kinds.

## In short

- **The network trained at n=6 only carries over in part.** On 5,907 main paths with a four-letter join in the middle it ranks working above dead ones clearly better than chance (AUC 0.83 to 0.90) and a little better than the best simple count (0.73 to 0.82). With other middles it is near chance in one training run and weak in the other (0.53 to 0.62), on only 13 working main paths. There the gain is **not established**.
- **Retraining on the new main paths did not help overall.** With one family kept out at a time, the retrained network is worse on the kept-out four-letter middles, on 5,906 and on 5,905. It is better on two small groups, middles of the kind `666` (7 working main paths) and closed chains of 5,908 (10), and hardly different on the rest.
- **More strings are not what is missing.** For 5,906 and 5,907 the gathered corpus holds only 100 different working main paths outside the record's family (84 in the list used here and 16 more), and 40 of the 59 of 5,907 that could be compared fairly are of one kind.

## 1 The working main paths

`data/works_or_dead/working_main_paths.jsonl` (made by `collect.py` from the data of `claude/mixed-finish`, 760a66f) lists the stored main paths whose finish by whole loops was confirmed again. It leaves out the annealer's strings and the symmetric chains, which section 4 adds. Main paths with the same 1-cycles, up to renaming and reversal, are one line.

| String | Different main paths | Rows |
|---|---:|---|
| 5,905 | 21 | 62 to 74 |
| 5,906, of the record's kind | 48 | 68 to 76 |
| 5,906, other | 12 | 18 to 30 |
| 5,907 | 72 | 5 to 23 |

Three more give 5,908, 5,912 and one with 12 for its value. The 91 main paths of 5,905 are 21 here because many are spellings of the same set.

## 2 The dead ones to compare with

Main paths of 5 to 23 rows can hardly ever be proved to have no finish: `settle` with 100,000 steps decided 72 of 1,200, nearly all at step 0, where the fast test already refuses them. So the label here is a narrower one that is exact: **is there a finish in mirror pairs of loops with two symbols barred** ([mirror finish](mirror_finish.md))? "Dead" means that every pair of symbols that can be barred was searched to the end. Such a main path may still have a finish of another kind. Main paths with an undecided pair (800) are left out.

That gives 68 working and 4,761 dead main paths of 5,907, all their own mirror image. The kind of middle alone tells much: 51 of the 68 working ones have a four-letter join in the middle, and only 188 of the 4,761 dead ones. So every AUC below counts only pairs with the same number of rows, the same number of symbol pairs to bar and the same three middle rows. 59 working main paths have such a partner.

## 3 Results

AUC: 0.5 is chance, 1 is perfect. "Families" are different middles of five rows. "Best count" is the better of two simple counts: the least number of usable loops for a 1-cycle still to be covered, and how many 1-cycles have two or fewer. Picking the better one per line favours the counts.

| Kept-out family | Working (families) / dead | Best count | n=6 only, seeds 0 / 1 | Retrained without it, seeds 0 / 1 |
|---|---:|---:|---:|---:|
| 5,907, middle `66[4321]66` | 40 (3) / 38 | 0.82 | 0.89 / 0.90 | 0.79 / 0.83 |
| 5,907, other four-letter middles | 6 (3) / 45 | 0.73 | 0.85 / 0.83 | 0.78 / 0.81 |
| 5,907, middle `666` | 7 (3) / 1,411 | 0.54 | 0.62 / 0.53 | 0.76 / 0.65 |
| 5,907, other middles | 6 (3) / 947 | 0.61 | 0.62 / 0.54 | 0.63 / 0.59 |
| 5,906, 18 to 30 rows, mirror-symmetric | 8 / 532 | 0.79 | 0.71 / 0.88 | 0.63 / 0.74 |
| 5,905, against 3,000 that pass the fast test | 91 / 3,000 | 0.78 | 0.96 / 0.91 | 0.93 / 0.71 |

- For the last two lines the network was retrained on all of the 5,907 main paths. The 5,906 line compares equal row counts and dead means dead with none, one and two symbols barred. The 5,905 line is not split by row count (62 to 74 rows, a sample of the dead ones).
- A plain model on row lengths, joins and counts, trained the same way, gives 0.34 to 0.70: what makes one family work does not carry over at that level.
- Retraining: from the n=6 weights, 250 steps of 48 main paths, final weights, one recipe, no tuning. The networks fit what they are trained on (loss 0.06 to 0.17). Another recipe might do better; these numbers give no reason to expect it.
- Few working main paths and related ones: differences of 0.1 on 6 to 8 working main paths mean little.

## 4 The gathered corpus

The corpus of pull request #167 (6,278 strings, main paths read off the strings) holds all 156 main paths of section 1 and 298 more:

| String | More main paths | What they are |
|---|---:|---|
| 5,906 and 5,907 | 18 | each shares at least 89% of its 1-cycles with one of the 156: small changes, no new kind |
| 5,908 | 46 | 25 small changes by the annealer, and 21 closed chains with a rotational symmetry, a new kind |
| 5,909 and 5,910 | 229 | 217 changes by the annealer of the known short main paths, 12 others |
| other values | 5 | values 2, 12 and 17 |

Two of the 18 are 5,907 main paths of the record's kind (71 and 73 rows, one walked 2-cycle of 122 away from a 5,905), so 16 lie outside the record's family. Codex found this (#173).

The 18 would only repeat families already tested, and longer strings from the annealer have no dead main paths to compare with. So the runs of section 3 were not repeated. The closed chains do have an exact label, whether a finish with the same symmetry exists ([symmetric chains](symmetric_chains.md)), and none of them was used in training. `chains.py` tests them (31 working, 137 dead):

| Closed chains compared | Working / dead | Best count | n=6 only, seeds 0 / 1 | Retrained on 5,907, seeds 0 / 1 |
|---|---:|---:|---:|---:|
| equal symmetry order, value and rows | 10 / 41 | 0.63 | 0.52 / 0.55 | 0.73 / 0.85 |
| equal symmetry order and value | 31 / 52 | 0.88 | 0.88 / 0.88 | 0.85 / 0.89 |

The second line only shows that longer chains are more often dead. In the first the retrained network does better, on 10 working chains.

## 5 What this says

The rule the network learned at n=6, where the lists are complete and working main paths are many and varied, was on the whole worth more at n=7 than training on the 5,907 main paths known so far. A useful next set would have many different working main paths, not more finishes of the same ones.

None of this was used in a search, and it gives no lead to 5,904.

## Files

`experiments/works_or_dead/`: `common.py` (labels, states, counts, families), `collect.py`, `zero_shot.py`, `retrain.py`, `report.py`, `up_to_5906.py`, `chains.py`. `data/works_or_dead/runs.jsonl.gz` holds every score of the ten runs. The retrained weights are not kept.

```sh
python experiments/works_or_dead/retrain.py data/route_net/n6_s0.pt 0 250 4 RUNS.jsonl 0 1 2 3 4
python experiments/works_or_dead/report.py RUNS.jsonl
python experiments/works_or_dead/up_to_5906.py data/route_net/n6_s0.pt RUNS.jsonl.f4s0.pt
```
