# Superpermutation n = 7 search

Goal of the project: an n = 7 superpermutation shorter than 5,906 characters.
Stage 1 of the plan is a trusted evaluator, the baseline string, the overlap
graph, and route/string conversion. Stage 2 is the analysis of Egan's string in
`superperm/analysis.py`, with findings in `docs/stage2_findings.md`.

[Seven-symbol restrictions at length 5,904](docs/n7_restrictions/README.md) summarises the results through 23 December 2026. With eight non-pure closures, **166 mixed profiles with 708 companion options** and **19 all-complete cases** remain under the recorded tests. See the [mixed-family restrictions and replay](docs/n7_restrictions/mixed_current.md) and the [search completions and next stages](docs/n7_restrictions/results_2026-12-23.md). The minimum remains open.

## Use

```
pip install -r requirements.txt
python -m superperm data/egan_7_5906.txt     # verify a file, one candidate per line
python -m superperm.analysis data/egan_7_5906.txt   # cycles, jumps and where the waste is
python -m pytest -q                          # 42 tests, about 25 seconds
```

```python
from superperm import (evaluate, overlap_graph, overlap_graph_torch, route_lengths_torch,
                       string_to_route, route_to_string, hamiltonian_route, route_length)

ev = evaluate(s)                  # ev.valid, ev.length, ev.found, ev.missing
W = overlap_graph(7)              # (5040, 5040) uint8, W[a, b] = characters added going a -> b
route = string_to_route(s)        # permutation indices in order of appearance
s2 = route_to_string(route)       # back to a string
Wt = overlap_graph_torch(7, "cuda")
lengths = route_lengths_torch(routes, Wt)   # routes: (chains, 5040) tensor -> (chains,) lengths
```

## Stage 3: annealing

`superperm/anneal.py` runs thousands of simulated-annealing chains at once on the
GPU. Each step moves a segment of the route (usually whole runs) to a cheap new
place, chosen by a heat-bath over about 280 candidate moves per chain. No mirror
symmetry is imposed. `python -m superperm.anneal --help` lists the settings.

```
python -m superperm.anneal --init data/known/egan_7_5906_all83.txt --seconds 900
```

`--init` takes `recursive` (the 5,913 construction), `random`, or a file of
strings. Results go to the gitignored `results/` folder (or `--out`): `log.jsonl`
records the settings, status lines and every new best, and each new best string
is verified and saved as its own file. Scores are reported as excess: length
5,906 is excess 141, and the target is excess 140 (length 5,905).

## Conventions

- Symbols are the characters `1`..`7`. Permutations are numbered 0..5039 in
  lexicographic order, so 0 is `1234567` and 5039 is `7654321`.
- `W[a, b]` is the smallest k in 1..7 with the last 7-k symbols of a equal to the
  first 7-k of b. The diagonal is 7. Every node has exactly k! out-edges (and
  in-edges) of weight k for k = 1..6.
- A route's string is its first permutation plus the last `W[a, b]` symbols of
  each next permutation, so its length is 7 + the sum of its edge weights.
- `string_to_route` lists every permutation window, repeats included.
  `hamiltonian_route` drops repeats, which never lengthens the string because
  the weights obey the triangle inequality.

## Baseline

`data/egan_7_5906.txt` is one of Greg Egan's 5,906-character strings; see
`data/SOURCE.md`. It verifies, visits each permutation exactly once, and
round-trips through the route form unchanged. Its 5,039 steps are 4,196 of
weight 1, 826 of weight 2 and 17 of weight 3.

## Trust

The fast evaluator is cross-checked in the tests against a plain substring
search that shares no code with it, on the baseline, on 200 damaged copies of
it, and on the known minimal strings for n = 1..5. The graph is checked entry
by entry against a brute-force definition for n = 3, 4, 5 and on 3,000 random
pairs for n = 7.

## GPU setup

Tested on Windows 11 with an RTX 3060 Ti (8 GB), NVIDIA driver 610.88 and
Python 3.12. PyTorch comes from the official CUDA 13.0 wheel index, inside a
project virtual environment (`.venv` is gitignored):

```
python -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install numpy pytest
.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cu130
.venv\Scripts\python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
.venv\Scripts\python -m pytest -q
```

This gave torch 2.14.1+cu130 and 25 passed tests. As a smoke benchmark,
`route_lengths_torch` scores a batch of 4,096 random full routes in about
6.4 ms (about 640,000 routes per second) with a peak of about 740 MB of VRAM.
