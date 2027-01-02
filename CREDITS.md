# Credits

This project stands on other people's work. The problem, the constructions, the
records and much of the data came from a community that has shared its results openly
for years. Thank you to everyone named here.

Names are written as their owners publish them. If something is missing, wrong, or you
would like to be credited differently, please open an issue.

- [Licences: what is ours and what is not](#licences-what-is-ours-and-what-is-not)
- [The ideas this project is built on](#the-ideas-this-project-is-built-on)
- [Records, strings and proofs](#records-strings-and-proofs)
- [The collections and the community](#the-collections-and-the-community)
- [Methods and software](#methods-and-software)
- [Who made this repository](#who-made-this-repository)

## Licences: what is ours and what is not

The code, the notes and the strings found by this project are under the
[MIT licence](LICENSE). **The MIT licence does not cover the material below.** It belongs
to its authors and keeps the licence they gave it.

| Material here | From | Licence |
|---|---|---|
| `data/egan_7_5906.txt`, `data/egan_7_5906_kernel_666646664466646666_all9.txt`, `data/known/egan_7_5906_all83.txt`: Greg Egan's strings of 5,906 | [superpermutators/superperm](https://github.com/superpermutators/superperm), commit `1922a34` | [AGPL-3.0](LICENSES/AGPL-3.0.txt) |
| `data/known/5907-jupiter.txt` (Bogdan Coanda), `5908-egan.txt` (Greg Egan), `5912-derived-from-872.txt` (Robin Houston), `5913-palindromic.txt` (the classic recursive length, Daniel A. Ashlock and Jenett Tillotson) | the same | [AGPL-3.0](LICENSES/AGPL-3.0.txt) |
| `data/known/5905_pr57/`: strings of 5,905 by Andrei Teodorescu and Theo H. | pull request 57 of the same repository, not merged when we copied it | No licence of their own. Offered to a repository under [AGPL-3.0](LICENSES/AGPL-3.0.txt), and [GitHub's terms](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service) (section D.6) put a contribution under the licence of the repository it is made to |
| `data/known/5905/`: 85 strings of 5,905 by Jakub Halfar, made from Andrei Teodorescu's | [jhalfar/superpermutations](https://github.com/jhalfar/superpermutations), commit `ba0feed` | [Apache-2.0](LICENSES/Apache-2.0.txt) |
| `data/known/n6_minimal_872_all45116.txt.xz`: the 45,116 strings of 872 | the same | [Apache-2.0](LICENSES/Apache-2.0.txt) |
| `docs/n7_restrictions/published_capacity.csv`: Jakub Halfar's capacity tables, two files put into one table | the same, commit `507371d` | [Apache-2.0](LICENSES/Apache-2.0.txt) |
| Julien Launay's string [W-0500](https://superpermutations.com/w/W-0500), stored in `data/corpus/n7/launay_family.txt.lzma` with its symbols renamed. The rest of that file was made here from it | [Superpermutation Almanac](https://superpermutations.com) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `data/route_net_second/`: the 250 main paths read from W-0500 and the strings made here from it, and gaps cut from them | [Superpermutation Almanac](https://superpermutations.com) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `data/fold_second/`: the same 250 main paths with the places of their closed pieces and sets of loops | [Superpermutation Almanac](https://superpermutations.com) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| The plans of the published strings of 408,689 in `experiments/nine_symbols/plans9.txt`, read from the strings or found again here (William Echols, Youhua Li, hchc12399) | [Superpermutation Almanac](https://superpermutations.com) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| The plans inside two of the three strings of `data/corpus/n10/known_plans_with_a_hook.txt.lzma`: those of W-0512 (Andrei Teodorescu) and W-0483 (Bruno Bucciotti). The joinings were made here | [Superpermutation Almanac](https://superpermutations.com) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| The regular plan inside Andrei Teodorescu's [W-0512](https://superpermutations.com/w/W-0512), from which most strings of `data/corpus/n10/annealed_plans_with_a_hook.detour.lzma` and 40 of the 80 of `data/corpus/n10/every_pair_of_knots.detour.lzma` were made here | [Superpermutation Almanac](https://superpermutations.com) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| The regular plan inside Andrei Teodorescu's [W-0394](https://superpermutations.com/w/W-0394), from which the 30 strings of `data/corpus/n11/one_long_chain.detour.lzma` were made here. They keep about 38,870 of its 40,320 rows | [Superpermutation Almanac](https://superpermutations.com) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `experiments/n8_plans/pack_sel.json` and `echols_sel.json`: the plans of the published strings of 46,173 (Theo H., on Jakub Halfar's selection) and 46,178 (William Echols), written out as tables | [Superpermutation Almanac](https://superpermutations.com), W-0078 and W-0073 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

Some of these strings are repeated elsewhere in `data/`, and the same terms apply to the copies:
the 87 strings marked `published` in `data/corpus/index.jsonl`, and
`data/tokens/n7_known_tokens.tsv`, which writes the published strings of seven symbols in another
form (with 134 strings by abalint and one by Tomaz Kristan from the superpermutators collection).

Our searches also came back to some strings that others had published before. They are
marked `published_as` in the corpus, and the credit for them belongs to whoever
published them first. Where a family of strings was grown from a published one,
[the corpus](data/corpus/README.md) says so.

From the NOTICE file of jhalfar/superpermutations, on the strings in `data/known/5905/`:

> the 85 words of 5,905 letters stored there are new and were made from Teodorescu's
> words by replacing the first or the last chain of their kernel.
>
> By Jakub Halfar, with Claude (Opus 5.5) in Claude Code. Jakub Halfar chose the problem
> and directed the work; Claude designed and ran the searches and wrote the code and the text.

## The ideas this project is built on

- **Robin Houston** showed in 2014 that the long-believed minimum fails from six symbols on,
  with the first string of 872 ([*Tackling the Minimal Superpermutation Problem*](https://arxiv.org/abs/1408.5108)),
  by treating the problem as a travelling salesman tour. He found the
  non-standard kernels. Most of our work on seven symbols speaks his language of
  kernels, 1-cycles and 2-cycles, and uses his notation.
- **Greg Egan** turned a result of **Aaron Williams** into a
  [construction for every n](http://www.gregegan.net/SCIENCE/Superpermutations/Superpermutations.html),
  and completed Houston's kernels with trees of 2-cycles to reach 5,906. Kernel plus
  tree is the frame for most searches here, and his 5,906 was our first baseline.
- **Aaron Williams** found the Hamiltonian path behind Egan's construction
  ([*Hamiltonicity of the Cayley Digraph on the Symmetric Group Generated by σ = (1 2 ... n) and τ = (1 2)*](https://arxiv.org/abs/1307.2549)).
- **Andrei Teodorescu** found the first strings of 5,905 on 17 August 2026 and
  [published the kernel and how he searched](https://groups.google.com/g/superpermutators/c/D5sKkV2jBuc/m/bjLMtWZiAQAJ).
  Our own first 5,905 is a completion of his kernel, and many questions in
  these notes start from it. His later strings of ten and eleven symbols taught us their
  symmetric plans, and his [W-0512](https://superpermutations.com/w/W-0512), the record of ten symbols until
  2 January 2027, a way to tie two pieces of one closed walk for nothing. Our 164 strings of 4,034,841 use it.
  Our record of 4,034,836 ([W-0537](https://superpermutations.com/w/W-0537)) starts from the regular plan inside
  W-0512, and our 30 strings of 43,929,494 from the one inside his [W-0394](https://superpermutations.com/w/W-0394).
- **Jay Pantone** gave the [construction](https://github.com/jaypantone/superperm-upper-43-80)
  behind the best strings of eight and more symbols. All our work on eight, nine, ten
  and eleven symbols uses it, and so do the "Pantone-type" strings of seven.
- **Jakub Halfar** published lower bounds, proofs, capacity tables, 85 strings of 5,905, all
  minimal strings of six symbols, and an honest list of what he tried that did not work. That
  list saved us many dead ends, and his tables sharpen our
  [restrictions at 5,904](docs/n7_restrictions/published_tables.md).
- **Bogdan Coanda** described the kernel `66666` and his search for strings of 5,907 in 2019.
  We met the same kind of string again years later ([note](docs/mirror_finish_many_orders.md)).
- **Julien Launay** published a 5,905 on 31 December 2026 that is built differently from all
  earlier ones. The 21,990 strings of the second family in our corpus all descend from it.
- **Bruno Bucciotti**'s strings of ten symbols, with Andrei Teodorescu's, showed us the
  symmetry and the walks behind our own string of 4,034,842
  ([W-0505](https://superpermutations.com/w/W-0505)).

## Records, strings and proofs

**Strings**, from the [Almanac](https://superpermutations.com) as read on 1 January 2027, with
the number of symbols:

| Who | Symbols |
|---|---|
| Daniel A. Ashlock and Jenett Tillotson (1993, *Construction of small superpermutations and minimal injective superstrings*) | 6, 7 |
| Robin Houston | 6, 7 |
| Greg Egan | 7, 8, 9 |
| Bogdan Coanda | 7 |
| Andrei Teodorescu | 7, 10, 11 |
| Michael Audric | 7, 8 |
| brycehenson, scotthops, A1hana, Julien Launay | 7 |
| hchc12399 | 7, 9 |
| Uku Raudvere | 8, 11 |
| rumstd, William Echols, Jay Pantone, Jakub Halfar | 8, 9, 10, 11 |
| Theo H. (Tholsh) | 8, 9, 11 |
| Derek Mahoney | 9 |
| Stefan Djokovic, Jaiden Shin, Youhua Li | 9, 11 |
| Marin Kisic, Bruno Bucciotti | 10, 11 |
| Rick | 11 |

**Five symbols.** Ben Chaffin proved that 153 is the minimum and
[found all eight strings](https://njohnston.ca/2014/08/all-minimal-superpermutations-on-five-symbols-have-been-found/).
Nathaniel Johnston found that the minimum is [not unique](https://arxiv.org/abs/1303.4150), and
told the story of the problem to many of us.

**Six symbols.** Benjamin Grayzel proved that 872 is the minimum. The list of all 45,116 strings is
Jakub Halfar's. Vlad Gheorghe's census of August 2026 gives the same list, and it holds the
classes found earlier by Robin Houston and written out by Greg Egan.

**More strings of 5,906.** abalint derived 134 from the published ones, and Tomaz Kristan found
the strings those rules were learnt from.

**Lower bounds.** They tell us how much room is left. An anonymous 4chan poster gave the first
general one in 2011, which Robin Houston, Jay Pantone and Vince Vatter
[wrote up](https://oeis.org/A180632/a180632.pdf). After it came Uku Raudvere, Zach Hunter,
Xiaolong Liu, Marin Kisic, Jaehun Jung and Jakub Halfar for every n, Jakub Halfar at seven symbols,
William Echols, Jakub Halfar and Osman Kaan Cesur at eight, and Stefan Djokovic at ten.
The idea of the [price bound](docs/price_bound.md) comes from slippylolo's Lean proof of 5,902 for seven
symbols ([superpermutation-seven](https://github.com/slippylolo/superpermutation-seven)). No code was copied.

## The collections and the community

- The [Superpermutation Almanac](https://superpermutations.com), by **Jay Pantone**, checks and
  keeps every record. The records quoted in this repository come from it. Its data
  is under CC BY 4.0. To cite it: Jay Pantone, *Superpermutation Almanac*,
  https://superpermutations.com. Its Detour format writes a string of 44 million letters in a few kilobytes, and
  our strings of eleven symbols are stored in it.
- The [superpermutators collection](https://github.com/superpermutators/superperm) gave us our
  baseline and the means to tell which strings are new. Its history names Greg Egan, Jay Pantone,
  Robin Houston, Miles Gould, Simon Lepasteur, abalint, Nathan, Theo, Roger Light, Cat, nagegerg, Tahg,
  Niles Johnson, Nabbo454, Jakub Halfar, rumstd, Rafael Grigorian, Joshua Moerman,
  Jordan Matelsky and David Cantrell.
- The [superpermutators group](https://groups.google.com/g/superpermutators) and the
  Superpermutations Discord, where people explain how they did it and not only what they found.

## Methods and software

- Edge assembly crossover: Yuichi Nagata and Shigenobu Kobayashi
  ([paper](https://pubsonline.informs.org/doi/fpi/10.1287/ijoc.1120.0506)), and Yuichi Nagata and
  David Soler for one-way costs ([paper](https://riunet.upv.es/bitstream/10251/36442/7/Nagata_definitiva.pdf)).
- Lagrangian bounds: after Michael Held and Richard Karp.
- Archive search (MAP-Elites): Jean-Baptiste Mouret and Jeff Clune ([paper](https://arxiv.org/abs/1504.04909)).
- Stochastic beam search: Wouter Kool, Herke van Hoof and Max Welling ([paper](https://arxiv.org/abs/1903.06059)).
- Python, NumPy, Numba, PyTorch, pytest, [OR-Tools](https://github.com/google/or-tools) and
  [PySAT](https://pysathq.github.io/) with the solvers it carries, CaDiCaL and Glucose among them.
  None of their code is included here.

## Who made this repository

Richard Miller-Smith started the project, chose its directions and ran it. Most of the code, the
searches and the notes were written with AI tools at Richard's request: **Claude** (Anthropic, in
Claude Code) and **Codex** (OpenAI), which also checked each other's work. GitHub Copilot reviewed
pull requests.
