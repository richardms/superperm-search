# The published capacity tables, and what they add

Jakub Halfar's proof of $L(7)\ge5901$ uses tables of how many rows fit for a given number of holes. This note compares them with the limits in [the report](README.md) and uses them in two searches. It answers [issue #12](https://github.com/richardms/superperm-search/issues/12).

**Source.** [jhalfar/superpermutations at 507371d](https://github.com/jhalfar/superpermutations/tree/507371d10375cd0906c3b0c0033f22a81136dd7b/proofs/n7_5901), Apache License 2.0, files `table/capD.txt` and `table/capD_r.txt`. [published_capacity.csv](published_capacity.csv) holds the same numbers in one table. Column `fours_s` bounds the rows of an open chain with $s$ joins of shift four. Column `ring` bounds a closed piece without fours and is an exact maximum for 0 to 63 holes. An entry of 1 there means that no ring of two or more rows exists.

**These are computed inputs.** They rest on the searches listed in `PROOF_5901.md`, sections 0.3 and 1.2. That proof is not a Lean theorem, and several of its searches have been run by one program only. Every exclusion below depends on the chain row `fours_0`.

## Comparison

In the report's letters a block of $k$ rows and $h$ holes has $8m-43k=5k-8h$ and $U=2k-3h$.

| Limit in the report | Against the tables |
|---|---|
| Ceilings on $8m-43k$, 1 to 95 rows | The table is stronger at 47 lengths and equal at 48. It implies every ceiling. |
| The same with the ceilings 20, 14 and 13 on $U$ for positive total excess | The table is stronger at 10 lengths and equal at 35. The report is stronger at 50, all from 46 rows up. Those ceilings hold only inside a feasible mixed order. |
| Largest $B$ at 5,904 for $X=0,\ldots,6$ | The table allows 30, 27, 24, 18, 16, 10, 4. Main paths exist up to 30, 27, 24, 18, 12, 6, 2. |
| Largest $B$ at 5,903 for $X=0,\ldots,6$ | The table allows 23, 20, 14, 9, 11, 7, 1. The queue reaches or passes each of these. |
| 601 mixed profiles | 11 are beyond the table. All 11 were already excluded. Nine open profiles are exactly at it. |
| 662 ordinary companion options | None is beyond the ring row. 141 are exactly at it, with 14 different $(t,h)$. |
| 93 single-four companion options | None is beyond the chain row. Three are exactly at it. |

## In the all-complete replay

`replay --capacity` adds the table to the suffix limits. A five is treated as a split into two chains. Every ending, maximum and checksum stays the same.

`--shift` adds Rule JS of `PROOF_5901.md`, section 3.3. Suppose a row stops at mark $q$ and the next row starts in the class that would have continued it. Moving that class to the end of the first row keeps the classes, rows, holes, joins and both ends. So such a next row needs trying with one mark only. The move raises one prefix score and leaves the others, so it respects the orientation cuts. Endings then stand for class sets, and their number can fall.

| Group at 5,904 | Prefixes | With `--capacity` | With both | Endings |
|---|---:|---:|---:|---|
| $X=1$, $B=25$–$27$ | 1,969,404 | 1,852,278 | 1,545,901 | 74, then 74 |
| $X=2$, $B=21$–$23$ | 2,260,716 | 1,809,329 | 1,598,327 | 42, then 42 |
| $X=0$, $B=24$–$31$ | 37,824,839 | 37,824,839 | 25,445,517 | 11,161, then 9,249 |
| $X=4$, $B=9$–$11$ | 41,415,125 | 34,843,803 | 31,072,210 | 366, then 362 |

The union maximum is unchanged in all four, and there are no leads.

## Companions first

An ordinary companion with $t$ rows and $h$ holes can be listed completely in seconds. Cut the cycle after a maximum of $t\cdot(\text{holes so far})-h\cdot(\text{rows so far})$. Every prefix then has $t\,h_i\le h\,i$, and the rest is an open chain, which the table bounds. With the shift rule the 21-row, 14-hole companions take 20,654 prefixes.

[fixed_companion.cpp](fixed_companion.cpp) then fixes one companion $C$ and tries every main path without fours, for all open $B$ at once. A prefix of the main is dropped when one of these fails.

* **Rows and holes.** The remaining rows must fit in the remaining holes by the table.
* **Direction.** An ordinary run has $8m-43k\le43$ by the table. So one direction has every prefix in its first half at $(J-43)/2$ or above. The companion list contains the reflection of each companion, so both directions are covered.
* **Incidence.** The main and $C$ share at most one class. A complete support counts only if it meets each of them at most once.
* **Room.** Seven complete pieces have 203 children, and at most one lies on $C$. The eligible supports must offer 202 classes outside the main and $C$.
* **Suppliers.** Every other class needs an eligible complete support, an eligible pure loop if $B>0$, or a remaining mark of the main.
* **Forest.** Some seven eligible supports must form a forest with $C$ and the main prefix. The last seven found are tried first. A search over 20,000 steps keeps the branch.

A main path that reaches its full length is printed as a lead. The options have $x=y=0$, so this covers Stage 8 with an ordinary companion.

### Result

No main path fits beside any of these companions. Each run covered all 5,040 starting marks. "Companions" counts the lines printed by `rings`.

| $t$ | $h$ | Companions | Main rows $r$ | Options | Prefixes kept | Leads |
|---:|---:|---:|---|---:|---:|---:|
| 30 | 20 | 7 | 57–67 | 11 | 2,259,003,585 | 0 |
| 31 | 21 | 4 | 57–66 | 10 | 584,877,251 | 0 |
| 31 | 22 | 9 | 60–66 | 7 | 473,354,514 | 0 |
| 32 | 23 | 12 | 60–65 | 6 | 253,255,936 | 0 |

That is **34 of the 755 options**, and the only options of **two of the 173 profiles**, $(r,G)=(66,3)$ and $(67,2)$ in Stage 8. The profile $(65,4)$ keeps one option, $(t,h)=(32,22)$. The profile $(64,5)$ keeps two, $(32,22)$ and $(33,23)$.

The runs used a working version of the program with the same tests. The version here gives the same prefix counts on the part of the 31-row, 21-hole case that both have run. The full runs have not been repeated by an independent program.

These options stay in [mixed_options.csv](mixed_options.csv). Removing them is a separate decision, best taken after an independent run.

## Replay

```sh
c++ -O3 -std=c++17 docs/n7_restrictions/fixed_companion.cpp -o fixed_companion
python docs/n7_restrictions/published_tables.py --binary ./fixed_companion
T=docs/n7_restrictions/published_capacity.csv
./fixed_companion $T rings 31 21 > rings_31_21.txt
./fixed_companion $T mains 31 21 "66 65 64 63 62 61 60 59 58 57" 0 1 < rings_31_21.txt
```

The last two arguments select a part, so `0 24` to `23 24` split the work. The second command also checks the main search against a plain enumeration on short runs, where 2 of 13 class sets leave room for seven complete pieces.
