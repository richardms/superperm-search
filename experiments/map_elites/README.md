# MAP-Elites on the seven-symbol main path

[Experiment design and results](../../docs/map_elites.md)

## Reproduce the checks offline

Run in this directory with assertions enabled. Python 3.11 or later and a C++17 compiler are sufficient. The replay and tests need no Modal credentials. On the shared Windows PC follow the [PC Share rules](../../AGENTS.md) first. Use one thread under the existing `fold-perm-pilot` job for each of these commands, with host process visibility and the normal hold checks.

```sh
python -I -B replay.py
python -I -B build.py
python -I -B check.py
python -I -B replay.py --native
```

* The first command reconstructs the reported paths, checks forced choices and recounts both tables from the saved data. It reads the stored exact verdicts.
* The build uses MSVC on Windows and `c++` on Linux. The checker compares forward and reversed routes on 296 controls, including 14 known feasible routes, the nine blocked parents and 273 other seeds.
* The last command reruns all 1.2 million local edit attempts, compares every counter except elapsed time and every recorded example, and independently reruns the native forest search for every pilot survivor. The timed pilot is replayed from its written routes. A fresh timed run may find different routes.

For an independent decision on the 56 pilot spellings (45 main paths), run `python -I -B component_check.py`. This slower test uses a Python search on component sets and runs without the C++ binaries. For a check of the larger study's trial grouping on the pilot, run `python -I -B followup.py --pilot --native`. The latter reuses one solver process across inputs. The pilot has 266 trials and 71,358,227 attempted edits.

The recount reports `spellings` modulo reversal, and `orders` by score and the order of the 1-cycles in a normalised alphabet, also modulo reversal. The `outside_orders` count requires every observed spelling of that order in the sample to lie outside the standard family. The `mixed_orders` count records orders observed with both types of spelling. Exact verdicts remain attached to the written routes and starting permutations.

Run `python -I -B split_check.py` to reproduce the two-exit diagnostic on the pilot. It tests all 14 known feasible routes without restricting the available loops, then checks the nine original failures before examining the survivors. A result of `undecided` means that this diagnostic stopped without a proof either way.

### Reproduce the larger study

The [compressed archive](evidence/followup.jsonl.gz) contains 40 JSON lines, one per input in scheduled order. Each line follows the pilot format. Its SHA-256 is `fb0c78ce214790713b642f42c81647ba662a8d089ffa85c0a5e8ff981c9cfa81`.

```sh
python -I -B followup.py
python -I -B followup.py --native
python -I -B graphs.py
python -I -B split_check.py --input evidence/followup.jsonl.gz
python -I -B timing.py
```

The first command checks the complete schedule, recounts every trial and groups identical starting seeds across the four policies. Keys such as `0-3` give the starting set followed by the policy number. The `paired` counts compare policy 3 with the union of policies 0 to 2. The second command additionally reruns every distinct labelled completion check. The third compares exact masks of occupied classes and usable loops. The fourth tests both exits of components with two remaining options. The last command compares CPU cost on the same representatives, one per spelling. Timing varies by machine. Use `timing.py --pilot` for the smaller comparison.

On the shared PC, use the same one-thread PC Share job with `--checkpoint` for the full native replay and split check. Append a fresh local directory path after `--native`, or `--cache DIRECTORY` for the split check. These optional directories store separate per-case receipts. Reuse each directory only to resume its own unchanged check. A completed run prints `Native replay complete` or `Split check complete`. Leave caches and binaries out of the repository. Time the short paired comparison in a single uninterrupted pass.

For a fresh single-thread run, the native program reads one space-separated request per line on standard input.

```text
3 0 471175 3200 0
```

Fields are policy, starting set, positive RNG seed, wall milliseconds and fixed attempt count. A nonzero attempt count replaces the time limit. Policies are 0 for gaps, 1 for structural descriptors, 2 for extra propagation and 3 for crossover. Source 0 starts with nine blocked parents. Source 1 samples twelve entries with replacement from the rest of [seeds.txt](seeds.txt). Each trial builds a new archive. The single input above exercises the crossover policy without any network calls.

## Reading the data

A route starts at the zero-based index in the lexicographic list of seven-symbol permutations. A digit gives the row length. At the end of a row, a bracket gives the order in which to append the first three or four symbols of the exit. The default is 321. The last row stops. Each row contributes its length minus five to the score, with a further penalty of five for a four-symbol join. A fully connected pure-loop completion has length `5908 - score/5`.

* [escape.cpp](escape.cpp) implements editing, reversal, archive selection, replay of the original two failure chains and component contraction. It stores one elite per combination of path size, score band, gap count and policy-specific descriptors. It suppresses the starting routes and repeated or reversed routes within each run. The sampled descriptions of unusual rows use a 13-bin hash. A collision only affects which route the archive keeps.
* [treefinish.cpp](treefinish.cpp) enumerates legal loop attachments with a fail-first choice of class. The initial forest only influences ordering. [verify.py](verify.py) reconstructs the incidence data from the alphabet and checks routes, exits, attachment costs and any completed word. [proofs.py](proofs.py) performs forced contraction independently.
* The first nine seeds and [proofs.json](proofs.json) come from the earlier five-row repair. The other 273 are the sorted unique route strings with at most ten gaps from the previous training comparisons and mandatory-loop trials. [earlier.json](evidence/earlier.json) contains historical totals for context. They are separate from the fixed comparison, timed pilot and larger study.
* [comparison.jsonl](evidence/comparison.jsonl) stores the 30 fixed local runs. An H example contains the origin, route, forced-choice mask, old failure flags, number of isolated components after propagation, number of forced joins, and counts of classes with one or two options. Every survivor and a sample of failures are retained.
* [pilot.json](evidence/pilot.json) stores the timed trials and the exact verdict for each survivor spelling. A case has a request, a summary and a list of survivor spellings. Summary fields are attempts, valid edits including initial insertions, visited set size, archive size, score-20 count, gap-free count, old chains broken (only meaningful on source 0), survivor count, minimum isolated count (9999 when no gap-free path) and elapsed seconds.
* [islands.py](islands.py) runs the timed groups and checks surviving paths. Each group of four workers rotates all four policies on shared seeds. The folder contains [worker definitions](modal_worker.py) for the recorded Modal configuration. There is no automatic submission or deployment. The one-off account and billing controller stays outside the repository.

## Local parent selection experiment

The comparison uses a frozen frequency table from all survivor occurrences in the 40-input archive. `graphs.py` reconstructs the exact loop problems in Python. The `variety` mode of `escape.cpp` derives both sets of keys independently from the spelling counts. It reports the historical frequency of each survivor under both definitions. The Python driver checks each number before accepting a trial.

The local comparison pairs policy 3 (crossover) and policy 4 (crossover with a frequency penalty when choosing a parent). The historic mode and its early stop at four hits remain available for replay. In the new mode each trial makes exactly 240,000 attempted edits. The archive still keeps the route with the best original quality in its cell. Uniform sampling and the choice of the second parent for a splice are unchanged.

Recount the [saved local comparison](evidence/novelty.json) with `python -I -B novelty.py`. Add `--native` to rerun the exact solver on every distinct pair of spelling and origin. The evidence contains the schedule, counters, hits and exact checks. The first two entries in each job identify policy and starting set. The remaining entries are seed, an unused time setting and the fixed number of attempts. Hits contain the origin, spelling and the two historical counts. The nine summary counters follow the pilot order, without elapsed seconds. The separate CPU measure includes native process startup and history loading for each trial. It excludes Python analysis and the exact completion tests.

For a fresh local comparison, build once and run `python -I -B run_arms.py DIRECTORY` in this folder with an empty output directory. Use `--preview` for the first four scheduled trials. Omitting the flag continues from the same directory and validates previously saved files. The manifest pins the executables, input archive and search sources. On the shared PC use the installed one-thread `fold-perm-pilot` wrapper with `--checkpoint`, respecting all holds. Run the bounded recount and timing tests separately. The original timed study and this comparison require no new cloud submissions.

## Starting-route comparison

[Start selection](start_sets.py) builds the original, published and previous-survivor pools. [The driver](starts/run_arms.py) uses ordinary crossover with twelve supplied starters. [The recount](starts/recount.py) checks the schedule, recomputes the initial distances, distinguishes the first survivor from the first fresh problem and verifies the saved frequencies. It uses the same whole-loop keys as the larger study.

The [compressed evidence](evidence/starts.json.gz) contains the published starting sample, all 144 trials and 6,553 labelled exact checks. Each hit lists the origin, route, attempted edit number and historical counts by order and completion problem. The SHA-256 of the archive is `1a071f99b16bb8e9868aa09755517106147232112df0d469feee036f52f98b35`.

```sh
python -I -B starts/recount.py
python -I -B starts/recount.py --rebuild-pool --probe PROBE_CACHE --native NATIVE_CACHE
```

The second command rebuilds the sample from the published verdicts, applies the two-exit test to one representative of each fresh key and replays every labelled verdict with the native solver. Use separate new cache directories outside the checkout. On the shared PC run this check through the same one-thread PC Share wrapper with `--checkpoint`. To resume the unchanged check use the same cache paths. Require the final message `Native replay complete 6553`.

For a fresh generation run use `python -I -B starts/run_arms.py DIRECTORY` with an empty output directory and the three published verdict archives from `data/every_path` and `data/long_paths`. The optional `--preview` runs the first six of the 144 trials. Omit it to continue. Use the same PC Share controls as for the prior local comparison, including `--checkpoint` and any applicable `--pause-file PATH` arguments. The new native `starts` mode leaves the older comparison modes available.

No result here is imported into a production ledger. Search caps and incomplete trials are not proofs.
