# Stage 8 on one NVIDIA GPU

This experiment replays four completed blocks of the seven-zero search for
seven-symbol superpermutations. Its question is whether a GPU can traverse
the same tree fast enough to help the running CPU search. It cannot add
blocks to the production ledger or launch paid work. The mathematical
background is in [the mixed-family notes](../../docs/n7_restrictions/mixed_current.md).
Passing the tests says nothing new about the existence of a length-5,904 string.

## What to check in review

1. [reference.hpp](reference.hpp) contains the C++17 CPU generator and two
   traversals extracted from the Stage 8 CPU worker. The original source
   hash is in its header. `Engine` follows the graph directly. `Quick` adds
   optional early stopping and a polling hook for the ordered sample replay.
   The profile is fixed at `(0,8,1,0,0,0,24)`. The program checks 591 target
   tuples, maximum row 96 and the absence of four- and five-shift branches.
   The constructor rejects non-mixed profiles before building any tables.
   To check that guard and the fixed profile without running a search, use
   `c++ -std=c++17 -O3 test_profile.cpp -o test_profile && ./test_profile`.
2. [main.cpp](main.cpp) regenerates the original 5,298,651-node starting
   search. The resulting 2,854,801 roots have order signature
   `10515152603008216887`. Block *b* receives roots at indices *b + 4096k*.
   Each block has 696 or 697 roots. This ordering matters when regenerating
   the sample. No archived result file is an input to the native search.
3. [state.hpp](state.hpp) packs a parent in 224 bytes. It stores 720 occupied
   classes and the 504 flags for each of “at least one” and “at least two”
   occupied classes per support. The last unused bits in the first mask
   encode row end, root ordinal, depth, total holes and peak. With no extra
   shift, the score at row *r* is *5r − 8H* for *H* holes. The minimum floor
   of −72 and *r* ≤ 96 give *H* ≤ 69. Packing checks the score on every seed.
4. [kernel.cu](kernel.cu) gives a warp one parent. Lanes 0–29 test the five
   possible joins and six prefix lengths. A collision at length *j*
   rejects all larger lengths of that join. Every surviving prefix adds
   *8j − 43* to the score. The warp visits eligible lengths in increasing
   order and combines the parent flags with precomputed row masks.
5. A support stays eligible if it intersects the used set at most once.
   Coverage counts the union of eligible supports minus occupied classes.
   At an endpoint the kernel computes the full union for the reported peak
   and test. At other pruning rows it can stop counting once it reaches 203.
   Coverage cannot increase when a row grows. Below 203 the CPU breaks its
   length loop, so the GPU also discards the remaining lengths of that join.
   A child cut for low coverage still counts as one visited node.
6. Each device step spills surplus parents to a LIFO stack or consumes
   them. The graph runs 64 steps before returning to the host. The two
   alternating output buffers each fit 30 children per selected parent.
   The host checks conservation, counts, failure flags and capacity after
   each burst. A capacity failure invalidates a run. The chosen geometry
   uses about 2.1 GiB of device storage plus runtime overhead.
7. GPU scheduling changes traversal order. The GPU counts nodes, endpoint
   hits, passing endpoints and the maximum coverage, and keeps pass totals
   per root. The CPU revisits passing roots in the original order until it
   can write the first 16 lead paths and 1,024 masks of 93 bytes each.
   CPU replay does not add to the search totals. It is timed separately.
   The archived file contains a sample of passing paths. Equal files do
   not prove equality of every unsampled path or validate the underlying
   mathematical assumptions.

## Reproduce without a GPU

On a separate Linux x86-64 development machine with Python 3.10+ and a
C++17 compiler, run from this directory.

```sh
python3 -I -B test_compare.py -v
python3 -I -B build.py host
./CheckPack
```

The default host control compares a scalar implementation of the packed
transitions with the graph traversal in 24 windows of a million nodes. The
eight blocks include early and late indices, with offsets 0, 173 and 538.
It checks a queue round trip and rejects a different block, changed geometry,
a corrupted payload and a truncated file. Expected totals are 127,315 hits,
118,435 passes, 3,566,608 coverage checks and 270,254 cuts.
The control also regenerates `runs/cpu-reference/initial.bin`.

For an independent, much slower CPU replay, run `./CheckPack --reference 153`.
Repeat with 17, 416 and 280 to reproduce the complete set. Compare the
lengths, header lines and SHA-256 digests with [cpu-manifest.json](cpu-manifest.json).
The original saved CPU blocks supplied that manifest before the GPU run.
The native arithmetic and packed file representation assume little endian.

## Validate on a separate Linux GPU

Use a compatible CUDA development toolkit and driver, Python and g++.
Set `STAGE8_ARCH` to the GPU's compute capability without the decimal point.
Use 86 for the local reference architecture and 89 for Ada. The Linux
path is supplied for reproduction and has not been benchmarked here.

```sh
STAGE8_ARCH=86 python3 -I -B build.py all
STAGE8_PILOT=validate python3 -I -B pilot.py
```

The pilot expects an already allocated device. It will run once in a fresh
`runs/pilot-v1` directory, sequentially checking blocks 153, 17 and 416
against the fixed CPU hashes. It targets 780 seconds of work and exits 2
on incomplete coverage. On a paid machine use an independent instance
timeout and cleanup. The program cannot terminate the instance or cap
its bill. No cloud provider API is used. A pilot needs separate approval.

For a full local reproduction on an independent Linux host, run the native
program with `--case review --seconds 3120 --roundtrip 153 17 416 280`.
Repeat the same command after a clean checkpoint. Verify the hashes of
`runs/review/initial.bin` and the four block files. This single-process
replay shares setup, whereas the Windows timing protocol starts a fresh
process per block and verifies its outputs before continuing.

## Richard's Windows PC

Follow [AGENTS.md](AGENTS.md) and the installed PC Share controls first.
Use only a clean, reviewed staging copy at `D:\Projects\superperm-runs\stage8-cuda`.
The Windows build helper targets Visual Studio 2022, the Windows 10 SDK
and CUDA 13.3. Check PC Share status, holds and duplicate processes before
each start. Use PowerShell 7 with host visibility and the installed wrapper.
The commands below show the order for a fresh build.

```powershell
$py = 'C:\Python314\python.exe'
$pc = 'D:\Projects\pcshare\pcshare.py'
& $py $pc status
& $py $pc run --owner codex --threads 1 --name stage8-cuda-build -- $py -I -B .\build.py host
& $py $pc run --owner codex --threads 1 --name stage8-cuda-control -- .\CheckPack.exe | Tee-Object -FilePath control-replay.log
& $py $pc run --owner codex --threads 1 --name stage8-cuda-build -- $py -I -B .\build.py all
& $py -I -B .\build.py seal
.\Start-CudaBenchmark.ps1 -Reference $savedCpuDirectory
```

Set `$savedCpuDirectory` to the read-only directory holding the five
reference files. Stop on any failure. The launcher checks the build lock,
holds and CPU hashes. One host thread and one GPU turn are requested
through PC Share. Do not launch a second wrapper while a job is queued,
paused or saving. Use the manager to resume an existing paused job.

The local worker has a 52-minute target and checks for a stop after each
bounded burst. It saves the active queue, spill stack and totals, validates
a readback and replaces its private checkpoint. Use the same build and
configuration when resuming. Ordered CPU sample replay may be repeated.
A first-block save and reload is forced during the benchmark.

[compare.py](compare.py) checks the initial file and each result against
the archived bytes, hashes and counters. Inspect `runs/local-v1` for logs,
per-block timing receipts and `suite.json`. A result requires a verified
receipt. A complete suite requires all four receipts. GPU phase time counts
graph execution and host checks. Whole-process time includes device setup,
frontier generation, the test checkpoint, replay, output and teardown.
It excludes queue time and the separate Python comparison. The suite
also records actual elapsed time during its turn. A resumed process has
no fresh whole-process timing. Aggregate rates use total work divided by
total time.
