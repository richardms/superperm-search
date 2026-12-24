# Crossing finishes, flips, complete lists (issue 73)

Write-up: `docs/cross_finish.md`. Data: `data/cross_finish/`. Tests: `tests/test_cross_finish.py`.

All tools work on a main path written as rows and joins (`superperm/routes.py`) and a finish given as a list
of loops (numbers of 2-cycles in `superperm.kernel.tables(7)`).

| file | what it does |
|---|---|
| `cross.py` | `MainPath.tree` (which 1-cycle each loop hangs from), `MainPath.parts` (the parts in which two finishes of one main path differ), `close` (apply learned swaps subject to round and finish limits), `loops_of` (read the loops off a string), `read` (strings or JSON lines into finishes by main path). `cross.py OUT.jsonl SOURCE...` |
| `flips.py` | the row and column flip in closed form: `all_flips` (all 5,040), `flips_of` (those that apply to a finish), `close_flips` (flips alone, no second finish needed). `flips.py FINISHES` |
| `every.py` | `every(route, barred, keep)`: EVERY finish of a main path, or every completion of the loops kept; "complete" is a proof. `every.py ROUTE [CAP] [SYMBOLS]` |
| `regions.py` | free about K loops of a finish around a loop that is not in it and list every completion. `regions.py ROUTE FINISHES [K] [TRIES]` |
| `collect.py` | runs all of them over the stored main paths and writes `data/cross_finish/` (about six minutes) |

Only `complete` establishes exhaustion for the specified constraints. The statuses `full` and `cap`
mean the finish or step limit was reached. Bars apply to kept and added loops. The optional
`allowed` list restricts additions only.

For `collect.py EXTRA_5905_FOLDER`, supply the complete published comparison set if the local files
do not cover all classes. An unmatched string stops the comparison before replacing the 5,905 list.

Data files:

| file | content |
|---|---|
| `strings_new.jsonl.gz` | every new string: length, main path, rows, value, how it was found, whether it is its own mirror image, symbols that never hop, loops in which it differs from the nearest stored finish of its main path, loops, string |
| `every_finish_5905.jsonl` | the four finishes of each of the 91 known main paths of 5,905, with a fingerprint of each string |
| `strings_5905_reached.txt` | fingerprints (first 16 hex digits of sha256 of the canonical string) of the 98 strings those finishes give |
| `every_finish_record_type_5906.jsonl` | every finish of the 70 record-type main paths of 5,906 |
| `short_main_paths.md`, `summary.md` | the tables of the write-up |
| `sample_big_families.jsonl.gz` | 500 new finishes each for the big 5,907 and 5,908 families, as loops (build with `superperm.routes.build_string(route, loops)`) |
