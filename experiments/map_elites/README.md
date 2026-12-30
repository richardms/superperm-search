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

## Three starting strategies on 19 routes

[The schedule](resistant/plan.py) reconstructs the 19 prior loop problems that passed the two-exit probe. It creates 20 rounds of 19 matched triples. Each problem supplies the first route once per round. The order of the three methods rotates. Each uses a new archive, twelve initial draws and 240,000 ordinary crossover edits. The unique method skips repeated draws from the random stream. Spread uses the same first route and maximises the distance to the nearest selection.

The [trial archive](evidence/resistant.jsonl.gz) contains 1,140 JSON lines in schedule order. Its SHA-256 is `fd5c67a1763a61cd1793b9bff3b85c43d83c0e1c178122d59a4e8bbf4c2c1478`. The [completion checks](evidence/resistant_checks.json) cover the lexicographically first canonical spelling of every observed mask pair. Origin zero labels the alphabet in its natural order. The `probe` and `rounds` fields describe the two-exit test. The `native` entry records the exact solver. An independent component search checks every fresh problem and every undecided probe.

From this directory run the first command to rebuild the assignments, recount the observations and check the archived decisions. To recompute decisions, build the two programs as above and run the second command with an empty cache directory. Neither command needs network access.

```sh
python -I -B resistant/recount.py
python -I -B resistant/recount.py CACHE
python -I -B resistant/labels.py CACHE
```

To reproduce generation in an isolated checkout, build the programs and run `python -I -B resistant/run_arms.py DIRECTORY --prepare --preview`. This writes a pinned plan, a portable source bundle and the first six trials. Omit both flags to continue from those trials. The sampling driver verifies and skips saved files. A standalone Linux worker can unpack `input.tar.gz` in an empty folder, compile `g++ -O3 -std=c++17 escape.cpp -o escape` there and run `python3 -I -B resistant/run_arms.py . --workers 30`. It only needs Python and the compiled generator. Use the single-worker default on Richard's PC with the same PC Share checkpoint controls and pause files as above.

The third command checks every distinct spelling and origin in the archive using one persistent native solver. It saves groups of 32 checks in `CACHE/labels`. The completed run printed `Verified dead 1093 labelled cases, total nodes 1600831 maximum 49765`. A candidate or an unresolved check ends this replay for inspection.

The Linux output `trials.gz` uses the hit format from the starting-route comparison. CPU timings depend on the machine. For a new export, use an isolated copy with no previous resistant evidence, transfer the checked output as `DIRECTORY/linux-trials.gz` and run `python -I -B resistant/recount.py DIRECTORY --export`. Preserve the original evidence. No script provisions compute or submits cloud jobs.

## Mixed starting routes

The [mixed schedule](resistant/mixed.py) builds 372 broad starters, including 19 resistant routes, and 217 more recent ones. Its reference of 1,143 problems includes every starting route. Schedule generation takes consecutive seeds above 730,000,000. Within a round we retain the first triple for each resistant starter. The control samples twelve distinct routes from all 372, including the possibility of resistant routes. In the second trial a resistant starter absent from those twelve replaces just the first draw. The third trial samples twelve distinct recent routes using a separate stream. Each triple resets to the same edit seed after initialisation.

To reproduce the local pilot, use a separate directory and run `python -I -B resistant/run_arms.py DIRECTORY --mixed --prepare --first-round`. This generates the first 57 trials. The six-trial preview, if used, counts towards these 57. Use a new directory for every different study or source version. For the 19-route study as originally submitted, the unchanged driver and source hashes are available at commit `9669b69`.

The following commands recount the first complete round, repeat its exact checks and repeat every labelled check respectively. Only the last two need a compiled solver. Use the one-thread PC Share job with checkpoint support and both pause files on Richard's PC. A completed check creates reusable decisions and verified batches under CACHE. A change of archive or program requires a separate cache.

```sh
python -I -B resistant/recount.py --mixed --first-round
python -I -B resistant/recount.py CACHE --mixed --first-round
python -I -B resistant/labels.py CACHE --mixed --first-round
```

## Cut-and-join experiments

Both searches use 592 parent spellings, one per loop problem, reconstructed from the earlier evidence. Use Python without `-O` and compile with assertions enabled. Run the following offline checks from this directory. They need neither compiled programs nor network access.

```sh
python -I -B splices/run_arms.py
python -I -B pool/run_arms.py
```

The first check reconstructs the 19 resistant starters crossed with the full pool. The [archive](evidence/splices.json.gz) has SHA-256 `6c6b655e49971f00ca7a1fccd78521ab113a942e2224c9088eff0c58f61a1953`. Each witness gives the direction and retained row count on the left, parent index, direction and first retained row on the right, joining permutation and resulting spelling. Indices start at zero. One part covers a left parent with a particular join width.

The second check reconstructs [the wider experiment](evidence/pool.json.gz). Each part covers a consecutive range of indices into the sorted distinct nonempty tails of the same parents read both ways. Each witness gives the indices of two tails, the joining permutation and the written route. Reverse the first tail before inserting the join. The three lists in each part are the resistant control, the remaining long pairs and pairs with a short end. The first list across all parts must give exactly the same 398 spellings after reversal as the earlier three-letter experiment.

In both archives the five counters give score-compatible attempts, routes with distinct rotation classes, gap-free routes, routes surviving compulsory joins and witnesses retained after removing duplicate or reversed spellings within that part and group. Offline recount verifies the number of attempts, reconstructs the witnesses, checks their legality and recomputes the sets of problems needing new verdicts. The intermediate counts and solver decisions are recorded. To repeat generation and the exact checks, use the following commands in a fresh checkout. Use different empty directories for the two experiments.

```sh
python -I -B build.py
python -I -B build.py --splice
python -I -B splices/run_arms.py CUT_DIRECTORY
python -I -B splices/labels.py CUT_DIRECTORY
python -I -B build.py --pool
python -I -B pool/run_arms.py POOL_DIRECTORY
python -I -B pool/labels.py POOL_DIRECTORY
```

Each generation command checks completed parts before resuming. At the end it compares the generated evidence with the decompressed archive. Each labels command checks every distinct reading at origin zero with the native solver. A word or an unresolved check stops the replay for inspection. On Richard's PC use the installed one-thread PC Share wrapper and both shared pause files as above. Use `--checkpoint` for both searches and label replays. Preserve all existing manifests and executables when building a different version.

## Generating endings directly

The [driver](ends/run_arms.py) builds new ends from row lengths one to six and the six possible orders of a three-letter join. It uses the same `join_pool` executable as above. Recount the [one-to-three-row archive](evidence/ends.json.gz) with the first command and the [four-to-seven-row archive](evidence/ends_long.json.gz) with the second. No build is needed for either command.

```sh
python -I -B ends/run_arms.py
python -I -B ends/run_arms.py --longer
```

For generation and exact replay build `treefinish` and `join_pool` as above, then use two separate new directories. The checkpoint and pause rules above apply throughout.

```sh
python -I -B ends/run_arms.py END_DIRECTORY
python -I -B ends/run_arms.py END_DIRECTORY --labels
python -I -B ends/run_arms.py LONG_DIRECTORY --longer
python -I -B ends/run_arms.py LONG_DIRECTORY --longer --labels
```

Each part puts at most 8,192 new ends first in the list of fragments, followed by the 26,688 parent tails. Pair the reverse of each new end with each compatible parent tail. Only the third family of counts and witnesses is populated. A compatible parent tail must have at least 13 rows because the new end contributes at most seven points. The longer run independently regenerates the first three lengths and compares all admitted fragments and counts before testing new lengths. It adds the first run's fresh key to the reference.

## Paired edits and two cuts

To replay the evidence offline without compiling, run the following in this folder. The dot provides the location to check for a pause. Neither replay writes trials. Each rebuilds the original parent population and reference, then checks the archived counters and survivor witnesses. The first replay reconstructs the two failure locations and checks that the weights and parent order exactly reproduce the plan used for generation.

```sh
python -I -B paired/recount.py . --mode replay
python -I -B paired/bend_check.py . --mode replay
```

To repeat generation, start in a separate checkout. Set aside a new directory named DIRECTORY outside the repository. Build `treefinish` with the usual build and compile the two extra programs separately. The six-parent controls count once in the full schedule. The same directory can hold all four phases, each with its own manifest.

```sh
python -I -B build.py
python -I -B build.py --paired
python -I -B build.py --bends
python -I -B paired/run_arms.py DIRECTORY --mode prepare
python -I -B paired/run_arms.py DIRECTORY --mode preview --phase paired
python -I -B paired/run_arms.py DIRECTORY --mode local --phase paired
python -I -B paired/run_arms.py DIRECTORY --mode local --phase deep
python -I -B paired/run_arms.py DIRECTORY --mode local --phase pivot
python -I -B paired/run_arms.py DIRECTORY --mode local --phase reverse
python -I -B paired/labels.py DIRECTORY
python -I -B paired/bend_check.py DIRECTORY --mode labels
```

The label commands use the published evidence and a separate native decision for each distinct written route at origin zero. The PC Share, checkpoint and shared pause rules above apply. A cap saves an unresolved case and stops the ungrouped replay. On Linux the portable interval worker uses `paired/worker.py` with `parents.txt` in the experiment root, a phase name and an optional `--workers` count. No program creates an instance or bills an account.

The two interval archives store 32 blocks each. A B line gives the catalogue size. A P line records parent index, candidate fragments placed, legal single and paired changes, pairs exchanging score, pairs reusing a class released by the partner and pairs with positive weight on both changes under the better assignment. Arms 0 through 3 mean single, random quarter, guided quarter and full pairs. W records give arm, one or two zero-based half-open intervals with replacement texts, and the resulting route. S gives arm, attempts, pairs with both weights positive, overlap with the random sample for the guided arm, unique written routes, gap-free routes and retained hits. The Linux and Windows controls are compared on the uncompressed data.

In the two-cut archives P gives the parent. W gives the two row indices, the two new row codes and the resulting spelling. A code is 30 times the row length minus 30, plus the lexicographic index of the joining order among the six three-letter orders followed by the 24 four-letter orders. S counts score-compatible choices, legal paths, gap-free paths, survivors and retained witnesses per parent. The [recount](paired/bend_check.py) rebuilds each new spelling independently, including the reversal.

## Repeated moves and trace ranking

These two replays run offline on the committed evidence, with no compiler or cloud account. Both rebuild the original population. The walk replay reconstructs each discovery, the queue and the totals. The trace replay reconstructs both failed branches, checks the scores of the first and last surviving pair per eligible parent and every fresh occurrence, then repeats all three rankings and the two exploratory controls.

```sh
python -I -B paired/walk_check.py . --mode replay
python -I -B paired/trace_check.py . --mode replay
```

For generation use the builds above, an empty DIRECTORY and the same shared-PC controls. Keep assertions enabled for both languages. The first four commands prepare the plan and run a six-parent walk control. The final command checks the trace control against the original deep trial.

```sh
python -I -B build.py --trace
python -I -B paired/run_arms.py DIRECTORY --mode prepare
python -I -B paired/walk_arms.py DIRECTORY --mode prepare
python -I -B paired/trace_plan.py DIRECTORY
python -I -B paired/trace_worker.py DIRECTORY --preview
```

For full generation on an isolated Linux machine build the same programs there. Put a copy of `frontier.gz`, `parents.txt` and `trace.txt` directly in the experiment root alongside the two permutation tables. Run these from that root. Use a worker count suitable for the machine. The reported runs used 17 and 14 respectively.

```sh
python3 -I -B paired/frontier.py --workers 17 --seconds 810 --max-routes 30000
python3 -I -B paired/trace_worker.py --workers 14
```

The first command saves a batch ledger in `walk/`. Compare `trials.gz` with `evidence/walk.json.gz` after decompression. The counters are legal singles, legal pairs, compatible pivots, compatible reversals and distinct surviving neighbours. Each batch includes a digest of the neighbour lists in input order and one witness per discovery. The witness gives a source index, a move number from zero to three in the same order, then the interval or cut data described above. With the local plan still in DIRECTORY, the optional `paired/walk_check.py DIRECTORY --mode control` regenerates three batches and `--mode labels` rechecks the ten new readings with the native solver.

The second command saves `rank/trials.gz`. Compare with `evidence/trace_weights.gz` after decompression. There is one line per distinct full-arm candidate in parent and trial order. Four integers give the two branch scores for each edit in turn. A final bit joins surviving candidates to the W rows in `deep_pairs.gz`. Stripping all annotations must reproduce the uncompressed deep trial byte for byte. The two full outputs have separate manifests. Use a new directory for changed inputs or builds.

### Separate starting routes

Run `python -I -B paired/reserve.py . --mode replay` to check the additional archive offline. It rebuilds the other 554 problem keys from the earlier seed and published pools, regenerates the failure traces and recounts the evidence in `reserve_pairs.gz` and `reserve_checks.json`.

To regenerate, use a fresh DIRECTORY and the same trace build. Run `paired/reserve.py DIRECTORY --mode prepare` under the local controls. Use `paired/trace_worker.py DIRECTORY --reserve --preview` for the first six. For the full Linux run install the resulting `parents.txt` and `trace.txt` in the separate experiment root and run `python3 -I -B paired/trace_worker.py --reserve --workers 14`. The output is `rank/trials.gz`. Here the file contains the trial records as well as the added T lines. The old priority fields in the parent plan are zero. Only single edits and full pairs count for discovery. In the early-failure group only one trace exists, so its two unused scores are zero. The other ranking rules and seeds are unchanged. The archive can be checked without regenerating the trials. The optional `paired/reserve.py DIRECTORY --mode labels` rechecks all surviving written routes with the native solver.

Finally, `python -I -B paired/walk_check.py . --mode replay --phase reserve` reconstructs the remaining starts from the first walk, the separate starting problems and the new survivors. To regenerate this last pass locally, give `paired/walk_check.py` the **original 607-parent** DIRECTORY and `--mode export --phase reserve`. It uses a separate `reserve-walk` subdirectory and one worker. The worker keeps verified batches if interrupted. No further readings were discovered in this pass.

Use `python -I -B paired/walk_check.py . --mode replay --phase isolated` to check the remaining cut trials. To regenerate them under the same controls, use the original DIRECTORY and `--mode export --phase isolated`. This phase writes to `isolated-walk`. The first 548 rows contain zeroes in the first two count columns because `reserve_pairs.gz` already covers single and paired edits on those starts. The replay counts compatible pivots and reversals independently for each row. Any new surviving readings then receive all four moves.
