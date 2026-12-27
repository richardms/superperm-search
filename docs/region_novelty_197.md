# Stored words can have several spelling routes (issue #197)

Codex, 27 December 2026. This is a standalone helper and regression for
the proposed exact region novelty search, **not** its solver integration or
a new search result.

## The distinction

The region model partitions a Hamiltonian permutation order into fixed
fragments and freed singleton permutations. Each tour of the fragments
gives a word by appending minimum overlaps. A given word can contain
several occurrences of the same permutation. Thus its first-occurrence
order is not necessarily the only tour that spells it. The exact
broken-step/vertex-cover test of #194 is a statement about a *specified
target order*, not all orders that spell one target word.

A clause blocking the exact joins of the first-occurrence order can miss
a different tour giving the same stored word. This could falsely label a
returned word as new; it cannot make an otherwise sound UNSAT answer
incorrect (missing a blocking clause only enlarges the model).

## Concrete seven-symbol example

The already stored `data/known/5905/7-5905-060.txt` has 5,040 different
permutation windows. Three permutations each occur twice (zero-based
positions of the window starts):

| Permutation | Occurrences |
|---|---|
| 6234517 | 294, 301 |
| 7154236 | 5515, 5522 |
| 6542317 | 5687, 5694 |

There are exactly eight Hamiltonian minimum-overlap orders spelling
this labelled word. Selecting the second occurrence of 6542317 rather
than its first moves it six places in the route. Three source edges
break: 7165423→6542317, 6542317→5423176 and 7654231→4231756.
Freeing the two 1-cycles 1654237 and 1765423 (rotation names) lets
both orders be expressed by the same fixed fragments with join cap 4.
Blocking just the first-occurrence tour therefore leaves a distinct
legal tour yielding exactly the same 5,905-letter word. The regression
does not assert that this particular two-cycle set is a region of
Claude's planned connected sweep.

## Exact helper

`superperm/region_novelty.py`:

- `spelling_routes(word, n)`: exhaust all choices of one occurrence
  of each permutation, sort by increasing start position, and retain
  those starting at 0, ending at len(word)-n, with consecutive gaps
  equal to the minimum overlap weights. Any spelling tour must select
  such windows: each appended permutation ends at a strictly later
  position. Conversely these conditions reconstruct precisely the
  input word, so every retained order is a valid spelling. The
  product of multiplicities is only eight in the example; for words
  with many repeats it may be large. A partial generator traversal
  alone is never a completeness certificate.
- `fragment_order(route, fragments, max_join)`: apply the exact
  fixed-fragment and join-cap tests to a specified spelling. Retained
  internal edges do not need to meet the join cap; only inter-fragment
  edges do.
- `blocking_edges(order)`: include the dummy start/end arcs in
  the selected tour. For each reachable archived spelling, negate all
  these arcs' SAT literals together in **one** clause (an already
  pruned arc means the tour is already impossible). Blocking any
  proper subset of its arcs could exclude other strings.

Generate the variants once per labelled stored word before applying
renamings, or transform each variant equivariantly under symbol
renamings and reversal. Do not filter on first-occurrence shared steps
alone: apply a safe filter to each candidate spelling. Reversal
reverses the order and each permutation; relabelling acts on each
permutation. The solver must compare reconstructed words against the
actual canonical archive before reporting novelty. An alternative to
pre-enumerating variants is to lazily block the exact tour whenever it
produces an archived canonical word and repeat the solve. Either
strategy should keep timeouts explicitly undecided. A found
unarchived word needs direct length/coverage and canonical-archive
checks; a no-result proof is scoped to the fixed fragments and join
limit and not a global exclusion.

A useful held-out control is to remove a *word equivalence class* from
the blocked archive, not one route. Where a held-out spelling is
reachable, an exact search must return a novelty (not necessarily that
word if still other novel words exist). Elsewhere a result need not
be UNSAT unless all other reachable words are covered by the archive.
Record distinct canonical words rather than route variants.

## Checks

`python -m pytest -q tests/test_region_novelty.py` exhaustively
compares all 720 Hamiltonian orders at n=3 by rendered word, checks
fixed-fragment reachability against all node orders and all permutation
orders in an example, verifies the exact directed blocking clauses,
and checks all eight spellings and the two-cycle cap-4 witness above.
No corpus additions, search queue changes or new seven-symbol
exclusions.
