# Corpus of superpermutations

A superpermutation of n symbols is a string that contains every order of those symbols somewhere in it. This folder
holds every one that the experiments of this repository found and wrote down, for seven to eleven symbols, each
with the technique that made it. Use it to study how short superpermutations are built, to compare your own strings
with, or to train models on.

**What stands out**

- **Strings as short as the record for 7, 8, 9, 10 and 11 symbols.** The record for ten symbols, 4,034,836 letters,
  was found in this project on 2 January 2027 ([W-0537](https://superpermutations.com/w/W-0537)).
- **Nearly 22,000 strings of 5,905 letters**, the record for seven symbols. Almost all belong to a second family of such
  strings, which starts from one that Julien Launay published on 31 December 2026.
- **About 287,000 longer strings of seven symbols**, most of them one to five letters over the record, built in many
  different ways.

## What is here

<!-- table: lengths -->

| Symbols | Letters | Strings |
|---|---|---:|
| 7 | **5,905**, the record length | 21,999 |
| 7 | 5,906 | 86,738 |
| 7 | 5,907 | 78,744 |
| 7 | 5,908 | 13,024 |
| 7 | 5,909 | 30,477 |
| 7 | 5,910 | 57,820 |
| 7 | 5,911 | 19,161 |
| 7 | 5,912 | 891 |
| 7 | 5,913 to 6,270 | 266 |
| 7 | all lengths | **309,120** |
| 8 | **46,173**, the record length | 39,060 |
| 8 | 46,174 | 1 |
| 8 | all lengths | **39,061** |
| 9 | **408,689**, the record length | 27 |
| 10 | **4,034,836**, the record length | 113 |
| 10 | 4,034,841 | 164 |
| 10 | 4,034,842 | 1 |
| 10 | all lengths | **278** |
| 11 | **43,929,494**, the record length | 30 |

<!-- end -->

Two strings count as different when they stay different after renaming the symbols and reading backwards.

Records are those of the [Superpermutation Almanac](https://superpermutations.com) on 2 January 2027.

## Get the strings

Run these from the top folder of the repository, after `pip install numpy ortools`:

```
python experiments/gather_corpus/bulk.py list                                  # every collection
python experiments/gather_corpus/bulk.py length 5905 > strings_5905.txt        # all strings of one length
python experiments/gather_corpus/bulk.py show 7 launay_family > strings.txt    # one collection: symbols, technique
```

Each line is one string. The symbols are `1` to `9`, then `A` and `B`. Every string is in canonical form: of the
string and its reverse, each renamed to start `1234567...`, the one that sorts first.

In Python, with `experiments/gather_corpus` on the path:

```python
from bulk import strings
for technique, s in strings(7):      # or strings(7, ["launay_family"])
    ...
```

Unpacked, the strings of seven symbols take about 1.8 GB and those of eight as much, so read them one by one.
The `.txt.lzma` files also open with `xz -d`, 7-Zip or Python's `lzma.open`.

## Which strings to use

| You want | Take |
|---|---|
| The shortest strings known | the collections under [Strings of record length](#strings-of-record-length) |
| A varied set for training | a sample of each collection, not all of it. Many strings in one collection are close copies (see below) |
| Strings of seven symbols built in different ways | collections with different M (see [Longer strings](#longer-strings-of-seven-symbols)) |
| Strings with their structure written out | the [first part](FIRST_PART.md): its index gives the main path and structure family of most strings |
| Only strings that nobody had published | leave out those with an entry in `published_as`, and those with one in `loose_form_of` |

**Close copies.** The 21,990 strings of `launay_family` share 250 main paths. The 44,665 of `flip_relatives` differ from
the strings of `mirror_pairs_many_orders` in the first part only by swaps of four loops. The 20 strings of one kind in
`every_pair_of_knots` have most of their plan in common.

**Loose spellings.** 2,603 of the packed strings of seven symbols, most of them in `menu_of_ends` and `pantone_menu`, are
longer than the order of their permutations needs. `loose_form_of` names the shorter string, which is in the corpus or
among the 98 older published ones. Do not count these as new, whatever `relation` says about their technique.

## Strings of record length

Where these strings come from:

- **Seven symbols.** Two families of 5,905 are known. The first is that of Andrei Teodorescu's record of August 2026:
  98 published strings, of which seven are in this corpus and the others are in `data/known/` or listed by name in
  `data/cross_finish/`. The second is the family of Julien Launay's
  [W-0500](https://superpermutations.com/w/W-0500) (CC BY 4.0). All the collections of 5,905 below belong to it.
- **Ten symbols.** The strings of 4,034,836 are our own record of 2 January 2027, [W-0537](https://superpermutations.com/w/W-0537).
  They start from the regular plan inside Andrei Teodorescu's [W-0512](https://superpermutations.com/w/W-0512), the record
  before it, and leave eight circular orders of the letters for the joining letters to collect. The strings of 4,034,841
  are as short as W-0512. They use a "hook", learned from it, which ties two pieces of one closed walk without extra
  letters. The one string of 4,034,842 is our own [W-0505](https://superpermutations.com/w/W-0505), which tied the record until
  W-0512 came out.
- **Eleven symbols.** The strings start from the regular plan inside another string of Teodorescu's,
  [W-0394](https://superpermutations.com/w/W-0394).

<!-- table: records -->

| Symbols | Letters | Strings | `technique` | How | Issue | Published | Relation |
|---|---|---:|---|---|---|---|---|
| 7 | 5,905 | 21,990 | `launay_family` | The family of Julien Launay's W-0500 (Superpermutation Almanac, CC BY 4.0): every finish of its 250 main paths, both walks of each whole 3-cycle, and exchange walks | [344](https://github.com/richardms/superperm-search/issues/344) | 2 | near relative |
| 7 | 5,905 | 2 | `plan_archive` | MAP-Elites over plans of Pantone's construction: every plan is measured by a strict lower limit for its joining, and the best are joined by an exact search | [355](https://github.com/richardms/superperm-search/issues/355) |  | new |
| 8 | 46,173 | 31,589 | `deep_exchange` | Exchange walk on whole strings, from the pieces of the published record joined again | [343](https://github.com/richardms/superperm-search/issues/343) | 3 | near relative |
| 8 | 46,173 | 7,436 | `path_evolution` | Evolution of main paths in which whole islands of 42 1-cycles come loose and are tied again, then an exact finish | [348](https://github.com/richardms/superperm-search/issues/348) |  | new |
| 8 | 46,173 | 30 | `plan_archive` | MAP-Elites over plans of Pantone's construction: every plan is measured by a strict lower limit for its joining, and the best are joined by an exact search. Ties the record | [355](https://github.com/richardms/superperm-search/issues/355) |  | new |
| 8 | 46,173 | 4 | `plan_sampler` | Annealing over plans of Pantone's construction with the joining inside. Ties the record | [355](https://github.com/richardms/superperm-search/issues/355) |  | new |
| 8 | 46,173 to 46,174 | 2 | `symbol_reinsert_starts` | Strings of eight symbols on which the reinsertion of a symbol was tried | [182](https://github.com/richardms/superperm-search/issues/182) | 1 | near relative |
| 9 | 408,689 | 27 | `plan_sampler` | Annealing over plans of Pantone's construction with the joining inside. Ties the record. The two plans are those of the published strings of this length (W-0270 and others on the Superpermutation Almanac, CC BY 4.0), the joinings are ours | [355](https://github.com/richardms/superperm-search/issues/355) |  | near relative |
| 10 | 4,034,836 | 113 | `orders_left_alone` | THE RECORD since 2 January 2027. The regular plan under Andrei Teodorescu's W-0512 (Superpermutation Almanac, CC BY 4.0), its walks tied into a single one by two large knots and a third one that leaves eight circular orders of eight letters unvisited. 13 joining letters collect these. 111 different plans, found by annealing over sets of knots. Richard published the first as W-0537 on the Superpermutation Almanac | [388](https://github.com/richardms/superperm-search/issues/388) |  | new |
| 10 | 4,034,841 | 80 | `every_pair_of_knots` | From a complete search: two regular plans, one of them the one under Andrei Teodorescu's W-0512 (Superpermutation Almanac, CC BY 4.0), every pair of knots that tie 17 long walks each, all small knots for the rest. Nothing shorter comes out, and four kinds of plans give this length, 20 strings of each kind. Tied the record until W-0537 of 2 January 2027 | [388](https://github.com/richardms/superperm-search/issues/388) |  | new |
| 10 | 4,034,841 | 61 | `annealed_plans_with_a_hook` | Annealing over plans with the joining inside, from plans that tied the record, then an exact search for the joining, with the hook learned from Andrei Teodorescu's W-0512 (Superpermutation Almanac, CC BY 4.0). Tied the record until W-0537 of 2 January 2027 | [357](https://github.com/richardms/superperm-search/issues/357) |  | new |
| 10 | 4,034,841 | 20 | `two_long_exchanges` | Two long exchanges and many free ones on a regular plan of Pantone's construction, then an exact search for the joining, with the hook learned from Andrei Teodorescu's W-0512 (Superpermutation Almanac, CC BY 4.0). Tied the record until W-0537 of 2 January 2027. 12 of the plans differ from that of W-0512 in 40 to 60 of 5,040 rows, 8 stand on the other regular plan, the one under W-0505 | [357](https://github.com/richardms/superperm-search/issues/357) |  | new |
| 10 | 4,034,841 | 3 | `known_plans_with_a_hook` | The plans of three published strings (W-0512 by Andrei Teodorescu, W-0483 by Bruno Bucciotti, CC BY 4.0, and our W-0505) joined anew, with a hook. Tied the record until W-0537 of 2 January 2027 | [357](https://github.com/richardms/superperm-search/issues/357) |  | near relative |
| 10 | 4,034,842 | 1 | `map_elites_plans` | MAP-Elites on plans of walks from a starting plan with the record's symmetry. Tied the record until W-0512 of 31 December 2026; published by Richard as W-0505 on the Superpermutation Almanac | [342](https://github.com/richardms/superperm-search/issues/342), [345](https://github.com/richardms/superperm-search/issues/345) |  | new |
| 11 | 43,929,494 | 30 | `one_long_chain` | One long closed chain of links through eleven large groups of walks of a regular plan of Pantone's construction, small exchanges after it and hundreds of free ones, then an exact search for the joining. Ties the record. The regular plan is the one under Andrei Teodorescu's W-0394 (Superpermutation Almanac, CC BY 4.0), the record W-0439 is built in the same way. Each of these plans differs from that of W-0394 in more than 2,000 of 40,320 rows | [357](https://github.com/richardms/superperm-search/issues/357) |  | new |

<!-- end -->

"Published" counts the strings that other people had already put in the
[superpermutators collection](https://github.com/superpermutators/superperm) or the
[Superpermutation Almanac](https://superpermutations.com) (both read on 31 December 2026). [CREDITS.md](../../CREDITS.md)
names the people whose work these strings build on. "Relation" is `new` when a search built the strings, and
`near relative` when they were made by small changes to known ones.

## Longer strings of seven symbols

Newest first. Words such as *main path*, *loop* and *join* are explained in the
[main README](../../README.md#words-that-the-notes-share). **M** is the number of 1-cycles on the main path, 720 minus
five for each whole loop. It tells roughly which kind of string it is:

| M | Kind |
|---|---|
| about 100 to 160 | Greg Egan's 5,906 of 2019 and its relatives |
| about 310 to 450 | the "record's side": built like Teodorescu's 5,905 |
| about 600 to 720 | the "Pantone side": built like Pantone's construction, with few loops |

The second family of 5,905 has M 565 to 605. The "gap" (M 200 to 299) and the "band" (M 420 to 600) in the table are
stretches of M where no short string was stored before these searches.

<!-- table: longer -->

| Found | Letters | Strings | `technique` | How | Issue | Published | Relation |
|---|---|---:|---|---|---|---|---|
| 2026-12-31 | 5,908 to 5,927 | 66,898 | `band_pieces` | Main paths built inside the band of M 455 to 600 by MAP-Elites, then pieces swapped at their four-letter joins | [333](https://github.com/richardms/superperm-search/issues/333), [334](https://github.com/richardms/superperm-search/issues/334) |  | new |
| 2026-12-31 | 5,906 | 32,896 | `two_halves` | Two halves of known main paths of 5,906 joined by the five-letter join [54321] | [340](https://github.com/richardms/superperm-search/issues/340) |  | new |
| 2026-12-31 | 5,906 to 5,912 | 27,623 | `deep_exchange` | Exchange walk on whole strings: up to six steps out, cheaper ones in | [341](https://github.com/richardms/superperm-search/issues/341) | 13 | near relative |
| 2026-12-31 | 5,908 to 5,910 | 386 | `hump_splices` | Main paths with M 195 to 300 spliced at equal joins | [339](https://github.com/richardms/superperm-search/issues/339) |  | new |
| 2026-12-31 | 5,909 to 5,911 | 341 | `edges_of_m` | Sweeps and splices at the edges of the stretches of M with equal shortest length | [335](https://github.com/richardms/superperm-search/issues/335) |  | new |
| 2026-12-31 | 5,908 to 5,948 | 153 | `every_m` | Sweeps for a string at every M where none was stored | [330](https://github.com/richardms/superperm-search/issues/330) |  | new |
| 2026-12-31 | 5,906 to 5,914 | 65 | `low_m_loops` | One loop more or fewer at 5,906 from the strings with low M | [328](https://github.com/richardms/superperm-search/issues/328) | 4 | near relative |
| 2026-12-31 | 5,910 to 5,946 | 6 | `tight_forms_packed` | Shorter strings that loosely spelled ones of the packed files give when written tightly | [330](https://github.com/richardms/superperm-search/issues/330) |  | near relative |
| 2026-12-30 | 5,906 | 25,909 | `pantone_glue` | Main paths of the Pantone side glued with each other | [309](https://github.com/richardms/superperm-search/issues/309) |  | new |
| 2026-12-30 | 5,906 | 9,892 | `record_glue` | Main paths of the record's side glued with each other | [305](https://github.com/richardms/superperm-search/issues/305) |  | new |
| 2026-12-30 | 5,908 to 5,910 | 5,795 | `other_spelling` | Ends laid anew from the reading of the reversed string | [292](https://github.com/richardms/superperm-search/issues/292) |  | new |
| 2026-12-30 | 5,906 | 2,346 | `plateau_walk` | Walks at equal length at the top of the Pantone side | [324](https://github.com/richardms/superperm-search/issues/324) |  | near relative |
| 2026-12-30 | 5,907 | 1,036 | `right_of_gap` | Stored strings with M 300 to 399 laid one letter shorter | [299](https://github.com/richardms/superperm-search/issues/299) |  | new |
| 2026-12-30 | 5,908 | 697 | `walk_down` | Walk down into the band of M 420 to 600 from the Pantone side | [308](https://github.com/richardms/superperm-search/issues/308) |  | new |
| 2026-12-30 | 5,907 | 603 | `record_climb` | Glued main paths of the record's side at 5,907, climbing in M | [320](https://github.com/richardms/superperm-search/issues/320) |  | new |
| 2026-12-30 | 5,907 to 5,910 | 172 | `band_walk_up` | Walk up into the band of M 420 to 600 from the record's side | [303](https://github.com/richardms/superperm-search/issues/303) |  | new |
| 2026-12-30 | 5,906 | 18 | `sideways_5905` | Price walks with sideways steps across the 98 older strings of 5,905 | [327](https://github.com/richardms/superperm-search/issues/327) |  | near relative |
| 2026-12-29 | 5,909 to 5,910 | 31,018 | `ridge` | Price walks' strings of 5,910 and 5,911 laid anew one letter shorter | [289](https://github.com/richardms/superperm-search/issues/289) |  | new |
| 2026-12-29 | 5,906 to 5,907 | 14,518 | `pantone_menu` | Ends of the Pantone side's main paths laid anew | [274](https://github.com/richardms/superperm-search/issues/274) |  | new |
| 2026-12-29 | 5,906 to 5,907 | 6,855 | `menu_of_ends` | The record's main path with its ends laid one and two letters longer | [267](https://github.com/richardms/superperm-search/issues/267) |  | new |
| 2026-12-29 | 5,906 to 5,907 | 5,127 | `gap_walk` | Walk of main paths from the record's side into the gap in M (200 to 299) | [277](https://github.com/richardms/superperm-search/issues/277) |  | new |
| 2026-12-29 | 5,907 to 5,908 | 1,298 | `gap_from_above` | Price walks' strings of 5,908 and 5,909 laid anew shorter, inside the gap in M | [283](https://github.com/richardms/superperm-search/issues/283) |  | new |
| 2026-12-29 | 5,906 | 428 | `glued_paths` | First part of one main path joined to the last part of another | [273](https://github.com/richardms/superperm-search/issues/273) |  | new |
| 2026-12-29 | 5,906 to 5,907 | 355 | `segments` | Whole segments of the record's main path added, dropped or swapped | [281](https://github.com/richardms/superperm-search/issues/281) |  | new |
| 2026-12-28 | 5,911 to 5,921 | 206 | `price_walk_long` | Price walks' strings of 5,911 letters and more | [140](https://github.com/richardms/superperm-search/issues/140), [226](https://github.com/richardms/superperm-search/issues/226) |  | new |
| 2026-12-28 | 5,906 to 6,087 | 57 | `band_from_edge` | Price walks into the band of M 420 to 600 from strings at its edge | [257](https://github.com/richardms/superperm-search/issues/257) |  | new |
| 2026-12-28 | 5,906 to 5,909 | 10 | `tight_forms` | Shorter strings that the annealer's loosely spelled ones give when written tightly | [49](https://github.com/richardms/superperm-search/issues/49) |  | near relative |
| 2026-12-28 | 5,907 | 2 | `third_hop` | Region re-solves in which a third symbol must hop | [251](https://github.com/richardms/superperm-search/issues/251) |  | near relative |
| 2026-12-26 | 5,911 to 6,270 | 71 | `early_long` | Strings of 5,911 letters and more from the early experiments: symmetric chains, Pantone-type tests, the annealer from random starts, the starts of two controls | [48](https://github.com/richardms/superperm-search/issues/48), [49](https://github.com/richardms/superperm-search/issues/49), [182](https://github.com/richardms/superperm-search/issues/182) |  | new |
| 2026-12-24 | 5,907 | 44,665 | `flip_relatives` | Four loops of a mirror-pair finish swapped for four others, again and again (written out from the stored lists of loops) | [86](https://github.com/richardms/superperm-search/issues/86) |  | near relative |

<!-- end -->

The [first part](FIRST_PART.md) adds 7,682 older strings, with a table of the 29 techniques behind them.

## Files

| File | Holds |
|---|---|
| `collections.json` | the list of packed collections: issue, date, `relation`, counts by length, SHA-256 of the unpacked strings, and source files |
| `n<symbols>/<technique>.txt.lzma` | the strings, one a line |
| `n<symbols>/<technique>.detour.lzma` | the same for the longest strings (eleven symbols and newer ones of ten), stored as steps in the [Detour format](https://superpermutations.com/docs/format) of the Almanac. `bulk.py` turns them into letters and checks each one's SHA-256 |
| `n<symbols>/<technique>.tsv.lzma` | a line for each string, in the same order, with the fields below |
| `first_corpus/`, `gathered/`, `index.jsonl` | the [first part](FIRST_PART.md), as plain text |

Fields of the `.tsv.lzma` lists (`-` for nothing):

| Field | Meaning |
|---|---|
| `name` | first 16 digits of the SHA-256 of the string |
| `length` | its letters |
| `M` | 1-cycles on the main path, as above |
| `loose_form_of` | the shorter string that this one gives when written tightly |
| `published_as` | where other people had published it |

No string is stored twice. One that several techniques found is in the collection that comes first in
`collections.json`.

The files are packed because as text the strings of 5,906 letters alone would take 512 MB, and GitHub refuses files over
100 MB. They end in `.lzma`, not `.xz`, because many tests unpack every `.xz` file under `data/`.

## Adding strings

1. Give the experiment an entry at the end of `COLLECTIONS` in `experiments/gather_corpus/bulk.py`.
2. Run `bulk.py build --files DIR`. Strings that are stored already are left out, and packed files are never rewritten.
3. Run `readme_table.py` in the same folder. It writes the tables on this page, the totals included.

`bulk.py check` checks every string again.
