# Baseline data

`egan_7_5906.txt` is the first of the nine length-5,906 superpermutations Greg Egan
found on 2 March 2019 from Robin Houston's palindromic kernel `666646664466646666`
(the kernel of the original record announcement). The other eight are in
`egan_7_5906_kernel_666646664466646666_all9.txt`, one per line.

Source: https://github.com/superpermutators/superperm
path `superpermutations/7/7_5906/7_5906_nsk666646664466646666_2SYMM_FS.txt`
at commit `1922a3486a1a06040230b3e69f365a46e79ab2f2` (repository licence: AGPL-3.0).
That folder holds 83 length-5,906 solutions in total, across seven kernels.

Announcement: https://groups.google.com/g/superpermutators/c/Ya-H_wwt_HY

## Other known strings (`known/`)

From the same repository and commit, used for comparison in Stage 2:

- `egan_7_5906_all83.txt`: all 83 length-5,906 strings, the seven
  `7_5906/7_5906_nsk*_2SYMM_FS.txt` files joined, one string per line.
- `5907-jupiter.txt`, `5908-egan.txt`, `5912-derived-from-872.txt`,
  `5913-palindromic.txt`: earlier records, copied from `superpermutations/7/`.

## `n7_5905_rebuilt_from_teodorescu_kernel.txt`

A length-5,905 superpermutation built by this project's own solver
(`superperm/complete_tree.py`, OR-Tools CP-SAT, about 2 seconds) from the kernel
`4666446666-6666466636666-666646646666-666646646666-6666366646666-6666446664`
that Andrei Teodorescu published with the 5,905 record on 17 August 2026:
https://groups.google.com/g/superpermutators/c/D5sKkV2jBuc/m/bjLMtWZiAQAJ
The kernel is his; the 66 2-cycles completing it were found here. It has not been
compared with his two published strings, so it may or may not be the same string.
It equals the record length and is not a new record.

## Added for the token analysis (6 Dec 2026)

- `known/5905_pr57/`: Andrei Teodorescu's and Theo H.'s 5,905 strings (9 files: 7 different
  strings up to relabelling, 5 if a string and its reversal count as one),
  from pull request 57 of https://github.com/superpermutators/superperm, folder `superpermutations/7/7_5905/`.
- `known/n6_minimal_872_all45116.txt.xz`: the published list of the minimal n = 6 strings up to
  relabelling (45,116 lines),
  from https://github.com/jhalfar/superpermutations `words/n6/minimal-6-872.txt.xz` (Apache-2.0).
- `tokens/n7_known_tokens.tsv`: every distinct known n = 7 string of 5,905 to 5,913 letters in the
  next-letter token form of `superperm/tokens.py`, one per line.

## Licences

The files on this page that come from other repositories keep the licences named above, not the
MIT licence of this repository. Strings from the superpermutators repository are under
[AGPL-3.0](../LICENSES/AGPL-3.0.txt). Those of its pull request 57 came with no licence of their own and were
offered to that repository, so we treat them the same way. Those from jhalfar/superpermutations are
under [Apache-2.0](../LICENSES/Apache-2.0.txt). [CREDITS.md](../CREDITS.md) has the whole list.
