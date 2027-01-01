# Seven, eight and nine symbols: plans and their joining (1 January 2027)

[Issue 355](https://github.com/richardms/superperm-search/issues/355). Programs: [`experiments/nine_symbols`](../experiments/nine_symbols/README.md).

The best strings of eight and nine symbols (46,173 and 408,689 letters) follow Jay Pantone's construction. It has two steps.

1. **A plan.** With K = n − 2 letters there are (K − 1)! cyclic orders, here called *loops*. Every loop gets one *row* or none. The rows
   form closed walks and cost Q letters together. A loop without a row is a *ring*.
2. **A joining.** The plan falls into closed pieces, and J extra letters make one string of them.

The length is n! + (n − 1)! + (n − 2)! + n − 3 + Q + J. The records have Q + J = 88 (64 + 24) at eight symbols and 443 (386 + 57) at nine.

Question: does a search that really joins its plans find 46,172 or 408,688?

## Results

- **No shorter string, but 27 new ones of 408,689 letters**, in [`data/corpus/n9`](../data/corpus/README.md). Each holds all 362,880
  permutations. They differ from each other and from the seven published ones, also after renaming and reversal.
- **They use two plans, and both were known.** One has 28 pieces of walks and 16 rings (W-0279, W-0281, W-0282), the other 22 and 22
  (W-0270, W-0280, W-0283, W-0391). Our search reached both by itself from a simpler plan. So these are ties, not a new construction.
- **The three best strings of this construction now come from nothing**, without any string or plan as a start:

| n | length | plan | how |
|---:|---:|---|---|
| 7 | 5,907 (the record is 5,905, by another construction) | Q 20, J 3 | a few seconds, no symmetry asked for |
| 8 | 46,173, the record | Q 64, J 24 | under a second with a symmetry group of four renamings, then the joining |
| 9 | 408,689, ties the record | Q 386, J 57 | half a minute: a plan with eighteen symmetries (Q 396), then only one of them is kept, then the joining |

## A plan as a picture

Put the loops at the corners of a surface. Two loops are neighbours if two letters side by side change places. One letter that travels
round the six others makes a hexagon. With nine symbols the surface has 720 corners, 2,520 edges and 840 hexagons, seven of them at every
corner.

A closed walk goes along the edges, and its cost depends only on how it turns at each loop:

| turn | sharp left | straight back | sharp right | the others |
|---|---:|---:|---:|---:|
| letters | 0 | 1 | 2 | 3 to 6 |

- Good plans turn sharply nearly everywhere. The record's plan has 516 sharp left turns, 178 sharp right turns and 10 rows of cost 3.
- **A walk with sharp turns only falls into gcd(n − 3, left − right) pieces.** At nine symbols that is two or six, because every closed walk
  has an even number of rows. At eight and ten symbols (n − 3 = 5 and 7) it can be one. So with nine symbols even a single walk through all
  loops would leave something to join.
- Six sharp left turns go round a hexagon. This costs nothing but leaves six pieces, like six rings.

## The family of the record

Both plans, and all other good ones we have, contain the same **core**: nine closed walks of 32 rows with the row lengths 5 7 7 5 7 7 7 7, four
times round. They cover 288 loops for 144 letters. Two symmetric plans fill the other 432 loops:

| plan | Q | pieces of walks | rings | quick guess of Q + J |
|---|---:|---:|---:|---:|
| `simple396` | 396 | 72 | 0 | 492.0 |
| `simple360` | 360 | 54 | 36 | 492.9 |
| the two record plans | 386 | 28 / 22 | 16 / 22 | 454.2 / 456.6 |

Nine renamings leave the two symmetric plans as they are, and nine more if the string is also read backwards. **Both plans of the record
still have one of these mirror symmetries.** It swaps two pairs of letters. Searching with this one symmetry alone, the record's plan comes
out of the plan with Q 396 in about every second try of three seconds. In these steps a chain of exchanged rows joins most pieces for almost
nothing. The quick guess counts 1.25 letters for a small piece, .15 for a large one, 1.65 for a ring, and 1.3 more for a ring without a
neighbouring ring. For the good plans it comes out 4 to 14 above the real Q + J.

## The cheapest cover leaves 48 single rings

Closed walks can cover 672 loops for only 336 letters. The other 48 loops are always the same set up to renaming: **the 48 seven-cycles of
a group of order 168**, the symmetries of a Fano plane. No two of them are neighbours, and no hexagon has two. Every round of letters that ties
pieces stays in one hexagon, so each of these rings costs about three letters. One such plan joined for real needed 162 letters, 498
together. If the rings could be tied for 1.3 letters each like other pieces, the total would be near 400. So a cover that is
almost as cheap, with its rings side by side, would beat the record. None has turned up.

## What was searched at nine symbols

The quick guess of the record's plans is 454.2 and 456.6, so a plan that could beat them should come near that.

| search | extent | best |
|---|---|---|
| exchanges round the record's plans; every plan with a low price joined for real (`sample`, `flood`) | 538 plans | Q + J = 443 for the two known plans only, then 445 and 446 |
| the same with the record's mirror symmetry kept (`flood --group 3420156r`) | 15,000 plans priced | 443, the same two plans |
| plans from nothing under a symmetry (`cool --group`) | 80 groups of renamings, 145 groups that also read backwards | 317 different starts with a quick guess from 482.0 to 575; the record's family starts at 492.0 |
| these starts released under each of their smaller symmetries | 223 runs from the best of them, 308 from older ones | the record's family reaches 454.0, every other family stays at 473.9 or more |
| cheap closed walks packed side by side | 278 walks of up to 348 rows | 672 loops for 336 letters, always with 48 single rings |
| the gaps round symmetric sets of cheap walks filled | 1,364 of 5,298 sets | 485.4 |
| plans of other families joined for real | 133 plans | 462 |

## The joining

Everything is a string of letters: the pieces, closed rounds of 6, 7 or 8 letters, and one open string. Two strings can be crossed over where they
share letters (the head of `joiner.hpp` lists the places). A program changes the rounds one at a time and cools; the open string for the
parts that are left is then found by trying nearly all strings (at seven symbols 599 of 600 were as short as an exhaustive search finds). Every
result is built as a string and all its permutations are counted.

- A round of seven letters ties at most seven pieces, one of eight letters at most eight. With 44 pieces J cannot be far below 50, and the record
  needs 57.
- Joining the plans of the published strings again gives their J or less. For W-0239's plan (Q 399, J 47) this took about a hundred times the
  usual effort; the usual one ends at 48. So a single joining can miss the last letter.
- At eight symbols the record's joining is a single open string of 24 letters without any round. The cooling misses it. A beam search
  over open strings of width 50,000 finds it in most tries; a width of 300,000 finds none of 23 letters.

## Limits

- The quick guess decides which plans get joined. It can be off by several letters, so a good plan with an unusual joining may be missed.
- Nothing here is a proof. The searches round the record's plans find no further plans of that price, but they do not show that 442 is
  impossible.

## Credits

Jay Pantone (the construction, W-0202), Stefan Djokovic (W-0206), Tholsh (W-0078, W-0237), Jakub Halfar (W-0239, and W-0245 with the plan of 22
and 22 pieces), William Echols (W-0267, W-0270), Youhua Li (W-0279 to W-0283, the plan of 28 and 16 pieces among them) and hchc12399 (W-0391), all
from the [Superpermutation Almanac](https://superpermutations.com), CC BY 4.0.
