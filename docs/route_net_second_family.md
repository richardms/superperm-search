# Does the route network carry over to the second family of 5,905?

1 January 2027, [issue #360](https://github.com/richardms/superperm-search/issues/360). The [route network](route_net.md) was trained on six symbols only, and on seven symbols it had been tested on one family of working 5,905 main paths. A second family, found since ([issue #344](https://github.com/richardms/superperm-search/issues/344), from Julien Launay's [W-0500](https://superpermutations.com/w/W-0500)), makes an independent test possible. Nothing was retrained.

**Answer.** Yes, it carries over. At the same beam both training runs repair far more gaps than the habit table. **But it only pays on long gaps.** Up to 15 rows, the habit table with a wide beam does better in less time. From 16 to 31 rows the network repairs about 40% and the table 15% in equal time.

## Results

One of the first ten fills works, in % of gaps. The two figures for the network are its two training runs. Times are the mean search time per gap on one core.

| Gaps | Number | Habit, beam 32 | Network, beam 32 | Habit, wide beam |
|---|---:|---:|---:|---:|
| **Second family**, 4 to 15 rows | 200 | 68% (3 ms) | 88% / 84% (1.1 s) | 98% (beam 8,192, 0.7 s) |
| of these 4 to 7 rows, both sides fixed | 80 | 92% | 99% / 96% | 100% |
| of these 8 to 15 rows, both sides fixed | 80 | 38% | 72% / 69% | 96% |
| **Second family**, 16 to 31 rows | 80 | 2% (14 ms) | 39% / 40% (4.8 s) | 15% (beam 4,096, 5.1 s) |
| First family, 4 to 15 rows | 73 | 58% (4 ms) | 89% / 89% (1.3 s) | 78% (beam 8,192, 0.7 s) |
| First family, 16 to 31 rows | 40 | 0% (14 ms) | 22% / 38% (5.1 s) | 5% (beam 4,096, 5.5 s) |

- The line for the first family at 4 to 15 rows repeats the earlier test and gives the same 58% and 89%.
- Random rows repair 40% of the 200 gaps, because short gaps often have few legal fills.
- The long-gap line comes from a second draw. In the first draw (40 gaps) the network had 42% / 42% in 5 s and habit 40% with a beam of 8,192 in 11 s. That suggested the equal-time test, so 80 other gaps were drawn for it. Of these, 26 were repaired by the network alone and 7 by habit alone for run 0, 26 and 6 for run 1.
- The gain is not only on the pieces that both families share (rows joined by 321 and 4321). On the 75 long gaps with a 312, 132 or 213 among the joins cut out it is 35% / 36% against 13%.
- In the first family the network's whole lead over the wide beam at 4 to 15 rows comes from open ends of 8 to 15 rows (75% against 0% of 16 gaps). With both sides fixed the wide beam wins there too.

## Refilling long gaps for 5,904: no advantage, stopped

`refill.py` cut 16 to 31 rows out of random main paths of both families and asked for a value that would give 5,904 (with loops, or with whole 3-cycles and a loop with a hole where the value leaves room). Half of the gaps reached an end of the path. The network and the habit table (beam 4,096) got about the same time. One job in three asked for 5,905 as a control.

| 104 jobs at 5,904 | Network | Habit, beam 4,096 |
|---|---:|---:|
| search time | 522 s | 487 s |
| jobs with a main path that passes the first test | 10 | 21 |
| main paths that pass | 42 | 232 |
| of these checked exactly | 42 | 192 |
| finished as 5,904 | 0 | 0 |

- "Passes" means that not more 1-cycles are out of reach of every loop than 3-cycles and holes could take. All the main paths checked, 221 different ones, are dead.
- With both ends fixed, or in the first family, the network found no main path at all at a 5,904 value.
- The 50 control jobs gave 3 working fills by the network and 4 by habit, two of them the same. All are second readings of known 5,905 strings.
- So being good at restoring known rows did not help at values no known path has. The run was short (7 minutes on 4 cores), and it says nothing about whether a 5,904 exists.

## How it was done

- **Main paths.** All 21,990 strings read back to 250 main paths of value 23 with 90 to 97 rows, the number given in issue #344. Some strings have two readings of equal value. The stored list holds one of them, and `family.py`, which has since got a fixed rule for such ties, can give the other.
- **Gaps.** The 250 paths are close relatives. Two gaps count as one if the missing rows and three rows on each side are the same in either direction. Gaps were drawn from the different ones only.
- **Same conditions.** Legal moves, habit table, weights and ten checked fills are those of the earlier test.
- **The check.** These main paths need two whole 3-cycles and a loop with a hole beside the loops, so a check with loops only would call them dead. `finish.py` allows exactly these pieces. It finishes the 25 known main paths tried, and lists 20 finishes for each of ten of them, the known number. It decided every fill.
- **Nothing new came out.** The 195 working fills of the first run include 132 main paths that are not among the 250. All their 2,640 finishes, each walked in one way, give strings already in the list: one string can have two main paths when a join passes a permutation that is visited elsewhere. No fill can be finished as 5,904 with three whole 3-cycles and loops.

## Limits

- Repairing a known path is easier than finding one. The gap keeps its place, its number of rows and its value.
- Both families contain the brick `6666[4321]6666`, so the second is not wholly foreign. The gaps come from 250 related paths and are not independent, so the real uncertainty is larger than the counts suggest.
- Equal time depends on the code. Both searches are plain Python, and the network ran without a GPU. A compiled habit search would gain more than the network from compiling.
- Long gaps with 32 rows and more, and a wider beam for the network, were not tried.

## Files

`experiments/route_net_second/`: `family.py` (strings to main paths), `gaps.py`, `fill.py` (all methods), `finish.py` and `judge.py` (exact check), `table.py`, `known.py` (are the working fills new), `refill.py` and `refill_table.py` (the 5,904 run). `data/route_net_second/`: the 250 main paths (from W-0500 by Julien Launay, CC BY 4.0, and the strings made from it), and every gap with its fills, verdicts and times. Needs torch, numba and python-sat.

```sh
cd experiments/route_net_second
python family.py STRINGS.txt.xz paths.json
python gaps.py paths.json gaps.jsonl long.jsonl
python fill.py gaps.jsonl fills.jsonl 0 1
python judge.py fills.jsonl verdicts.json
python table.py fills.jsonl verdicts.json
```
