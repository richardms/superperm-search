# Corpus of strings of seven symbols near the record

6,278 different superpermutations of seven symbols, 5,905 to 5,912 characters long, for training models and
for comparison. `index.jsonl` has one line for each of them and says which technique made it.
"Different" is up to renaming the symbols and reading backwards.

| Files | Strings | What |
|---|---|---|
| `strings_<length>.txt`, `corpus.jsonl`, `kernels.jsonl` | 2,876 | The first corpus, made by `superperm/corpus.py` on 6 and 7 December 2026 from published strings. Older tools and tests read these files as they are, so nothing was added to them |
| `gathered/strings_<length>.txt` | 3,402 | Every string our later experiments found, up to 5,910 characters, gathered on 26 December 2026 by `experiments/gather_corpus/gather.py` |

None is shorter than the record of 5,905. The five gathered strings of 5,905 are published ones that the annealer
came back to.

## Which technique made which string

The gathered strings, in the order of `technique` in the index. "Published" counts the strings that other
people had already put in the [superpermutators collection](https://github.com/superpermutators/superperm)
(commit 1922a34) or among the 98 published strings of 5,905. We found them again without knowing. "Families" are
groups of similar structure, explained below.

| `technique` | How | Issue | 5,905 | 5,906 | 5,907 | 5,908 | 5,909 | 5,910 | All | Published | Families |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `half_refill` | Half of a known string taken out and refilled by an exact search |  |  |  | 1 |  |  |  | 1 |  | 1 |
| `pantone` | Pantone-type construction rebuilt for seven symbols |  |  |  | 1 | 4 | 5 | 15 | 25 |  | 1 |
| `annealer_harvest` | Whole-string annealer started from a known string, keeping the good strings it passes | [49](https://github.com/richardms/superperm-search/issues/49) | 5 | 119 | 74 | 161 | 369 | 596 | 1,324 | 6 | 4 |
| `record_plus_tail` | Main path of a published 5,905 string with a short tail added, finished with loops | [50](https://github.com/richardms/superperm-search/issues/50) |  | 70 |  |  |  |  | 70 |  | 1 |
| `symmetric_annealer` | Whole-string annealer from nothing, with a symmetry built in | [54](https://github.com/richardms/superperm-search/issues/54) |  |  |  | 37 | 7 | 6 | 50 |  | 34 |
| `symmetric_chains` | Closed chains of rows with exact rotational symmetry, finished with symmetric loops | [48](https://github.com/richardms/superperm-search/issues/48) |  |  | 3 | 32 | 4 |  | 39 |  | 31 |
| `symmetry_group` | Finishes with a prescribed group of symmetries | [95](https://github.com/richardms/superperm-search/issues/95) |  |  | 1022 |  |  |  | 1,022 |  | 437 |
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

A string that several techniques found is credited to the first one, and the others stand in `also_found_by`
(453 strings). In the first corpus the techniques are `published` (87 seeds) and `more_trees` (2,789 strings: a
solver asked again and again for another set of loops on a known main path).

**How new they are.** `relation` in the index is

- `new`: a search made the string, and it was not stored here before (1,859 gathered strings, 12 of them published
  elsewhere). It can still be close to a known one: the 70 strings of `record_plus_tail` and the 70 of
  `complete_list` are all in the record's family.
- `near relative`: made by small changes to one known string (1,515). Most are the annealer's harvest.
- `re-reading`: the same loops as a stored string, with one end of the main path read another way (28).

For a varied training set, take `new` only, or a few strings per family.

## Fields of `index.jsonl`

| Field | Meaning |
|---|---|
| `sha` | First 16 digits of the SHA-256 of the string in canonical form (`superperm.corpus.canonical`) |
| `length`, `file`, `line` | Where the string is. Lines count from 1 |
| `technique`, `how`, `issue`, `found` | What made it, in a word and in a sentence, the GitHub issue and the date |
| `relation`, `also_found_by`, `published_as` | See above |
| `source` | The file the string was gathered from |
| `main_path`, `rows`, `value` | The main path in the notation of the [notes](../../README.md#words-that-the-notes-share), in the smaller of its two directions. `null` for 520 gathered strings that could not be read as a main path with loops |
| `tree` | `true` when the main path with the string's loops was built again and gave exactly this string |
| `whole_3cycles` | How many whole 3-cycles hang beside the loops (13 strings, `tree` is `false`) |
| `family` | Structure family |

**Families.** Two strings are in one family when a chain of strings links them in which each shares at least 75% of
its walked 2-cycles with the next, the measure of the [census](../../docs/structure_census.md). There are 733 in
the whole corpus. `record` holds the 5,905 strings and everything built close to them, `four_3cycles_5907` the
5,907 strings of the first corpus with the annealer's harvest around them, and `egan_5908` the strings around
Egan's 5,908. The others are named after their first string. The same main path can occur in many families, so a
test that keeps main paths apart must also group by `main_path`.

## Left out

- About 45,000 further 5,907 strings that four-loop flips give from the strings of `mirror_pairs_many_orders`
  (`data/mirror_finish/islands_*.jsonl.xz`). They would drown the rest.
- 72 finds of 5,911 to 5,926 characters by `symmetric_chains` and `pantone`.
- `data/known/` stays for strings that other people published.

## Making it again

```
python experiments/gather_corpus/gather.py [--project-files DIR] [--public CLONE]
python experiments/gather_corpus/families.py
```

To add an experiment, give it a line in `SOURCES` in `gather.py` and run both. What was gathered before is kept,
also when its source is out of reach.
