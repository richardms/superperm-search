# Known strings as tokens

The scripts behind [docs/token_encoding.md](../../docs/token_encoding.md), first run on 6 December 2026. They need
numpy only and read the strings in `data/`.

| Script | What it prints | Time |
|---|---|---:|
| `corpus.py` | the groups of strings, with a check of each | 1 s |
| `explore1.py` | tokens and words per string | 15 s |
| `explore2.py` | some strings written as words, full turns as a count | 1 s |
| `explore3.py` | brackets, strings equal to their own reversal, runs of full turns | 1 min |
| `explore4.py` | how often each 1-cycle is entered and whether visits cross; bits per string for a predictor | 2.5 min |
| `explore5.py` | entropy and compressed size against random strings; remainders on division by n | 40 s |
| `explore6.py` | stretches of 40 tokens shared between strings | 15 s |

The strings of five symbols and four small groups of six are not stored in this repository. To add them, clone
[github.com/superpermutators/superperm](https://github.com/superpermutators/superperm) and name the clone:

```
SUPERPERM_COLLECTION=/path/to/superperm python experiments/token_analysis/explore1.py
```
