# Checking dense companions and Stage 7 peaks

Both replays start from the [incidence tree and mixed-family budget](README.md#the-mixed-family) at 5,904. They assume seven complete pieces in addition to the companion. The two tests neither prove that this family occurs nor determine the minimum length.

Compile from the repository root. On Windows use the corresponding .exe paths.

~~~sh
c++ -O3 -std=c++17 docs/n7_restrictions/replay_rings.cpp -o rings
c++ -O3 -std=c++17 -pthread docs/n7_restrictions/peaks.cpp -o peaks
~~~

## Dense rings

Run the complete [#3](https://github.com/richardms/superperm-search/issues/3) check or just the last case.

~~~sh
./rings docs/n7_restrictions/ring_prices.txt
./rings docs/n7_restrictions/ring_prices.txt --sixteen
~~~

[The enumerator](replay_rings.cpp) constructs all marks, rotation classes, insertion circles and complete supports. For a companion of $t$ rows, $h$ holes and excess $y$, it tests the union of $g=2t-3h-15y>0$ and $J_c=5t-8h-33y\ge0$. Charge each exceptional join to its outgoing row. Cutting after the last minimum gives strictly positive prefixes for the first test and nonnegative ones for the second. Omitting the final outgoing charge on an open prefix can only help.

Relabel the first mark to 1234567. Try each row length and every nontrivial reordering at shifts three and four. The identity stays in the same rotation class, which the tree forbids. The search checks open maxima 24 and 43. A first shift of at least five would leave at most $24-30+2<1$ or $43-66+5<0$ after the next row, and cannot close directly either. Every closure must return to the exact first mark. Minimise the relabelled mark list over all cyclic starts and both orientations, reflecting a mark by reversing its last six letters.

| Disposition | Types |
|---|---:|
| Fewer than 203 possible child classes outside the ring | 960 |
| Insufficient capacity by insertion-circle weights | 450 |
| Maximum open gain below the price threshold | 53 |
| Fixed 16-row ring fails the main-path test | 1 |
| Complete piece | 1 |
| Ten-row exceptions | 2 |
| Total, including one extra nonpositive-$g$ type | 1,467 |

For the second test, put zero weight on the ring and at most 6,144 on each insertion circle. Root at the ring. Give the seven complete pieces the seven largest eligible sums over 29 children. All other rows and pure loops together supply at most $(97-t-y)6144$. The optimiser only suggests weights. The verifier checks every bound with integers.

### Why the price test works

Contract the prescribed ring to one group. Each other piece visits distinct groups. With the dummy edge omitted, the cost $C$ of a piece is its mark count plus $\sum(w-2)$ over its ordinary edges, including every actual join. The order has total cost $5904-5045=859$. Subtract the ring's $6t-h+t+y$ to get the remaining budget $D$.

[The 54 price vectors](ring_prices.txt) are certificates from the earlier integer-price calculations, relabelled to the canonical representatives. Each line gives $t,g$, then 720 class prices in lexicographic order of the rotations starting with 1, then the contracted group's price. Absorbed entries must be zero. Lines follow canonical mark-string order among the types reaching this test. Their validity is checked directly, so replay requires no solver.

Use fee $F=50000$. Root the contracted tree at the main. Each group is counted once, on the main or as a child of a closure. The main gain is $\sum_{\rm main}p-FC_{\rm main}$. Each closure has loss $FC-\sum_{\rm children}p$, bounded below by discarding its cheapest possible parent. The verifier checks that all eligible pure loops have nonnegative loss. The main must therefore reach

$$
T=\sum_{\rm groups}p-FD+\text{sum of the seven smallest eligible complete losses}.
$$

A shortest segment attaining $T>0$ has positive proper prefix gains including the outgoing surcharge. Otherwise deleting a prefix leaves a shorter qualifying segment. The same argument applies to any positive maximum. The search checks that no retained gain exceeds $3F$, so a shift of five or more cannot preserve strict positivity. The 27-row and 33-row witnesses have maxima 112,378 and 89,099 against thresholds 166,203 and 201,827 respectively.

### The 16-row exception

[The extension check](case16.hpp) uses 633 groups and $D=755$. Here $T=97024$ and the maximum segment gain is $M=117191$. Since $2M-3F<T$, even a shift of five between two maximising segments cannot work.

Choose the shortest suffix of a qualifying main still reaching $T$. Its proper prefixes including outgoing surcharges are positive. The code generates a superset of these suffixes, discarding those which still qualify on deleting just their first mark. Four relabellings preserve the forbidden marks and group prices. The verifier restores all images of the prefix bounds before extending backwards.

For each possible next mark, record the largest nonnegative gain of a preceding segment including the surcharge to that mark. Dropping nonpositive initial sections shows the forward search suffices. Disregarding collisions with the rest of the main only enlarges this upper bound. Prepend marks until even this bound cannot reach $T$ or 430 marks are present.

For $B$ pure loops, the main needs $m=430-5B$ marks and $C=510-6B$, so $6m-5C=30$. Of 56,434 saved suffixes the search obtains 95,312 threshold readings, including 4,237 satisfying this identity. Recompute the seven cheapest eligible losses after excluding supports hitting the main twice. Only 94 readings remain. Their maximum union outside the main is 175 groups, below 203. These traversal counts can include repeated descriptions.

## Stage 7 peaks

This section describes the high peaks in the 21 December catalogue. The [combined replay](mixed_current.md#why-the-peak-range-is-exhaustive) also covers peaks 10–14 and excludes all three lengths at this score.

The [#5](https://github.com/richardms/superperm-search/issues/5) search concerns $G=4$, $x=1$ and $r=74,83,95$ in that catalogue. The target before charging the four is 19. The aim of this part is to exclude a larger outward peak $a\ge15$.

~~~sh
python docs/n7_restrictions/check_peak_jobs.py
./peaks --sample
./peaks
./peaks --historical
~~~

* The [Python check](check_peak_jobs.py) expands the [21 December job records](peak_jobs.txt) and checks all 90,942 seed and join pairs, counters, sample and digest. A ledger audit alone cannot establish that a traversal was exhaustive.
* [The C++ search](peaks.cpp) regenerates every seed and the tree of ordinary continuations. The sample executes five jobs including two starting with the 20-row witness. It checks 155 endpoints, of which ten reach the weight test. It cannot establish the full exclusion.
* The default full search tests the three lengths without the earlier one-four segment bounds or end-row restriction. Any surviving reading causes failure.
* Historical mode also checks lengths 65, 68 and 71. It uses the earlier segment bounds in `setupBounds` and requires full physical end rows. It checks the original 38,472,975,505 continuation visits, 3,422,694 endpoints and 2,019,970 eligible endings. Adding **--sample** checks 1,482 endpoints and 693 eligible endings instead.

### Coverage of the search

1. Every ordinary block of positive score has a suffix at least as good with strictly positive prefixes. Enumerate these suffixes up to 95 rows. Check insertion-circle weights from score 12 upwards and fail if any score above 20 survives. Running maxima over lengths up to $k$ bound any remaining ordinary block of at most $k$ rows.
2. On the side with the larger peak take the shortest segment from the four reaching that peak. Reading it back towards the four gives strictly positive prefixes. The catalogue contains 3,954 possible starts scoring 15–20, including the all-`321` chain `66664666466646646666`. Try all 23 four-joins per start. The code checks the 19,068 jobs partition these choices before selecting any sample.
3. Extend the other side outwards. Its running score cannot exceed $a$, so the combined score cannot exceed $2a$. Restoring the omitted rows of the first side can never give a positive cumulative gain. Switch to restoration at every possible far end with combined score at least 19, including the first crossing. Check the exact target at each permitted length.
4. If a direction must regain a deficit $d\ge3$, the first crossing gains $d$ or $d+1$. Its reversed prefixes score at least one or two respectively, since each earlier sum was below $d$. Look up these reversed continuations with the joins inverted. Where the tree is truncated, restart with the remaining deficit.
5. At any partial block of $n$ rows there are at most $131-n$ other row units. [Checked weights](weights.hpp) bound what those units can cover, reserving the seven cheapest complete losses when applicable. A row extension uses one unit and removes the weight of its newly covered classes. Failure on a partial block rules out every extension of it.

With both peaks at most 14, the final scores summing to 19 must each lie in 5–14. At least one reaches 10. This conclusion uses the Stage 7 search even when one side has fewer than 46 rows.

### Adjusting the CPU load

The peak search starts with two workers by default. To allow up to ten but start with two, create a text file containing just the digit 2 and run the following command.

~~~sh
./peaks --threads 10 --workers-file workers.txt
~~~

Edit the file to any integer from 1 to 10 while the jobs run. The initial catalogue uses one worker. During job processing the pool checks the file roughly once a second at safe points. Missing, malformed or out-of-range edits leave the current setting in force. This controls the verifier only. It does not change the separate mixed CPU search or GPU worker.
