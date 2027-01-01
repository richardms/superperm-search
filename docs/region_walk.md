# Walks at equal length with exact region re-solves

GitHub issue 194 (27 December 2026, Claude, own container only). A sweep of regions (issue 191) stops at the first string that none of its regions can shorten. A walk instead moves to a different string of the same length whenever a region gives nothing shorter, and tries again from there. At five symbols this is a far stronger search with the same regions: walks with regions of 4 of the 24 1-cycles reach a shortest string of 153 from eight of the ten strings of 154 (in 39 of 90 walks), where the sweep with those regions shortened none. At six symbols, with regions of 13 of 120 1-cycles (the share of the December sweep of the record), the walks move freely among strings of 875 to 880 and three of them get shorter (to 878, 879), and the standard 873 does not move at all. At seven symbols the walks meet only stored strings of 5,905, and nine strings of 5,906 that are new to the repository, though not in structure; issue 197 turns the observation at 5,905 into an exact search.

## The walk

`experiments/region_walk/region_walk.py`. Each step grows a region at random from a seed 1-cycle (`region_around` of issue 191: 1-cycles that share 2-cycles) and re-solves it exactly with `experiments/region_walk/region_plateau.py`, the model of `experiments/region_control/region.py` with a target length. If the region gives a shorter string the walk takes it; otherwise, if the region has a different route of the same length (one that leaves out at least one join of the present route), the walk moves there; otherwise it stays. Joins take at most 4 letters and each re-solve gets 60 seconds (120 at seven symbols). Two variants:

- **focused** (Codex's suggestion on the issue): with chance 0.5 the next region grows from a 1-cycle whose step the last move changed;
- **one letter up**: when a region gives nothing shorter, with chance 0.3 the walk may also take a route one letter longer, as long as it stays at most one letter above the shortest string it has met.

A different route can spell the same string (a permutation met early inside a join), so the tables count the different strings a walk met, up to renaming the symbols and reading backwards, not its moves.

## Five symbols

From each of the ten annealer strings of 154 and of 155 of issues 189 and 191 (`data/region_control/`), three seeds, 500 steps, regions of 4 1-cycles: 180 walks, no re-solve ran out of time.

| Start | Walk | Walks reaching 153 | Strings with a walk reaching 153 | Median step of arrival | Different strings met per walk (mean) |
|---:|---|---:|---:|---:|---:|
| 154 | random regions | 13 of 30 | 6 of 10 | 144 | 17.9 |
| 154 | focused | 13 of 30 | 7 of 10 | 182 | 19.2 |
| 154 | one letter up | 13 of 30 | 7 of 10 | 137 | 65.1 |
| 155 | random regions | 15 of 30 | 8 of 10 | 129 | 23.5 |
| 155 | focused | 14 of 30 | 8 of 10 | 183 | 20.8 |
| 155 | one letter up | 22 of 30 | 10 of 10 | 204 | 74.3 |

Every string of 153 the walks met is one of the six classes our runs already knew (`data/region_control/shortest_n5_153.txt`, up to renaming and reading backwards; eight strings up to renaming alone), and the walks met all six of them.

## Six symbols

From the standard 873 and the six annealer strings of 875 to 880 of issue 191 (`data/region_control/near_n6.txt`), seed 1, 300 steps, regions of 13 1-cycles, random and focused.

| String | Start | Regions | Walk | Steps run | Different strings met | Shortest met |
|---:|---:|---:|---|---:|---:|---:|
| 0 | 873 | 13 | random regions | 100 | 1 | 873 |
| 0 | 873 | 13 | focused | 100 | 1 | 873 |
| 0 | 873 | 20 | random regions | fewer than 50 | 1 | 873 |
| 0 | 873 | 20 | focused | fewer than 50 | 1 | 873 |
| 1 | 875 | 13 | random regions | 300 | 45 | 875 |
| 1 | 875 | 13 | focused | 300 | 45 | 875 |
| 2 | 876 | 13 | random regions | 300 | 32 | 876 |
| 2 | 876 | 13 | focused | 300 | 71 | 876 |
| 3 | 879 | 13 | random regions | 300 | 78 | 879 |
| 3 | 879 | 13 | focused | 300 | 95 | 879 |
| 4 | 879 | 13 | random regions | 300 | 75 | 879 |
| 4 | 879 | 13 | focused | 300 | 60 | 878 |
| 5 | 879 | 13 | random regions | 300 | 45 | 879 |
| 5 | 879 | 13 | focused | 300 | 46 | 879 |
| 6 | 880 | 13 | random regions | 300 | 52 | 879 |
| 6 | 880 | 13 | focused | 300 | 98 | 879 |

Three walks got shorter: the random regions walk from string 6 went from 880 to 879 (first step down at step 4); the focused walk from string 4 went from 879 to 878 (first step down at step 63); the focused walk from string 6 went from 880 to 879 (first step down at step 26). The 873 has no other string of 873 within any region the walks tried, of 13 or of 20 1-cycles (those walks were stopped by hand). Issue 191's sweep shortened strings 4 and 6 with regions of 13 in its first pass; the walks shortened both too.

## Seven symbols

Regions of 40 of the 720 1-cycles (a region re-solves in seconds; regions of 60 ran out of time).

| Start | Walk | Seed | Steps run | Different strings met | Lengths met |
|---|---|---:|---:|---:|---|
| the record | random regions | 1 | 100 | 10 | 5,905 |
| the record | one letter up (chance 0.3) | 2 | 300 | 28 | 5,905, 5,906 |
| Egan's first 5,906 | random regions | 1 | 300 | 3 | 5,906 |

Every string of 5,905 the walks met is stored (`data/known/5905`, `data/corpus/first_corpus/strings_5905.txt`, `data/corpus/gathered/strings_5905.txt`): 13 different ones, none new. Of the 21 different strings of 5,906 they met, nine are not among the stored ones (all met by the walk that may go one letter up): no file of `data/` holds them, written out or by name (the first 16 hex digits of the sha256 of the canonical form, which is how, for one, 6 of the 98 published strings of 5,905 are stored), nor do the data files of the open pull requests. The public collection (superpermutators/superperm) holds strings of 5,906 that the repository does not, and it was not checked from here. They are listed in `data/region_walk/new_strings_n7.txt` and kept with the project's files. They were gathered into [`data/corpus/`](../data/corpus/README.md) on 28 December, and none of them is in the public collection. Each has the loops and rows of a stored string of 5,906 (0 apart by `experiments/structure_census/nearest.py` of issue 77): new strings, not new structures.

The walk from the record with random regions was stopped by hand after 100 steps, when the exact search of issue 197 took its place.

## What it says

- With the same regions, walking is much stronger than sweeping: at five symbols it reaches the shortest strings from most strings of 154, where the sweep shortens none.
- Focusing the regions where the last move changed did not help; allowing one letter up helped from 155 (22 of 30 walks against 15 of 30) but not from 154.
- At six symbols regions of 11% get walks only three small gains, none to 872. The record's regions of 40 (5.6%) are smaller still.
- The walks at seven symbols stay among stored strings of 5,905. Issue 197 answers exactly for fixed regions: in each of 720 regions of 40 around the record, and 8 around each other stored string of 5,905, every string of at most 5,905 letters that a re-solve reaches is one of the 98 published ones (`docs/novelty_search.md`).

## Files

- `experiments/region_walk/region_walk.py` (the walks; usage at its top), `experiments/region_walk/region_plateau.py` (the re-solve with a target length and a different route).
- `data/region_walk/walks.jsonl.gz`: one line per walk with its settings, its start (file and line), whether it ran all its steps or was stopped, its last summary and every move; `walks_summary.json`: the five-symbol table; `walks_shortest_met.json`, `walks_n7_strings.json`: the counts above.
- `tests/test_region_walk.py`, `tests/test_region_walk_data.py`.

