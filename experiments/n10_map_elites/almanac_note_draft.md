This word ties [W-0483](https://superpermutations.com/w/W-0483). It is a different word: its selection of rows shares at most about 4,200 of 5,040 rows with that of W-0483, under any relabelling or reversal we tested.

**What it builds on.** The model is Jay Pantone's construction (the 43/80 and 3/5 bounds): fix two symbols, choose at most one row for each of the 5,040 loops on the other eight, and join the closed trails. The kind of starting pattern comes from Andrei Teodorescu's [W-0479](https://superpermutations.com/w/W-0479): 52 closed walks (36 of 112 rows and 16 of 63) under a symmetry group of order 24, with row charge 2,688. Bruno Bucciotti's [W-0482](https://superpermutations.com/w/W-0482) and W-0483 showed that local changes to such a pattern can reach four closed trails.

**How it was found**

1. We listed closed walks made of a repeated unit, and used an exact solver (OR-Tools CP-SAT) to find every way to cover the 5,040 loops with those two types of walk under that group. There are exactly four. One is the pattern under W-0483. This word comes from another.
2. A MAP-Elites search started from the new pattern. It keeps the cheapest selection for each number of trails, and changes it by small swaps, by round trips that join many walks at once, and by crossing two selections. Within 13 minutes on two processor cores it reached row charge 2,832 with four closed trails.
3. A separate search joined the four trails at a cost of 3 extra letters: 4,032,007 + 2,832 + 3 = 4,034,842.

The word was checked by two separate programs, which both found all 3,628,800 permutations.

**Tools and AI.** The search ideas, the programs (C++ and Python) and this note were made with Claude (Anthropic), in a project directed by the submitter.
