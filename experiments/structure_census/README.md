# Census by structure (issue 77)

Write-up: `docs/structure_census.md`. Data: `data/structure_census/`. Tests: `tests/test_structure_census.py`
(3 seconds).

```
python3 experiments/structure_census/nearest.py FILE          # how new is a string? distance to the nearest stored structure
python3 experiments/structure_census/structure.py FILE        # walked 2-cycles of each string and what the strings share
python3 experiments/structure_census/census.py [FOLDER] [--cache S.npz]   # rebuild the data (20 minutes; FOLDER: more published strings of 5,905)
```

The structure of a string is the set of 2-cycles in which it takes at least 4 of the 6 two-letter steps (a loop,
or a row of 5 or 6 of the main path). Two strings are compared under all 5,040 renamings and both directions.
