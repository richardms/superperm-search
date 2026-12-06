# Superpermutation n=7 Search Plan

Dec 6, 2026 · @Richard

## Goal

Find an n = 7 superpermutation shorter than 5,906 characters, the current record set by Greg Egan's construction. The lower bound is 5,884, so any improvement lies in a gap of 22 characters.

The problem is treated as an asymmetric travelling salesman problem: each of the 5,040 permutations is a node, and each edge costs the extra characters needed to move from one permutation to the next.

## Stage 1: Foundations

Build a fast, trusted evaluator before any search, because every later stage depends on it.

1. Write an evaluator that takes a candidate string, confirms all 5,040 permutations appear, and reports the length.
2. Load Egan's 5,906 string as the baseline and confirm the evaluator accepts it.
3. Build the overlap graph: 5,040 nodes, edge weight = characters added between permutations (1 to 7).
4. Write a converter between a route through the graph and the string it produces.

## Stage 2: Analyse Egan's string

Map where Egan's string spends characters, so the search targets the waste.

- Break the string into its cycles: runs of cheap one-character rotations through permutations.
- Identify the costlier jumps between cycles (the 2-cycle and 3-cycle structure) and tally their cost.
- Any saving must come from cheaper transitions between cycles, so these jumps define the search space for Stage 3.

## Stage 3: GPU parallel local search

Run thousands of simulated annealing chains at once, each starting from a perturbed copy of the best string.

- Moves: reverse or swap route segments, re-route between cycles, splice in alternative cycle structures.
- The whole graph fits in GPU memory, so each chain can score moves very quickly.
- Periodically restart chains from the current best so good finds spread across the population.
- Log every new best string with its length and the run settings.

## Stage 4: AI-guided search

Use AI to improve how the search chooses moves, not to write strings directly. Two routes, which can run side by side:

- **Evolved heuristics (FunSearch / AlphaEvolve style):** a language model writes small heuristic functions, such as which transition to try next or how to score a partial route. The Stage 3 harness runs each one, and the best are fed back for refinement.
- **Learned guidance:** train a small network, such as a graph neural net, to score which transitions or moves look promising. Use reinforcement learning with string length as the reward, and let its scores replace random move selection in the annealing chains.

## Hardware and tooling

Develop on the local RTX 3060 Ti; move to rented cloud GPUs only for long runs once the search is proven.

- **Local:** the 3060 Ti's 8 GB is ample for the 5,040-node graph, and iteration costs nothing.
- **Cloud:** rent larger GPUs for burst runs after the search reliably rediscovers the 5,906 string.
- **Framework:** PyTorch, holding all chains as one batched tensor and scoring moves as vector operations. It keeps the search and the machine learning in one codebase.
- **Performance fallback:** annealing is branchy and per-chain, which PyTorch handles less efficiently. Move hot spots to Triton or Numba CUDA kernels if throughput stalls.

## Milestones

- [ ] Evaluator verifies Egan's 5,906 string
- [ ] Overlap graph built and route-to-string converter working
- [ ] Egan's string decomposed into cycles and costed jumps
- [ ] GPU annealing runs on the 3060 Ti
- [ ] Search rediscovers a 5,906 string unaided
- [ ] AI-guided heuristics plugged into the search
- [ ] Long cloud runs targeting fewer than 5,906 characters
