# A loop map predicted in one pass, with the exact solver as assembler

A test of one lesson from AlphaFold ([issue #55](https://github.com/richardms/superperm-search/issues/55)): predict the whole shape in one pass and let a separate exact stage build it, instead of choosing one step at a time. Run on 23 December 2026 in the cloud container, CPU only.

For a given kernel, a network predicts which 2-cycles are pure loops and which 1-cycle each hangs from. The exact solver (`superperm.forest`) then tries loops in the map's order. The solver stays exact, so a wrong map costs time and never a wrong answer.

## Result in short

- **At n=6 the map does not pay.** On held-out working kernels it cuts the solver's steps by about a third, but the network takes longer than the whole solve: 6.4 ms in all against 2.8 ms.
- **At n=7 the map cuts steps a great deal inside the known 5,905 family.** A map trained only at n=6 cut the median from 10,707 steps to 326 with four passes. A map that also saw the 5,905 training kernels cut it to 95 with one pass and took 23 ms in all against 40 ms.
- **Outside that family it did nothing.** Egan's 5,906 kernels and the 5,907 kernel stayed undecided with every order. On 243 n=7 retries, all orders gave the same 121 dead and 122 undecided results. None yielded a working kernel.
- **For kernels with rows cut out (part 2) a one-pass map is no better than the habit table**, and at the same beam it loses clearly to the step-by-step network. In equal time a wide beam with either cheap score beats that network at n=6.
- **The map has to be nearly perfect to help.** Given the true loops alone, the n=6 solver took a median 14.5 steps per loop. Given their attachment classes too, it took one step per loop in the test. With a quarter of that set hidden it already takes 5 times the steps needed at n=6, and with half hidden 21 times.

## The solver as it is

`settle` with its random order, three seeds per kernel, at most 403,003 steps:

| Kernels | Number | Loops needed (median) | Steps (median) | Time (median) |
|---|---:|---:|---:|---:|
| n=6 `test`, working | 300 | 20 | 961 | 3.7 ms |
| n=6 `test`, dead | 300 | | 0 | 0.6 ms |
| n=7 5,905 family (`train`), working | 56 | 64 | 21,488 | 50 ms |
| n=7 5,905 family (`val_ends`), working | 36 | 65 | 32,667 | 80 ms |
| n=7 Egan 5,906 and the 5,907 kernel (`test`) | 8 | 120 | undecided | 1.5 s |

One step places one loop. A perfect order needs as many steps as loops, so the solver takes about 50 times too many steps at n=6 and several hundred times too many at n=7. The proof that a kernel is dead does not depend on the order.

## What a perfect map must say

A kernel often has several loop sets. Of 25 working n=6 kernels, 12 gave one set in 300 solver runs with different orders, and the others 2 to 56 sets with few loops in common.

Steps per loop needed on 300 held-out working n=6 kernels, when the order is taken from a true set (1 is perfect):

| Order | Median | Mean |
|---|---:|---:|
| random | 50 | 121 |
| the true loops, without the 1-cycle they hang from | 14.5 | 68 |
| the true loops, each with the 1-cycle it hangs from | 1.0 | 1.0 |
| the same with 10% of the loops hidden | 1.0 | 17 |
| the same with 25% hidden | 5.1 | 41 |
| the same with 50% hidden | 21 | 71 |

- **Which 2-cycles are loops is not enough.** The solver also chooses the 1-cycle a loop hangs from, and a wrong choice fails only much later. The first network predicted loops alone; its ceiling was this factor of 3, so it was replaced.
- The same holds at n=7 (`val_ends`): 1.0 with the full set, median 3.6 and mean 101 with 25% hidden.

## The network

216,833 weights. It passes messages between 1-cycles and the 2-cycles that hold them, five rounds, so relabelled kernels are the same input and nothing depends on n. Its output is a score for every pair of a 2-cycle and one of its 1-cycles: "this is a loop hanging here".

- **Training.** 10,439 working n=6 training kernels with 50,646 loop sets (several per kernel, from the solver with different orders, plus stored sets). Half the examples give part of one set as input and ask for the rest. The other half give nothing and offer up to four known sets; the loss counts the nearest, so a kernel with several answers does not teach their average. 12 passes over the data, 22 minutes on two CPU cores.
- **Two networks, one seed each.** `loop_map_n6.pt` saw n=6 only. `loop_map_n67.pt` also saw the 56 n=7 training kernels (the 5,905 family and the 5,908 kernel).
- **Refining.** With several passes, the most confident loops are fixed after each pass and the rest is predicted again.
- **Held out.** The `test` families of [route_training_set.md](route_training_set.md), which share no long stretch with a training kernel.

Against known loop sets of held-out n=6 kernels the one-pass map reaches AUC 0.77, and a third of its top choices are right. On training kernels it is no better (AUC 0.79), so the network is not memorising; it cannot work out the answer.

## Solver steps and time

Three seeds per kernel and order, at most 403,003 steps. Times are on one CPU core. "Total" adds the network's time to the solver's. The simple orders:

- **random** ranks all choices (a loop and the 1-cycle it hangs from) once at random, and every 1-cycle tries its choices in that order. The maps are compared with it, because a map is also one ranking for all.
- **settle** is the standard solver's own order: each 1-cycle shuffles its choices separately. At n=7 it takes three times the steps of one common ranking.
- **attached** tries loops that touch the kernel first.

**n=6, 300 held-out working kernels (median 21 loops)**

| Order | Steps, median | Steps, mean | Solver ms | Map ms | Total ms |
|---|---:|---:|---:|---:|---:|
| random | 962 | 2,528 | 2.79 | | 2.79 |
| settle | 910 | 2,169 | 2.62 | | 2.62 |
| attached | 921 | 2,062 | 2.31 | 0.01 | 2.32 |
| n=6 map, 1 pass | 722 | 1,668 | 2.07 | 4.28 | 6.35 |
| n=6 map, 4 passes | 568 | 1,550 | 1.94 | 14.6 | 16.6 |
| n=6+7 map, 1 pass | 695 | 1,633 | 2.04 | 3.68 | 5.72 |

On 300 held-out dead n=6 kernels every order takes 385 to 387 steps on average, and the map adds its 4 ms to a 0.7 ms proof.

**n=7, 36 held-out working kernels of the 5,905 family (`val_ends`, median 65 loops)**

| Order | Steps, median | Steps, mean | Solver ms | Map ms | Total ms |
|---|---:|---:|---:|---:|---:|
| random | 10,707 | 28,524 | 40.2 | | 40.2 |
| settle | 32,667 | 40,810 | 57.8 | | 57.8 |
| attached | 10,708 | 28,526 | 40.1 | 0.04 | 40.2 |
| n=6 map, 1 pass | 2,100 | 28,834 | 39.5 | 19.4 | 58.9 |
| n=6 map, 2 passes | 350 | 5,959 | 9.7 | 36.0 | 45.7 |
| n=6 map, 4 passes | 326 | 415 | 2.3 | 69.2 | 71.5 |
| n=6 map, 8 passes | 372 | 11,092 | 15.3 | 137 | 152 |
| n=6+7 map, 1 pass | 95 | 2,449 | 5.1 | 18.2 | 23.4 |
| n=6+7 map, 4 passes | 3,501 | 6,757 | 10.6 | 69.1 | 79.7 |

- **The n=6 map carries over to n=7.** It never saw an n=7 kernel. With four passes it needed fewer steps than the random order on all 36 kernels, and the solver's own time fell 18 times. The network's 69 ms uses up the gain. Two passes gave the lowest mean total for the n=6 map, 45.7 ms against 40.2 ms for the random order, so in time it does not pay.
- **Refining matters there, but it is not steady.** One pass leaves the mean unchanged, four passes minimise solver steps, and eight are worse again. The comparison covers four settings tried on the same sample.
- **The n=6+7 map with one pass is 1.7 times faster in total than the random order**, and 2.5 times faster than the standard solver. 28% of its runs took no wrong turn. These kernels share their middle with its training kernels, so this shows a learned family, not a new one. More passes make it worse.
- **Measured twice.** These tables are from 26 December. The first run, on 23 December on another machine, gave the same steps apart from the ring check below, but its network was quicker: 12.9 ms a pass at n=7 instead of 18.2 ms. There the n=6+7 map was 2.4 times faster than the random order instead of 1.7 times, and the n=6 map with two passes was a little faster (35.5 ms against 43.8 ms). So the steps can be compared between machines, the times cannot.
- **The ring check.** A map of several passes fixes its most confident loops. In the first version it could fix loops that hang from each other in a ring, which no string allows. That happened in 7 of 1,800 maps at n=6 and in 2 of 216 at n=7. The exact solver refuses such a ring, so no verdict was wrong. The map now refuses it too, and the mean steps changed by 0.1% (n=6, four passes) and 2.4% (n=7, eight passes). The runs below that use a map of several passes (the 8 kernels, the 122 undecided ones, n=8) were repeated with the check and gave the same results.

**n=7, the 8 kernels of another family (`test`: Egan's seven 5,906 kernels and the 5,907 kernel, 116 to 124 loops)**

Every order, with or without a map, stops undecided at 403,003 steps on all 8 kernels and all seeds.

**n=7, the 243 score-15 kernels that the steering searches of [route_net.md](route_net.md) left undecided at 403,003 steps**

Tried again with at most 2,103,003 steps and four orders (random, the n=6+7 map with 1 and 2 passes, the n=6 map with 4 passes). Every order gives the same verdicts: 121 proved dead, 122 still undecided, none working. The map found no loop set that the random order missed.

## Part 2: the same idea for a kernel with rows cut out

Here the map has more to decide: for a route with a gap, one pass predicts which 1-cycles the missing rows visit and which 2-cycles hold a missing row. A beam search then fills the gap by looking those numbers up, with no network call per row. The gaps, legal moves and referee are those of [route_net.md](route_net.md), so the step-by-step network of that note (`n6_s0.pt`) is the direct comparison. The gap map has 216,898 weights and was trained on the 37,305 n=6 training gaps for 19 minutes on four CPU cores, one run.

Share of gaps where one of the first ten fills works, and search time per gap on one CPU core (referee not counted). The gaps have 4 to 15 rows, in the last column 4 to 31.

**Both sides fixed**

| Method | Beam | n=6 held-out (158) | n=7 5,905 family (48) | n=7 5,906 and 5,907 family (72) |
|---|---:|---:|---:|---:|
| random | 32 | 9%, 3 ms | 35%, 3 ms | 22%, 5 ms |
| habit table | 32 | 30%, 4 ms | 69%, 4 ms | 47%, 8 ms |
| gap map, one pass | 32 | 22%, 9 ms | 62%, 16 ms | 38%, 22 ms |
| step-by-step network | 32 | 54%, 100 ms | 92%, 1.2 s | 61%, 3.2 s |
| random | 1,024 | 61%, 80 ms | 71%, 78 ms | 50%, 0.2 s |
| habit table | 1,024 | 75%, 104 ms | 88%, 147 ms | 67%, 0.4 s |
| gap map, one pass | 1,024 | 77%, 94 ms | 85%, 98 ms | 54%, 0.3 s |
| gap map plus habit | 1,024 | 79%, 124 ms | 94%, 131 ms | 57%, 0.5 s |

**Open end**

| Method | Beam | n=6 held-out (240) | n=7 5,905 family (25) | n=7 5,906 and 5,907 family (57) |
|---|---:|---:|---:|---:|
| habit table | 32 | 98%, 5 ms | 36%, 5 ms | 42%, 8 ms |
| gap map, one pass | 32 | 97%, 10 ms | 40%, 17 ms | 30%, 23 ms |
| step-by-step network | 32 | 98%, 141 ms | 84%, 1.8 s | 60%, 3.1 s |
| habit table | 1,024 | 98%, 158 ms | 36%, 226 ms | 53%, 0.5 s |
| gap map, one pass | 1,024 | 98%, 134 ms | 64%, 217 ms | 47%, 0.4 s |

- **At the same beam the one-pass map loses clearly to the step-by-step network**, and it is no better than the habit table. A gap usually has several working fills, and one pass can only give their average. The step-by-step network sees each row already chosen, which is exactly what the map lacks.
- **In equal time the picture turns, but not because of the map.** A beam of 1,024 with any cheap score costs about what the step-by-step network costs at n=6 and a tenth of it at n=7. At n=6 it then finds a working fill for 75% to 79% of the fixed gaps against 54%. The habit table does this as well as the map: the map alone wins 11 gaps that habit loses and loses 9 that habit wins.
- **The map helps inside the 5,905 family and hurts outside it.** With the habit table it reaches 94% there, level with the step-by-step network at a ninth of the time, and 64% against 36% on open ends. On the 5,906 and 5,907 family it is below the habit table in every line.
- In the last column many fills stay undecided at 300,000 solver steps (up to 350 for one method). They count as failures.

So the lesson "predict the whole shape in one pass" fails twice here, for the same reason: there are many right answers and a near miss is worth little. What carried over from AlphaFold is smaller: refining passes helped the loop map at n=7, and a map trained at n=6 says something useful about n=7 kernels of the family we know.

## A short trial at n=8

A further question of 23 December: does the map get anywhere near a good n=8 string? The n=8 record is 46,173 and is not built from a kernel and loops; the best string of the kernel kind has 46,204 letters. The loop maps run at n=8 unchanged, so the trial is the same as above: one kernel (a single row of six 1-cycles, 839 loops needed, a finished string would have 46,205 letters), the exact solver with 3 million steps, and the map as its order. `n8_trial.py` also records the most loops the solver ever had in place.

| Order | Map time | Solver time | Most loops in place, of 839 | Finished |
|---|---:|---:|---:|---|
| random | | 40 s | 363 | no |
| n=6 map, 1 pass | 0.3 s | 36 s | 384 | no |
| n=6 map, 4 passes | 0.8 s | 37 s | 372 | no |
| n=6 map, 16 passes | 2.7 s | 35 s | 396 | no |
| n=6+7 map, 1 pass | 0.2 s | 38 s | 362 | no |
| n=6+7 map, 4 passes | 0.7 s | 35 s | 364 | no |
| n=6+7 map, 16 passes | 3.0 s | 37 s | 362 | no |

- **No string was produced.** Every run stops with fewer than half the loops in place, and the map is within a few percent of the random order. This matches the n=7 result outside the known family, and the finding of [issue #54](https://github.com/richardms/superperm-search/issues/54) that `settle` stalls at n=8.
- Even a finished run would give 46,205 letters, 32 above the record, because the record is not of this kind.
- One kernel, one seed. Longer kernels were not tried: the route notation here does not lay out multi-row n=8 kernels properly (rows of 7 are not accepted).

## What this says about the lesson (part 1)

1. **The picture of a fold fits less well than hoped.** A protein has one fold, and near misses are still useful. A kernel has from one to tens of thousands of loop sets, and a map that is 75% right is of little use to an exact solver. Choosing loops is a puzzle of exact fit, closer to a jigsaw than to a shape.
2. **One pass over the whole kernel does carry information across n.** That is new here: the earlier rankers and walkers did not transfer from n=6 to n=7 as search guides.
3. **It only speeds up kernels that work**, and so far only inside the family we already have. Searches spend nearly all their time on dead kernels, where the order cannot help.
4. **Counting the network's time changes the verdict**, as it did for the route network. On a GPU with many kernels in one batch the map's cost per kernel would fall a great deal. That was not measured.

## Limits

- One training run per network. The n=7 tables rest on 36 kernels of one family and 8 of another.
- The network is small and trained for 22 minutes. A larger one may do better. Training kernels score no better than held-out ones, which points at the method more than at the amount of data.
- The map was not tried inside a search for new kernels.
- Part 2 has one training run, and its n=7 columns rest on 25 to 72 gaps drawn from few routes, so differences of a few points there are not established.

## Files

`experiments/fold_map/`: `common.py` (kernel as arrays, `solve` with a chosen order, `hangs`), `net.py` (`MapNet`, `loop_map`), `make_solutions.py`, `train.py`, `evaluate.py`, `table.py`, `diagnose.py` (map accuracy and the oracle orders), `undecided.py`; for part 2 `gapmap.py` (`GapNet`, the lookup score), `train_gap.py`, `eval_gap.py`, `table_gap.py`; `n8_trial.py`. Weights: `data/fold_map/loop_map_n6.pt`, `loop_map_n67.pt` and `gap_map_n6.pt`. Needs torch and numba.

```sh
cd experiments/fold_map
python make_solutions.py SOLS.jsonl 8 300 4
python train.py OUT.pt SOLS.jsonl 12 0 2 6            # last argument 67 adds the n=7 training kernels
python evaluate.py OUT.jsonl 6 test works 300 300000 ../../data/fold_map/loop_map_n6.pt
python table.py OUT.jsonl
# The default SOLS.jsonl contains only train and val. Export held-out sets separately.
python make_solutions.py TEST.jsonl 8 300 4 test
python diagnose.py TEST.jsonl 6 test 300 ../../data/fold_map/loop_map_n6.pt
python train_gap.py OUT.pt 8 0 4
BEAM=1024 python eval_gap.py OUT.jsonl 6 test 120 3,4 ../../data/route_net/n6_s0.pt ../../data/fold_map/gap_map_n6.pt
python table_gap.py OUT.jsonl
```
