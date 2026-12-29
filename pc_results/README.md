# Results of the open-pair searches on the PC (issue #246)

Finished part files (`pN.txt`) and `roots.txt` of three runs, state of 29 December 2026.

| Zip | Run | Part files | SHA-256 |
|---|---|---|---|
| `l1new.zip` | 81 to 87 rows, 8192 parts | 8191, all but 5788 | `4b2a1e9209316dae6eee09ff9495cb55abd244425cb911ed479c9f0abd1600db` |
| `l2new.zip` | 88 to 96 rows, 8192 parts | 8192, complete | `0c89eb69b043b2733bc00babbdb4ec74d943a9766aeaa53369021870aa5ca2f1` |
| `split-5788.zip` | part 5788 of the first run, pieces 2200 to 7999 of 8000 | 5799, all but piece 7892 | `e3eb23058c3fa50d389fdecc5ac3cce5bbeaa980a62926d8ad246ecdc50019cf` |

Pieces 0 to 2199 of part 5788 were searched elsewhere and are not here. Piece 7892 was still running.

## Programs

SHA-256 of the sources in `experiments/open_pairs` as git stores them (LF line ends), and of the programs built from them.

| File | l1new and l2new | split-5788 |
|---|---|---|
| commit | `3d1d686d70dda20f00e6a77d261f130aff4767fb` | `745683592f1b672f02f59e59ff17556f560d5ad8` |
| `open_pairs.cpp` | `661740afa7f4ba50f18b1c2e94ba7bef3ffce8b42ada42e276d6272a6817e55a` | `4cf4844dc208aacf09f55410abad43d5d67019f1d2fa0bd07768a009357ded41` |
| `ring.hpp` | `da3a8340c74a30b5d6d834ae1fbd0eb7a7e46b880c76cf6c466c10e0df80cf9e` | `e7eae3412aee7c51b6e4ddaeaabb4c677163d13ebeec9ceed384c9397ba1fb29` |
| `chain.txt` | `53afb3d4ff4e91d348744f6b1a308d40eb8ef46e504ded2aed958cb93f965d27` | `53afb3d4ff4e91d348744f6b1a308d40eb8ef46e504ded2aed958cb93f965d27` |
| program | `open_pairs3.exe` `497b185fcca3299e7496f2457b7c7ff580257aba7f006d3a4deded2199dfd8f8` | `open_pairs14.exe` `0623f92c5f5cb33a21ba9f0fdf47bf3083fe8bc73fedbaa0838fb5f4bfbcf36d` |
