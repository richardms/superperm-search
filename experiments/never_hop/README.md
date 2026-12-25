# Symbols that never hop

Write-up: `docs/never_hop.md` (issue 72). Tests: `tests/test_never_hop.py`.

A symbol hops when the string takes a 2-letter step away from a permutation that starts with it. In every
published string of 5,905 exactly one symbol never hops.

| File | What | Example |
|---|---|---|
| `hops.py` | hops of each symbol, never-hopping symbols, the string with one deleted | `python3 hops.py 7 ../../data/known/5908-egan.txt` |
| `census.py` | the tables of the write-up over all stored families | `python3 census.py [FOLDER_OF_5905] [ALL_SIX_SYMBOL_OPTIMA.xz]` |
| `whole.py` | exact search for a finish with symbols barred from hopping | `python3 whole.py --all ROUTE 2e6` |
| `known_5905.py` | verdict for each barred symbol on the 91 known main paths of 5,905 | `python3 known_5905.py OUT.jsonl 40` |
| `blocked.py` | usable loops by symbol; the three symbols a main path is built on | `python3 blocked.py` |
| `cover.py` | the ring picture (loops of the other symbols are the ring edges) and its check | `python3 cover.py 7` |

`whole.py` uses the search of `experiments/mirror_finish/mirror.py` on the whole problem (no mirror pairs).
"dead" is a proof for that set of barred symbols only.

Data in `data/never_hop/`: `known_5905_paths.jsonl` (one line per main path, then a summary line) and
`census.md` (output of `census.py` with all 100 published strings of 5,905 and all 45,116 six-symbol optima,
which the repository does not store in full).
