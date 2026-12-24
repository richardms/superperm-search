# Pieces cut out of the record's main paths (issue 79)

Write-up: `docs/path_pieces.md`. Data: `data/path_pieces/`. Tests: `tests/test_path_pieces.py`.

A piece is a run of at least 12 consecutive rows of a known main path of 5,905, with the joins between them. A
piece of value 15 would give a string of 5,905 on a shorter main path, a piece of value 10 a string of 5,906.
Whether a finish would lie in the structural gap of issue 77 requires a separate distance check.

```
python3 experiments/path_pieces/pieces.py list OUT.jsonl [MIN_ROWS]   # all pieces and the plain exact search (about 4 minutes)
python3 experiments/path_pieces/pieces.py any  IN.jsonl OUT.jsonl CAP # undecided pieces of value 15: any finish
python3 experiments/path_pieces/pieces.py bars IN.jsonl OUT.jsonl CAP # undecided pieces: each symbol barred from hopping
```

Result: no new string. All 479 pieces of value 15 are decided (443 dead, 36 are the known main paths in other
spellings). Of the 312 pieces of value 10, 61 are dead and 251 are open. For 45 of the open pieces a finish
would need loops using every hopping symbol. For 206 at least one single-symbol bar remains undecided.

The run with barred symbols in `data/path_pieces/value10_barred.jsonl.gz` was made with four processes by a
scratch script that calls the same function as `pieces.py bars` (`whole(route, (symbol,), 3e6, 0)` of
`experiments/never_hop/whole.py`); it takes about 65 minutes on 4 cores.
