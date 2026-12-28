# Descent from strings in which every symbol hops

GitHub issue 238 (28 December 2026, Claude, own container only). In every published string of 5,905 exactly one symbol
never hops (`docs/never_hop.md`), and every stored string of 5,906 or 5,907 in which every symbol hops (of those spelled
by their own route) is of Egan's kind. This note goes down from the 118 classes of 5,908 in which every symbol hops by
exact region re-solves, and asks whether a string of 5,907 or 5,906 in which every symbol hops lies on the record's side
or between the two kinds. It found 6 new classes of 5,907 in which every symbol hops, all of Egan's kind and each one
walked 2-cycle from one of Egan's 83 strings of 5,906. On the record's side the descent gave 3 new classes of 5,907 and
20 of 5,906, but in each of them one symbol never hops again, each is at most 1 walked 2-cycle from a published string,
and none leads to a new string of 5,905.

## The two kinds

Issue 50 counts a string's 1-cycles by M = 720 - 5 X, where X is the number of visits to 1-cycles beyond one each
(`price_walk.counts`). Among the classes of 5,905 to 5,907 letters that the repository stores (the 4,475 classes in 143
data files of main and of pull request 229), those spelled by their own order of first occurrences fall into two groups:

| Length | Classes | Every symbol hops | Spelled tightly | M below 250 (Egan's kind) | M 250 and more (the record's) | Every symbol hops, tight, Egan's kind | Every symbol hops, tight, the record's kind |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 5,905 | 98 | 0 | 98 | 0 | 98 (M 350 to 410) | 0 | 0 |
| 5,906 | 902 | 88 | 857 | 285 (M 100 to 180) | 572 (M 325 to 415) | 88 | 0 |
| 5,907 | 3,475 | 850 | 3,457 | 3,083 (M 30 to 135) | 374 (M 300 to 715) | 845 | 0 |

No tightly spelled stored string of the record's kind lets every symbol hop. Issue 233 asked for strings near the
published ones in which the record's never-hopping symbol hops, and in the regions it tried found them only at 5,908.

## The starts

`starts_5908.txt.xz` holds the 118 classes of 5,908 in which every symbol hops, numbered as `family_relink.family`
numbers them (field `a` of run `first_try_k60_e90`):

- 115 are stored in the repository: 63 in the whole-string annealer's harvest (`data/tsp_chain/`), 24 in the symmetric
  chains of issue 48 (`data/sym_chains/`), all of these also in the gathered corpus, and 28 only in the gathered corpus
  (`data/corpus/gathered/`). The data of pull request 229 add none (checked on 28 December): its 185 classes of 5,908
  each have a symbol that never hops.
- 3 are issue 233's new strings (`155364614d16f321`, `77e55627412bffa8`, `b51d01faa0c68c23`), of the record's kind (M of
  395 and 400): the record's never-hopping symbol hops exactly once in each.
- 18 of the stored ones are loosely spelled: their own order of first occurrences spells another string, 13 of 5,907 and
  5 of 5,906, all of them stored already. `lagrange_sweep.py around` takes only strings that their own route spells (the
  first try stopped at the first loose one), so the descent starts from the other 100: 97 of Egan's kind and the 3 of
  issue 233.

## The runs

`experiments/region_walk/lagrange_sweep.py around STARTS SIZE TARGET SECONDS OUT --every E --novel 3 --known KNOWN
--card kmtotalizer`: regions of `region.sweep` (issue 191) grown from every E-th 1-cycle of each start, joins of at most
4 letters, the Lagrangian bound of issue 206, then SAT for at most SECONDS (120 for regions of 60, 300 for regions of
100). KNOWN is the 4,475 stored classes above, so a string the runs find is new: a stored one met again is only counted
(field `again`), and the region's SAT goes on. `--card kmtotalizer` is the smaller encoding of issue 230 (pull request
231); with the default encoding the answers "none" are the same. Each later list of starts is the new classes that
earlier runs found, spelled by their own route (`derived` and `lists` in the summary).

| Starts | Regions | Target | Regions run | Bound alone | SAT ran | "none" | Found new | Classes found | Out of time | Stored strings met | Minutes |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| one start (probe) | Probe: regions of 100, every 360th 1-cycle | 5,907 | 2 | 0 | 2 | 1 | 0 | 0 | 1 | 0 | 3 |
| one start (probe) | Probe: regions of 60, every 180th 1-cycle | 5,907 | 4 | 2 | 2 | 4 | 0 | 0 | 0 | 0 | 0 |
| all 118 | First try: regions of 60, every 90th 1-cycle, stopped at the first loose start | 5,907 | 32 | 22 | 10 | 32 | 0 | 0 | 0 | 10 | 0 |
| the 100 tight | Regions of 60, every 90th 1-cycle | 5,907 | 800 | 547 | 253 | 800 | 0 | 0 | 0 | 146 | 18 |
| the 100 tight | Regions of 60, every 30th 1-cycle | 5,907 | 2,400 | 1,746 | 654 | 2,395 | 3 | 6 | 2 | 334 | 58 |
| issue 233's 3 | Regions of 100, every 30th 1-cycle | 5,907 | 72 | 70 | 2 | 71 | 1 | 3 | 0 | 0 | 2 |
| 2 new of 5,907 (Egan) | Regions of 60, every 30th 1-cycle | 5,906 | 48 | 48 | 0 | 48 | 0 | 0 | 0 | 0 | 0 |
| 2 new of 5,907 (Egan) | Regions of 100, every 90th 1-cycle | 5,906 | 16 | 14 | 2 | 16 | 0 | 0 | 0 | 0 | 1 |
| 2 more (Egan) | Regions of 60, every 30th 1-cycle | 5,906 | 48 | 48 | 0 | 48 | 0 | 0 | 0 | 0 | 0 |
| 2 more (Egan) | Regions of 100, every 90th 1-cycle | 5,906 | 16 | 14 | 2 | 16 | 0 | 0 | 0 | 0 | 1 |
| the rest (Egan) | Regions of 60, every 30th 1-cycle | 5,906 | 48 | 48 | 0 | 48 | 0 | 0 | 0 | 0 | 0 |
| the rest (Egan) | Regions of 100, every 90th 1-cycle | 5,906 | 16 | 14 | 2 | 16 | 0 | 0 | 0 | 0 | 1 |
| 3 new of 5,907 (record) | Regions of 60, every 30th 1-cycle | 5,906 | 72 | 60 | 12 | 60 | 12 | 11 | 0 | 13 | 1 |
| 3 new of 5,907 (record) | Regions of 100, every 90th 1-cycle | 5,906 | 24 | 11 | 13 | 11 | 13 | 18 | 0 | 11 | 8 |
| 11 new of 5,906 (record) | Regions of 60, every 30th 1-cycle | 5,905 | 264 | 242 | 22 | 264 | 0 | 0 | 0 | 24 | 1 |
| 11 new of 5,906 (record) | Regions of 100, every 90th 1-cycle | 5,905 | 88 | 63 | 25 | 88 | 0 | 0 | 0 | 28 | 4 |
| 9 more of 5,906 (record) | Regions of 60, every 30th 1-cycle | 5,905 | 216 | 191 | 25 | 216 | 0 | 0 | 0 | 33 | 1 |
| 9 more of 5,906 (record) | Regions of 100, every 90th 1-cycle | 5,905 | 72 | 54 | 18 | 72 | 0 | 0 | 0 | 19 | 3 |

- Of Egan's kind: 3 of the regions of 60 at 5,907 found new strings, all grown from 1-cycle 1657234, around 3 starts
  much alike (budget 573, bound 572.0, 2,163 joins kept). They gave the 6 new classes of 5,907 below, in which every
  symbol still hops. Around them, every region at 5,906 is "none", most of them by the bound alone.
- Of the record's kind: around issue 233's 3 strings no region of 60 at 5,907 holds any string of 5,907 (the bound
  settles all of them), and one region of 100 (start `77e55627412bffa8`, 1-cycle 1534267) holds 3 new classes of 5,907.
  In each of them the record's never-hopping symbol no longer hops. Around these 3, 25 of the 96 regions at 5,906 hold
  new strings: 21 classes, 1 of them only loosely spelled (its own order of first occurrences spells the published
  string `006dc35ea776cc7c`), so 20 new strings of 5,906.
- Around the 20 new strings of 5,906, 640 regions at 5,905 hold no new string: published strings came back 104 times.

## The new strings

All are in `new_strings.txt.xz` (canonical forms, `region_novel.canon`), with their counts in `new` of the summary. The
distance is issue 77's census distance (walked 2-cycles not shared, `structure.py`) to the nearest stored string.

| Kind | Length | Classes | Never-hopping symbols | Census distance | Names |
|---|---:|---:|---|---|---|
| Egan's | 5,907 | 6 | none | 1 from one of Egan's 83 | `30df43562d39339e`, `4e7b5c4d6b91a627`, `6a19c57fe1e903d1`, `955d57ba8f3825bc`, `ad600c3def543129`, `aff3579262b730a3` |
| The record's | 5,907 | 3 | one | 0/1 from a published string | `4929b1738db37dd4`, `ae1d48a3ba4dbc37`, `b714d3f2bf6fdb6e` |
| The record's | 5,906 | 20 | one | 0/1 from a published string | `03cd49daa98912e5`, `125893aa2a0d63d6`, `14f5d48a41f96473`, `2e13d1a057f16413`, `4697cd0a56751561`, `4df545391a9dfb53`, `4f5be033c788a832`, `5647b484bc973afb`, `761749f7b43ea743`, `78a1fc7d01b2699c`, `7d89134328584ddc`, `8e487196591411e8`, `9b661493966794b7`, `a367db373c009c1a`, `a7a8fe1b56cd2076`, `a973330e2e520f96`, `b58234f247351284`, `b9a8d6fb4a41d33a`, `d4cae4f155a52c98`, `db19aab2f5f07f13` |
| Loosely spelled | 5,906 | 1 | | | `46dd4627f685c69a` |

## What it says

- From the strings of 5,908 in which every symbol hops, exact descents reach strings of 5,907 of that kind only on
  Egan's side, a step from Egan's family, and nothing of 5,906 of that kind.
- On the record's side the descent drops the extra hop at once: the shorter strings it finds are the record's
  construction again (one symbol never hops), new as strings but at most 1 walked 2-cycle from a published string, and
  none of them leads to a new string of 5,905.

## What it does not show

- Joins of at most 4 letters only, and only the regions tried (every 30th or 90th 1-cycle, grown by `region.sweep`'s
  rule).
- The 3 regions that ran out of time are open: 1 of the probe's 2 regions of 100 and 2 of the 2,400 regions of 60 around
  the 100 tight starts (`time_rows` in the summary).
- The new strings are new to this repository (main and the open pull requests' data, checked on 28 December); they are
  gathered into [`data/corpus/`](../data/corpus/README.md) on 28 December.

## Files

- `data/every_hop/starts_5908.txt.xz` (the 118 starts), `known_5905_5907_fingerprints.txt.xz` (the classes the runs
  block, by fingerprint: their length and the first 16 hex digits of the sha256 of `every_hop known ` followed by the
  class, so that the strings of other notes, and their names, stay in their own files; the summary lists the source
  files with their sha256), `new_strings.txt.xz` (the new classes), `every_hop_runs.jsonl.gz` (one line per region:
  field `run`, then the line of `lagrange_sweep.py around`), `every_hop_summary.json` (per run the settings and counts;
  the lists of starts and how each was made; the two kinds among the stored classes; each new string's counts).
- `tests/test_every_hop_data.py`: the starts and their kinds, the blocked classes (by fingerprint, and from their source
  files where those are here; the counts exactly once pull request 229's data is in), every region once, the counts,
  every answer consistent with its bound, each new string a superpermutation that differs from its start only inside its
  region and is stored nowhere else, the census distances, and regions decided again.
