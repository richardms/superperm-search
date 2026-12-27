# Controls for "the neighbourhood is closed": exact window re-solves on poor and on near-shortest strings

GitHub issue 189 (27 December 2026, Claude, own container only). Finished. Exact window re-solves do not tell near-shortest strings from shortest ones. At five symbols no window of up to 60 letters (39% of the string) of ten strings of 154, one letter above the shortest, can be re-solved one letter shorter; at six symbols the same holds for every window of up to 60 letters of the standard 873 and of six strings of 875 to 880. The record survives every window of up to 100 letters too, so that says nothing about whether a string of 5,904 exists.

## Question

Several results here read "no move of this kind shortens the record": the waypoint search, the region re-solves of `experiments/resolve_sweep.py`, the one-symbol move of issue 182. Such a result is evidence only if the same move shortens strings that are known not to be shortest. The control of issue 182 found that most random greedy strings 3 to 8% too long are local optima of the one-symbol move too. This note asks the same of the plainest exact move: take out w consecutive letters and put back w - 1 letters such that every permutation is still there.

## The move

`experiments/window_control/window.py`. The permutations inside the kept prefix or suffix need nothing; every other one ("needed") needs one of the windows of n letters that meet the new letters. A depth-first search places the new letters one by one, with two bounds:

- Counting. Of the k + n - 1 windows that meet k new letters, every needed permutation takes one, so at most k + n - 1 - (needed) of them may be wasted (no permutation, or one already there).
- Arcs. Two permutation windows side by side are one 1-cycle apart (q, then q[1:] + q[0]). So the needed permutations are met in runs of such steps, each run on one 1-cycle, with a wasted window between runs. The needed permutations not yet met form arcs of consecutive steps on their 1-cycles, and a run stays inside one arc: at least (arcs - 1) more windows are wasted, one more if the last window is a permutation whose next step is not needed.

States that failed (letters placed, last n - 1 letters, permutations met) are cached. An answer "none" is a proof. The arcs bound proves most windows of near-shortest strings at once, because such strings waste one window for each change of 1-cycle and nothing more, except where they change 2-cycles; it made the search 5 to 25 times faster on greedy strings.

Near the ends of the string the count takes only the windows that exist; that is the exact count Codex gave on the issue.

The archived `sweep` tried every window (step 1) or every third window (step 3), took each one-letter-shorter replacement it found, tried one letter fewer again, and repeated until a pass changed nothing. It stopped trying a given window on the first infeasible length. Those runs establish **one-letter** shortening negatives only. Codex pointed out that the move is nested in w: extend a shorter replacement to any containing window by retaining the added letters, preserving the amount removed. With step 1 and no timed-out windows in the final pass this proves no one-letter shortening at any width up to w. With step 3 the same conclusion holds at all starts only up to w - 2 (at the sampled starts themselves up to w); the preceding sampled start covers any smaller stretch. No closure is claimed from an incomplete final pass.

A negative at one replacement length does not imply a negative at every smaller length. For example the valid n=3 string `3231312313213` permits deleting `31` at [4:6] entirely, but replacing it by any one symbol loses a permutation. The corrected sweep tries all shorter lengths down to the necessary counting bound, uses one deadline per sampled start for all lengths (also after a successful move), and records both final-pass undecided windows and cumulative timeout attempts. A final pass of this corrected sweep with no undecided windows proves all-shorter-length closure in the step-dependent scope above. The published historical lengths and timings below are unchanged; they used a separate time budget for each attempted replacement length.

Checks in `tests/test_window_control.py`: the search agrees with trying every replacement at three and four symbols and with a separate SAT model at five. The corrected sweep has regressions for the nonmonotone example, its shared deadline and final-pass accounting. Legacy zero-timeout quick rows can be replayed in historical one-letter mode.

## Strings

- Greedy strings, the generator of the control of issue 182: start from a random permutation and keep appending the fewest letters that reach a permutation not yet in the string, ties broken at random. Seed 1: 40 at four symbols (33 to 35 letters; the shortest is 33), 10 at five, 3 at six.
- Near-shortest strings from the whole-string annealer of issue 49 (`experiments/tsp_chain/tsp.cpp`, a 3-opt move on the order of the permutations, nothing about windows), in short runs. Five symbols: 300 runs of a fiftieth of a second (seeds 1 to 300, temperature 0.5 to 0.3); the first ten different strings (up to relabelling and reversal) of 154 and of 155 letters. Six symbols: the standard 873 (`recursive_superperm(6)`, one letter above the shortest, 872) and the six strings of 875 to 880 among the best strings of nine runs (seeds 1 to 3, 1, 3 and 10 seconds each, temperature 0.5 to 0.3; the other three were 882 to 884). All are different up to relabelling and reversal. The runs are cut by time, so the files `near_*.txt` are the data, not the runs.
- The record, 5,905 (`data/n7_5905_rebuilt_from_teodorescu_kernel.txt`).

## Results

| Symbols | Strings | Window | Step | Lengths at the end (count) | Shorter | Reached the shortest | Timed-out attempts (all passes) |
|---|---|---:|---:|---|---:|---:|---:|
| 4 | 40 greedy strings | 4 | 1 | 33 (12), 34 (10), 35 (18) | 0 of 40 | 12 | 0 |
| 4 | 40 greedy strings | 6 | 1 | 33 (12), 34 (18), 35 (10) | 8 of 40 | 12 | 0 |
| 4 | 40 greedy strings | 8 | 1 | 33 (12), 34 (18), 35 (10) | 8 of 40 | 12 | 0 |
| 4 | 40 greedy strings | 10 | 1 | 33 (12), 34 (18), 35 (10) | 8 of 40 | 12 | 0 |
| 4 | 40 greedy strings | 12 | 1 | 33 (12), 34 (18), 35 (10) | 8 of 40 | 12 | 0 |
| 4 | 40 greedy strings | 14 | 1 | 33 (12), 34 (28) | 18 of 40 | 12 | 0 |
| 4 | 40 greedy strings | 16 | 1 | 33 (37), 34 (3) | 28 of 40 | 37 | 0 |
| 4 | 40 greedy strings | 18 | 1 | 33 (33), 34 (7) | 28 of 40 | 33 | 0 |
| 4 | 40 greedy strings | 20 | 1 | 33 (36), 34 (4) | 28 of 40 | 36 | 0 |
| 4 | 40 greedy strings | 24 | 1 | 33 (30), 34 (10) | 28 of 40 | 30 | 0 |
| 5 | 10 greedy strings | 10 | 3 | 156, 159 (2), 160 (2), 161 (2), 163 (2), 166 | 1 of 10 | 0 | 0 |
| 5 | 10 greedy strings | 20 | 3 | 156, 158, 159 (2), 160 (3), 161 (2), 165 | 6 of 10 | 0 | 0 |
| 5 | 10 greedy strings | 30 | 3 | 155, 157 (2), 159, 160 (4), 161, 162 | 7 of 10 | 0 | 0 |
| 5 | 10 greedy strings | 40 | 3 | 154, 155, 157 (2), 158, 159, 160 (3), 161 | 9 of 10 | 0 | 7 in 5 strings |
| 5 | 10 greedy strings | 50 | 3 | 154, 155, 156 (4), 157, 159 (2), 161 | 10 of 10 | 0 | 69 in 9 strings |
| 6 | 3 greedy strings | 10 | 3 | 916, 921, 924 | 0 of 3 | 0 | 0 |
| 6 | 3 greedy strings | 20 | 3 | 916, 920, 921 | 1 of 3 | 0 | 0 |
| 6 | 3 greedy strings | 30 | 3 | 916, 919 (2) | 2 of 3 | 0 | 11 in 2 strings |
| 5 | 10 annealer strings of 154 | 10 | 1 | 154 (10) | 0 of 10 | 0 | 0 |
| 5 | 10 annealer strings of 154 | 20 | 1 | 154 (10) | 0 of 10 | 0 | 0 |
| 5 | 10 annealer strings of 154 | 30 | 1 | 154 (10) | 0 of 10 | 0 | 0 |
| 5 | 10 annealer strings of 154 | 40 | 1 | 154 (10) | 0 of 10 | 0 | 0 |
| 5 | 10 annealer strings of 154 | 50 | 1 | 154 (10) | 0 of 10 | 0 | 0 |
| 5 | 10 annealer strings of 154 | 60 | 1 | 154 (10) | 0 of 10 | 0 | 0 |
| 5 | 10 annealer strings of 154 | 80 | 1 | 153, 154 (9) | 1 of 10 | 1 | 22 in 6 strings |
| 5 | 10 annealer strings of 155 | 10 | 1 | 155 (10) | 0 of 10 | 0 | 0 |
| 5 | 10 annealer strings of 155 | 20 | 1 | 155 (10) | 0 of 10 | 0 | 0 |
| 5 | 10 annealer strings of 155 | 30 | 1 | 154, 155 (9) | 1 of 10 | 0 | 0 |
| 5 | 10 annealer strings of 155 | 40 | 1 | 154, 155 (9) | 1 of 10 | 0 | 0 |
| 5 | 10 annealer strings of 155 | 50 | 1 | 154, 155 (9) | 1 of 10 | 0 | 0 |
| 5 | 10 annealer strings of 155 | 60 | 1 | 154 (2), 155 (8) | 2 of 10 | 0 | 1 in 1 string |
| 5 | 10 annealer strings of 155 | 80 | 1 | 154 (2), 155 (8) | 2 of 10 | 0 | 116 in 9 strings |
| 6 | the standard 873 and 6 annealer strings of 875 to 880 | 10 | 1 | 873, 875, 876, 879 (3), 880 | 0 of 7 | 0 | 0 |
| 6 | the standard 873 and 6 annealer strings of 875 to 880 | 20 | 1 | 873, 875, 876, 879 (3), 880 | 0 of 7 | 0 | 0 |
| 6 | the standard 873 and 6 annealer strings of 875 to 880 | 30 | 1 | 873, 875, 876, 879 (3), 880 | 0 of 7 | 0 | 0 |
| 6 | the standard 873 and 6 annealer strings of 875 to 880 | 60 | 1 | 873, 875, 876, 879 (3), 880 | 0 of 7 | 0 | 0 |
| 6 | the standard 873 and 6 annealer strings of 875 to 880 | 100 | 1 | 873, 875, 876, 879 (3), 880 | 0 of 7 | 0 | 80 in 5 strings |
| 7 | the record | 30 | 1 | 5,905 | 0 of 1 | - | 0 |
| 7 | the record | 60 | 1 | 5,905 | 0 of 1 | - | 0 |
| 7 | the record | 100 | 1 | 5,905 | 0 of 1 | - | 0 |

The shortest lengths are 33, 153 and 872 at four, five and six symbols; at seven symbols the shortest is not known (the record is 5,905). Start lengths: greedy strings at five symbols 158, 159, 160, 161, 163 and 166, at six 916, 921 and 924. All historical runs: `data/window_control/runs.jsonl.gz`, one line per string and window size with the end string. Its `timeouts` field is cumulative across passes, not the number of distinct undecided final windows. `summary.json` preserves the counts of attempts and separately gives lower/upper bounds on final undecided windows (and strings with such windows). For rows with one pass, or with zero attempts, the final count is exact. Otherwise it cannot be recovered from the archive; a new final-pass scan is needed, not a guessed count. Here are the affected groups:

| Symbols / set | Window | Cumulative attempts | Final undecided windows (range) |
|---|---:|---:|---:|
| 5 greedy | 40 | 7 | 0–7 |
| 5 greedy | 50 | 69 | 0–69 |
| 5 near 154 | 80 | 22 | 9–22 |
| 5 near 155 | 60 | 1 | 1 |
| 5 near 155 | 80 | 116 | 89–116 |
| 6 greedy | 30 | 11 | 0–11 |
| 6 near 873–880 | 100 | 80 | 80 |

Left out because they take hours a string: windows of 100 letters at five symbols, of 150 at six, and of more than 100 on the record.

## What it says

For the historical results, a one-letter-shorter string that differs only by replacing a stretch of at most w letters (step 1), or at most w - 2 letters (step 3), would be detected by a fully decided final pass. A sampled start can cover a stretch up to w. This does not rule out a multi-letter shortening, an unchecked width-w start in a step-3 sweep, or a timed-out case. The one-letter no-gain observations on near-shortest controls and the record used step 1 and zero timeouts at the stated widths. For the strings of 154 and the standard 873, one letter above the shortest, one letter is the only shortening there can be, so for them the one-letter scope takes nothing away.

- At four symbols a window has to cover about half the string (16 of 33 to 35 letters) before most greedy strings reach the shortest (37 of 40).
- At five symbols greedy strings end at 154 and above even with windows of 50 letters, 31% of the string (every third window).
- No string of 154 got shorter with windows of up to 60 letters (39% of the string), and every one of those windows was decided. With windows of 80 letters (52%) one of the 10 became 153, a shortest string. Of the strings of 155, none got shorter with windows of 10 or 20, one with windows of 30 to 50 and two with windows of 60 and 80; the shortest end was 154.
- At six symbols every window of up to 60 letters (7% of the string) of the standard 873, one letter above the shortest, and of the annealer strings of 875 to 880 was decided, and none can be re-solved one letter shorter. With windows of 100 letters (11%) none got shorter either, but 80 windows in 5 of the 7 strings stayed undecided. Greedy strings of 916, 921 and 924 letters changed by at most 5 letters with windows of 30.
- The record survives every window of up to 100 letters (2% of it), with every window decided. After these controls this says nothing about 5,904: strings that are known not to be shortest survive the same move with windows that are a far larger part of the string.
- The whole-string annealer, whose move changes the order of whole pieces, reaches 153 at five symbols in seconds and 873 at six (`experiments/tsp_chain/README.md`). Here the step from 154 to 153 needed a window of more than 39% of the string: it is not a local repair. This suggests testing larger or qualitatively different moves near the record; it does not prove that all moves below that fractional size fail at seven symbols. A closed neighbourhood under local moves is no sign that the record is shortest.

## Files

- `experiments/window_control/window.py`: the move, the search and the sweep; usage at its top.
- `data/window_control/`: `runs.jsonl.gz`, `summary.json`, and the start strings `near_n5_154.txt`, `near_n5_155.txt`, `near_n6.txt`.
- `tests/test_window_control.py`, `tests/test_window_control_data.py`.
