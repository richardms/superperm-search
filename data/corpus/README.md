# Corpus of superpermutations

Every superpermutation our experiments found and wrote down, for training models and for comparison, with the
technique that made it: 309,120 different ones of seven symbols, 39,061 of eight, 27 of nine, 165 of ten and 30 of
eleven, up to 2 January 2027. "Different" is up to renaming the symbols and reading backwards.

| Symbols | Letters | Strings |
|---|---|---:|
| 7 | 5,905, the record length | 21,999 |
| 7 | 5,906 | 86,738 |
| 7 | 5,907 | 78,744 |
| 7 | 5,908 | 13,024 |
| 7 | 5,909 | 30,477 |
| 7 | 5,910 | 57,820 |
| 7 | 5,911 | 19,161 |
| 7 | 5,912 | 891 |
| 7 | 5,913 to 6,270 | 266 |
| 8 | 46,173, the record length | 39,060 |
| 8 | 46,174 | 1 |
| 9 | 408,689, ties the record | 27 |
| 10 | 4,034,841, ties the record of 31 December 2026 | 164 |
| 10 | 4,034,842, tied the record before that one | 1 |
| 11 | 43,929,494, ties the record | 30 |

None is shorter than a record. Of the strings of 5,905, seven are among the 98 older published ones, of which the
others stand in `data/known/` or by name in `data/cross_finish/`. The rest are the family of a string that Julien Launay published on
31 December 2026 ([W-0500](https://superpermutations.com/w/W-0500), CC BY 4.0). The 164 strings of 4,034,841 use a "hook",
which ties two pieces of one closed walk without extra letters. We learned it from Andrei Teodorescu's record string of that
length ([W-0512](https://superpermutations.com/w/W-0512)). The 30 strings of 43,929,494 start from the regular plan inside
another string of Teodorescu's, [W-0394](https://superpermutations.com/w/W-0394).

There are two parts:

- **The [first part](#the-first-part)**: 7,682 strings of seven symbols up to 5,912 letters, as text, gathered until
  28 December 2026 and closed since. They are in `first_corpus/` and `gathered/`, and `index.jsonl` has one line for each.
- **The [packed part](#the-packed-part)**: everything since, and the longer strings and the swap variants left out before.
  One packed file for each technique in `n7/`, `n8/`, `n9/`, `n10/` and `n11/`, listed in `collections.json`.

So no file `strings_<length>.txt` here holds all strings of its length: as text those of 5,906 letters alone would take
512 MB, and GitHub refuses files over 100 MB. This writes out every string of one length, from both parts:

```
python experiments/gather_corpus/bulk.py length 5905 > strings_5905.txt
```

# The first part

| Files | Strings | What |
|---|---|---|
| `first_corpus/strings_<length>.txt`, `first_corpus/corpus.jsonl`, `first_corpus/kernels.jsonl` | 2,876 | The first corpus, made by `superperm/corpus.py` on 6 and 7 December 2026 from published strings. Older tools and tests read these files as they are, so nothing was added to them |
| `gathered/strings_<length>.txt` | 4,806 | Every string our later experiments found, up to 5,910 characters: 3,402 gathered on 26 December 2026 and 1,404 on 28 December by `experiments/gather_corpus/gather.py`. New strings go into the packed part, so line numbers stay good |

The five gathered strings of 5,905 are published ones that the annealer
came back to.

## Which technique made which string

The gathered strings, in the order of `technique` in the index. "Published" counts the strings that other
people had already put in the [superpermutators collection](https://github.com/superpermutators/superperm)
(commit 1922a34, its two archives of 5,907 included) or among the 98 published strings of 5,905. We found them again without knowing. "Families" are
groups of similar structure, explained below.

| `technique` | How | Issue | 5,905 | 5,906 | 5,907 | 5,908 | 5,909 | 5,910 | All | Published | Families |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `half_refill` | Half of a known string taken out and refilled by an exact search |  |  |  | 1 |  |  |  | 1 |  | 1 |
| `pantone` | Pantone-type construction rebuilt for seven symbols |  |  |  | 1 | 4 | 5 | 15 | 25 |  | 1 |
| `annealer_harvest` | Whole-string annealer started from a known string, keeping the good strings it passes | [49](https://github.com/richardms/superperm-search/issues/49) | 5 | 119 | 74 | 161 | 369 | 596 | 1,324 | 6 | 4 |
| `record_plus_tail` | Main path of a published 5,905 string with a short tail added, finished with loops | [50](https://github.com/richardms/superperm-search/issues/50) |  | 70 |  |  |  |  | 70 |  | 1 |
| `symmetric_annealer` | Whole-string annealer from nothing, with a symmetry built in | [54](https://github.com/richardms/superperm-search/issues/54) |  |  |  | 37 | 7 | 6 | 50 |  | 34 |
| `symmetric_chains` | Closed chains of rows with exact rotational symmetry, finished with symmetric loops | [48](https://github.com/richardms/superperm-search/issues/48) |  |  | 3 | 32 | 4 |  | 39 |  | 31 |
| `symmetry_group` | Finishes with a prescribed group of symmetries | [95](https://github.com/richardms/superperm-search/issues/95) |  |  | 1022 |  |  |  | 1,022 | 32 | 437 |
| `mirror_pairs_many_orders` | Mirror pairs again, with one or two symbols barred from looping and many random orders | [86](https://github.com/richardms/superperm-search/issues/86) |  |  | 354 |  |  |  | 354 |  | 140 |
| `four_loop_flip` | Four loops of a finish exchanged for four others that bring in the same 1-cycles | [73](https://github.com/richardms/superperm-search/issues/73), [86](https://github.com/richardms/superperm-search/issues/86) |  | 96 | 74 |  |  |  | 170 | 87 | 32 |
| `mirror_pairs` | Mirror-symmetric main path finished with loops in mirror pairs | [70](https://github.com/richardms/superperm-search/issues/70) |  | 11 | 121 |  |  |  | 132 | 4 | 78 |
| `complete_list` | Every finish of a main path listed by an exhaustive search | [73](https://github.com/richardms/superperm-search/issues/73) |  | 70 |  |  |  |  | 70 |  | 1 |
| `crossing` | Two finishes of one main path crossed | [73](https://github.com/richardms/superperm-search/issues/73) |  | 63 | 2 |  |  |  | 65 | 3 | 4 |
| `carry_over` | One end of a known main path changed and its finish carried over | [75](https://github.com/richardms/superperm-search/issues/75) |  | 4 | 24 |  |  |  | 28 | 4 | 9 |
| `freed_region` | Part of a finish freed and every completion listed | [73](https://github.com/richardms/superperm-search/issues/73) |  | 9 | 9 |  |  |  | 18 | 5 | 9 |
| `one_line_rule` | The one-line rule behind Egan's 5,908: each step decided from the current permutation alone | [47](https://github.com/richardms/superperm-search/issues/47) |  |  |  | 5 |  |  | 5 |  | 1 |
| `one_change` | Main path of a 5,905 string with one join changed, finished with loops | [112](https://github.com/richardms/superperm-search/issues/112) |  | 14 |  |  |  |  | 14 |  | 1 |
| `whole_3cycles_flip` | Four-loop flips of the strings with two whole 3-cycles | [112](https://github.com/richardms/superperm-search/issues/112) |  | 7 |  |  |  |  | 7 |  | 1 |
| `whole_3cycles` | Two whole 3-cycles hung on a mirror-symmetric main path in place of some loops | [112](https://github.com/richardms/superperm-search/issues/112) |  | 6 |  |  |  |  | 6 |  | 2 |
| `message_passing` | Loops chosen by message passing (belief propagation) with a beam search | [130](https://github.com/richardms/superperm-search/issues/130) |  |  | 1 |  |  |  | 1 |  | 1 |
| `crossed_loops` | Two loops that meet the rest in more than one place | [117](https://github.com/richardms/superperm-search/issues/117) |  |  |  | 1 |  |  | 1 |  | 1 |
| `edge_assembly` | Genetic algorithm: pieces of one known string put into another (edge assembly crossover) | [178](https://github.com/richardms/superperm-search/issues/178) |  | 87 | 217 | 20 |  |  | 324 |  | 19 |
| `price_walk` | Walk from a published 5,905 by exact re-solves of regions, at a price that pays for fewer rows | [140](https://github.com/richardms/superperm-search/issues/140), [226](https://github.com/richardms/superperm-search/issues/226) |  | 160 | 162 | 186 | 150 | 148 | 806 |  | 1 |
| `symbol_reinsert` | One symbol taken out of the record and put back with one copy more | [182](https://github.com/richardms/superperm-search/issues/182) |  | 91 |  |  |  |  | 91 |  | 1 |
| `region_walk` | Walk from a known string that re-solves one region after another at equal length or one letter up | [194](https://github.com/richardms/superperm-search/issues/194) |  | 9 |  |  |  |  | 9 |  | 1 |
| `pantone_price_walk` | Price walk from a Pantone-type string, trading heavy joins for loops | [242](https://github.com/richardms/superperm-search/issues/242) |  |  | 27 | 32 | 15 | 6 | 80 |  | 1 |
| `pantone_kicks` | The Pantone-side price walks taken on by other regions, sideways steps and kicks | [247](https://github.com/richardms/superperm-search/issues/247) |  | 34 | 15 | 6 |  |  | 55 |  | 1 |
| `every_hop_descent` | Exact re-solves one letter shorter around strings of 5,908 in which every symbol hops | [238](https://github.com/richardms/superperm-search/issues/238) |  | 21 | 9 |  |  |  | 30 |  | 2 |
| `price_oscillation` | Price walk that first pays more for loops, then for letters again | [249](https://github.com/richardms/superperm-search/issues/249) |  | 1 |  | 5 |  |  | 6 |  | 1 |
| `forced_hop` | Region of a published 5,905 re-solved so that the symbol that never hops must hop | [233](https://github.com/richardms/superperm-search/issues/233) |  |  |  | 3 |  |  | 3 |  | 1 |

A string that several techniques found is credited to the first one, and the others stand in `also_found_by`
(453 strings). In the first corpus the techniques are `published` (87 seeds) and `more_trees` (2,789 strings: a
solver asked again and again for another set of loops on a known main path).

**How new they are.** `relation` in the index is

- `new`: a search made the string, and it was not stored here before (2,805 gathered strings, 44 of them published
  elsewhere). It can still be close to a known one: the 70 strings of `record_plus_tail`, the 70 of
  `complete_list` and all 806 of `price_walk` are in
  the record's family.
- `near relative`: made by small changes to one known string (1,973). Most are the annealer's harvest and the
  children of the genetic algorithm (`edge_assembly`).
- `re-reading`: the same loops as a stored string, with one end of the main path read another way (28).

**Loose spellings.** The corpus keeps strings as they were found. 157 gathered ones (153 of the annealer's harvest, two
of `edge_assembly`, one each of `every_hop_descent` and `pantone_kicks`) are one character or more longer than the order
of their permutations needs. Written tightly each gives a shorter string, named in `loose_form_of`, so none of them
counts as `new`. Of the 1,404 strings of 28 December four are loose: three spell published strings of 5,905, and
one a string of 5,906 that is here too. The other 1,400 are tight. Ten of the annealer's give strings (one of 5,906, three
of 5,908, six of 5,909) that stood nowhere; they are now in the packed part (`tight_forms`).

For a varied training set, take `new` only, or a few strings per family.

## Fields of `index.jsonl`

| Field | Meaning |
|---|---|
| `sha` | First 16 digits of the SHA-256 of the string in canonical form (`superperm.corpus.canonical`) |
| `length`, `file`, `line` | Where the string is. Lines count from 1 |
| `technique`, `how`, `issue`, `found` | What made it, in a word and in a sentence, the GitHub issue and the date |
| `relation`, `loose_form_of`, `also_found_by`, `published_as` | See above |
| `source` | The file the string was gathered from |
| `main_path`, `rows`, `value` | The main path in the notation of the [notes](../../README.md#words-that-the-notes-share), in the smaller of its two directions. `null` for 813 gathered strings that could not be read as a main path with loops |
| `tree` | `true` when the main path with the string's loops was built again and gave exactly this string |
| `whole_3cycles` | How many whole 3-cycles hang beside the loops (13 strings, `tree` is `false`) |
| `family` | Structure family |

**Families.** Two strings are in one family when a chain of strings links them in which each shares at least 75% of
its walked 2-cycles with the next, the measure of the [census](../../docs/structure_census.md). There are 733 in
the first part. The 1,404 strings of 28 December added none: 1,210 of them are in `record`, 141 in the Pantone family
`f8e4c1efb` and the rest in other families that were there. `record` holds the 5,905 strings and everything built close to them, `four_3cycles_5907` the
5,907 strings of the first corpus with the annealer's harvest around them, and `egan_5908` the strings around
Egan's 5,908. The others are named after the string found first. The same main path can occur in many families, so a
test that keeps main paths apart must also group by `main_path`.

## Making it again

```
python experiments/gather_corpus/gather.py [--project-files DIR] [--public CLONE]
python experiments/gather_corpus/families.py
```

What was gathered before is kept, also when its source is out of reach. New experiments go into the packed part.

# The packed part

301,438 strings of seven symbols, 39,061 of eight, 27 of nine, 165 of ten and 30 of eleven. None of them is in the first part. A string that
several techniques found is in the file of the first one in this order. "Published" counts the strings that stand in the superpermutators collection or
in the [Superpermutation Almanac](https://superpermutations.com) (both read on 31 December 2026).

| n | `technique` | How | Issue | Letters | Strings | Published | Relation |
|---|---|---|---|---|---|---|---|
| 7 | `flip_relatives` | Four loops of a mirror-pair finish swapped for four others, again and again (written out from the stored lists of loops) | [86](https://github.com/richardms/superperm-search/issues/86) | 5,907 | 44,665 |  | near relative |
| 7 | `early_long` | Strings of 5,911 letters and more from the early experiments: symmetric chains, Pantone-type tests, the annealer from random starts, the starts of two controls | [48](https://github.com/richardms/superperm-search/issues/48), [49](https://github.com/richardms/superperm-search/issues/49), [182](https://github.com/richardms/superperm-search/issues/182) | 5,911 to 6,270 | 71 |  | new |
| 7 | `tight_forms` | Shorter strings that the annealer's loosely spelled ones give when written tightly | [49](https://github.com/richardms/superperm-search/issues/49) | 5,906 to 5,909 | 10 |  | near relative |
| 7 | `price_walk_long` | Price walks' strings of 5,911 letters and more | [140](https://github.com/richardms/superperm-search/issues/140), [226](https://github.com/richardms/superperm-search/issues/226) | 5,911 to 5,921 | 206 |  | new |
| 7 | `third_hop` | Region re-solves in which a third symbol must hop | [251](https://github.com/richardms/superperm-search/issues/251) | 5,907 | 2 |  | near relative |
| 7 | `band_from_edge` | Price walks into the band of M 420 to 600 from strings at its edge | [257](https://github.com/richardms/superperm-search/issues/257) | 5,906 to 6,087 | 57 |  | new |
| 7 | `menu_of_ends` | The record's main path with its ends laid one and two letters longer | [267](https://github.com/richardms/superperm-search/issues/267) | 5,906 to 5,907 | 6,855 |  | new |
| 7 | `glued_paths` | First part of one main path joined to the last part of another | [273](https://github.com/richardms/superperm-search/issues/273) | 5,906 | 428 |  | new |
| 7 | `pantone_menu` | Ends of the Pantone side's main paths laid anew | [274](https://github.com/richardms/superperm-search/issues/274) | 5,906 to 5,907 | 14,518 |  | new |
| 7 | `gap_walk` | Walk of main paths from the record's side into the gap in M (200 to 299) | [277](https://github.com/richardms/superperm-search/issues/277) | 5,906 to 5,907 | 5,127 |  | new |
| 7 | `segments` | Whole segments of the record's main path added, dropped or swapped | [281](https://github.com/richardms/superperm-search/issues/281) | 5,906 to 5,907 | 355 |  | new |
| 7 | `gap_from_above` | Price walks' strings of 5,908 and 5,909 laid anew shorter, inside the gap in M | [283](https://github.com/richardms/superperm-search/issues/283) | 5,907 to 5,908 | 1,298 |  | new |
| 7 | `ridge` | Price walks' strings of 5,910 and 5,911 laid anew one letter shorter | [289](https://github.com/richardms/superperm-search/issues/289) | 5,909 to 5,910 | 31,018 |  | new |
| 7 | `other_spelling` | Ends laid anew from the reading of the reversed string | [292](https://github.com/richardms/superperm-search/issues/292) | 5,908 to 5,910 | 5,795 |  | new |
| 7 | `right_of_gap` | Stored strings with M 300 to 399 laid one letter shorter | [299](https://github.com/richardms/superperm-search/issues/299) | 5,907 | 1,036 |  | new |
| 7 | `band_walk_up` | Walk up into the band of M 420 to 600 from the record's side | [303](https://github.com/richardms/superperm-search/issues/303) | 5,907 to 5,910 | 172 |  | new |
| 7 | `walk_down` | Walk down into the band of M 420 to 600 from the Pantone side | [308](https://github.com/richardms/superperm-search/issues/308) | 5,908 | 697 |  | new |
| 7 | `record_glue` | Main paths of the record's side glued with each other | [305](https://github.com/richardms/superperm-search/issues/305) | 5,906 | 9,892 |  | new |
| 7 | `pantone_glue` | Main paths of the Pantone side glued with each other | [309](https://github.com/richardms/superperm-search/issues/309) | 5,906 | 25,909 |  | new |
| 7 | `record_climb` | Glued main paths of the record's side at 5,907, climbing in M | [320](https://github.com/richardms/superperm-search/issues/320) | 5,907 | 603 |  | new |
| 7 | `plateau_walk` | Walks at equal length at the top of the Pantone side | [324](https://github.com/richardms/superperm-search/issues/324) | 5,906 | 2,346 |  | near relative |
| 7 | `sideways_5905` | Price walks with sideways steps across the 98 older strings of 5,905 | [327](https://github.com/richardms/superperm-search/issues/327) | 5,906 | 18 |  | near relative |
| 7 | `low_m_loops` | One loop more or fewer at 5,906 from the strings with low M | [328](https://github.com/richardms/superperm-search/issues/328) | 5,906 to 5,914 | 65 | 4 | near relative |
| 7 | `every_m` | Sweeps for a string at every M where none was stored | [330](https://github.com/richardms/superperm-search/issues/330) | 5,908 to 5,948 | 153 |  | new |
| 7 | `band_pieces` | Main paths built inside the band of M 455 to 600 by MAP-Elites, then pieces swapped at their four-letter joins | [333](https://github.com/richardms/superperm-search/issues/333), [334](https://github.com/richardms/superperm-search/issues/334) | 5,908 to 5,927 | 66,898 |  | new |
| 7 | `edges_of_m` | Sweeps and splices at the edges of the stretches of M with equal shortest length | [335](https://github.com/richardms/superperm-search/issues/335) | 5,909 to 5,911 | 341 |  | new |
| 7 | `hump_splices` | Main paths with M 195 to 300 spliced at equal joins | [339](https://github.com/richardms/superperm-search/issues/339) | 5,908 to 5,910 | 386 |  | new |
| 7 | `two_halves` | Two halves of known main paths of 5,906 joined by the five-letter join [54321] | [340](https://github.com/richardms/superperm-search/issues/340) | 5,906 | 32,896 |  | new |
| 7 | `deep_exchange` | Exchange walk on whole strings: up to six steps out, cheaper ones in | [341](https://github.com/richardms/superperm-search/issues/341) | 5,906 to 5,912 | 27,623 | 13 | near relative |
| 7 | `launay_family` | The family of Julien Launay's W-0500 (Superpermutation Almanac, CC BY 4.0): every finish of its 250 main paths, both walks of each whole 3-cycle, and exchange walks | [344](https://github.com/richardms/superperm-search/issues/344) | 5,905 | 21,990 | 2 | near relative |
| 8 | `symbol_reinsert_starts` | Strings of eight symbols on which the reinsertion of a symbol was tried | [182](https://github.com/richardms/superperm-search/issues/182) | 46,173 to 46,174 | 2 | 1 | near relative |
| 8 | `deep_exchange` | Exchange walk on whole strings, from the pieces of the published record joined again | [343](https://github.com/richardms/superperm-search/issues/343) | 46,173 | 31,589 | 3 | near relative |
| 8 | `path_evolution` | Evolution of main paths in which whole islands of 42 1-cycles come loose and are tied again, then an exact finish | [348](https://github.com/richardms/superperm-search/issues/348) | 46,173 | 7,436 |  | new |
| 10 | `map_elites_plans` | MAP-Elites on plans of walks from a starting plan with the record's symmetry. Tied the record until W-0512 of 31 December 2026; published by Richard as W-0505 on the Superpermutation Almanac | [342](https://github.com/richardms/superperm-search/issues/342), [345](https://github.com/richardms/superperm-search/issues/345) | 4,034,842 | 1 |  | new |
| 7 | `tight_forms_packed` | Shorter strings that loosely spelled ones of the packed files give when written tightly | [330](https://github.com/richardms/superperm-search/issues/330) | 5,910 to 5,946 | 6 |  | near relative |
| 9 | `plan_sampler` | Annealing over plans of Pantone's construction with the joining inside. Ties the record. The two plans are those of the published strings of this length (W-0270 and others on the Superpermutation Almanac, CC BY 4.0), the joinings are ours | [355](https://github.com/richardms/superperm-search/issues/355) | 408,689 | 27 |  | near relative |
| 10 | `two_long_exchanges` | Two long exchanges and many free ones on a regular plan of Pantone's construction, then an exact search for the joining, with the hook learned from Andrei Teodorescu's W-0512 (Superpermutation Almanac, CC BY 4.0). Ties the record. 12 of the plans differ from that of W-0512 in 40 to 60 of 5,040 rows, 8 stand on the other regular plan, the one under W-0505 | [357](https://github.com/richardms/superperm-search/issues/357) | 4,034,841 | 20 |  | new |
| 10 | `known_plans_with_a_hook` | The plans of three published strings (W-0512 by Andrei Teodorescu, W-0483 by Bruno Bucciotti, CC BY 4.0, and our W-0505) joined anew, with a hook. Ties the record | [357](https://github.com/richardms/superperm-search/issues/357) | 4,034,841 | 3 |  | near relative |
| 11 | `one_long_chain` | One long closed chain of links through eleven large groups of walks of a regular plan of Pantone's construction, small exchanges after it and hundreds of free ones, then an exact search for the joining. Ties the record. The regular plan is the one under Andrei Teodorescu's W-0394 (Superpermutation Almanac, CC BY 4.0), the record W-0439 is built in the same way. Each of these plans differs from that of W-0394 in more than 2,000 of 40,320 rows | [357](https://github.com/richardms/superperm-search/issues/357) | 43,929,494 | 30 |  | new |
| 7 | `plan_archive` | MAP-Elites over plans of Pantone's construction: every plan is measured by a strict lower limit for its joining, and the best are joined by an exact search | [355](https://github.com/richardms/superperm-search/issues/355) | 5,905 | 2 |  | new |
| 8 | `plan_archive` | MAP-Elites over plans of Pantone's construction: every plan is measured by a strict lower limit for its joining, and the best are joined by an exact search. Ties the record | [355](https://github.com/richardms/superperm-search/issues/355) | 46,173 | 30 |  | new |
| 8 | `plan_sampler` | Annealing over plans of Pantone's construction with the joining inside. Ties the record | [355](https://github.com/richardms/superperm-search/issues/355) | 46,173 | 4 |  | new |
| 10 | `annealed_plans_with_a_hook` | Annealing over plans with the joining inside, from plans that tie the record, then an exact search for the joining, with the hook learned from Andrei Teodorescu's W-0512 (Superpermutation Almanac, CC BY 4.0). Ties the record | [357](https://github.com/richardms/superperm-search/issues/357) | 4,034,841 | 61 |  | new |
| 10 | `every_pair_of_knots` | From a complete search: two regular plans, one of them the one under Andrei Teodorescu's W-0512 (Superpermutation Almanac, CC BY 4.0), every pair of knots that tie 17 long walks each, all small knots for the rest. Nothing beats the record and four kinds of plans tie it, 20 strings of each kind | [388](https://github.com/richardms/superperm-search/issues/388) | 4,034,841 | 80 |  | new |

The packed files:

- `n<symbols>/<technique>.txt.lzma`: the strings, one a line, in canonical form. `A` is the tenth symbol.
- `n11/<technique>.detour.lzma` and the newer files in `n10/`: a string of eleven symbols has 44 million letters, so these
  files hold the steps of the strings instead, in the [Detour format](https://superpermutations.com/docs/format) of the
  Superpermutation Almanac, one string after the other.
  The reader in `bulk.py` turns them into letters again (`B` is the eleventh symbol) and checks the SHA-256 of each string.
- `n<symbols>/<technique>.tsv.lzma`: a line for each string in the same order. `name` (as `sha` above), `length`, `M` (1-cycles on
  the main path: 720 minus five for each whole loop at seven symbols), `loose_form_of` and `published_as` (as above).
- `collections.json`: for each technique the issue, the date, `relation` (as above, for the technique as a whole),
  the files, the counts, the SHA-256 of the unpacked strings and the files they came from.

**Loose spellings.** 2,603 of the strings of seven symbols, most of them in `menu_of_ends` and `pantone_menu`, are longer
than the order of their permutations needs. `loose_form_of` names the shorter string, which is in the corpus or among the
98 older published ones. Do not count these as new, whatever `relation` says about their technique.

**Close copies.** The 44,665 `flip_relatives` differ from the strings of `mirror_pairs_many_orders` only by four-loop
swaps, and the 21,990 of `launay_family` share 250 main paths. The 20 strings of one kind in `every_pair_of_knots` have
most of their plan in common. For a varied training set take a sample of each file.
The families of the first part (`family`) were not worked out here.

**Reading them.** Unpacked they are about 1.8 GB at seven symbols and as much at eight, so read them one by one:

```
python experiments/gather_corpus/bulk.py list
python experiments/gather_corpus/bulk.py show 7 launay_family > strings.txt
```

or in Python `from bulk import strings`, then `for technique, s in strings(7): ...`. `xz -d`, 7-Zip and `lzma.open` open
the files too. They end in `.lzma`, not `.xz`, because many tests unpack every `.xz` file under `data/`.

**Adding more.** Give the experiment an entry in `COLLECTIONS` of `experiments/gather_corpus/bulk.py`, run
`bulk.py build --files DIR` and `readme_table.py`. Strings that are stored already are left out, and packed files are
never rewritten. `bulk.py check` checks every string again.
