# Results of the open-pair searches on the PC (issue #246)

Finished part files (`pN.txt`) and `roots.txt` of three runs, state of 29 December 2026.

| Zip | Run | Part files | SHA-256 |
|---|---|---|---|
| `l1new.zip` | 81 to 87 rows, 8192 parts | 8191, all but 5788 | `4b2a1e9209316dae6eee09ff9495cb55abd244425cb911ed479c9f0abd1600db` |
| `l2new.zip` | 88 to 96 rows, 8192 parts | 8192, complete | `0c89eb69b043b2733bc00babbdb4ec74d943a9766aeaa53369021870aa5ca2f1` |
| `split-5788.zip` | part 5788 of the first run, pieces 2200 to 7999 of 8000 | 5800, complete | `11ad638cc130fb4201a951ae143dbdcd02e715c26355c79b758d3b40bb09c5b8` |

Pieces 0 to 2199 of part 5788 were searched elsewhere and are not here.

## Programs

SHA-256 of the sources in `experiments/open_pairs` as git stores them (LF line ends), and of the programs built from them.

| File | l1new and l2new | split-5788 |
|---|---|---|
| commit | `3d1d686d70dda20f00e6a77d261f130aff4767fb` | `745683592f1b672f02f59e59ff17556f560d5ad8` |
| `open_pairs.cpp` | `661740afa7f4ba50f18b1c2e94ba7bef3ffce8b42ada42e276d6272a6817e55a` | `4cf4844dc208aacf09f55410abad43d5d67019f1d2fa0bd07768a009357ded41` |
| `ring.hpp` | `da3a8340c74a30b5d6d834ae1fbd0eb7a7e46b880c76cf6c466c10e0df80cf9e` | `e7eae3412aee7c51b6e4ddaeaabb4c677163d13ebeec9ceed384c9397ba1fb29` |
| `chain.txt` | `53afb3d4ff4e91d348744f6b1a308d40eb8ef46e504ded2aed958cb93f965d27` | `53afb3d4ff4e91d348744f6b1a308d40eb8ef46e504ded2aed958cb93f965d27` |
| program | `open_pairs3.exe` `497b185fcca3299e7496f2457b7c7ff580257aba7f006d3a4deded2199dfd8f8` | `open_pairs14.exe` `0623f92c5f5cb33a21ba9f0fdf47bf3083fe8bc73fedbaa0838fb5f4bfbcf36d` |

## Finish tests

`finish6.exe` (`6fc38829d66acf2235c3416a6f588b3cea5a90c9f2ea1b7c369bd2f020b8f9b7`), built from commit `4e55d71dd7c6b8dd34a69bd9b797624159277371`: `finish.cpp` `d3dd2807b5ee2b78ee090645d434694dc72ab171149838ec5f159b1bb204b7c3`, `ring.hpp` `d2cc2ecd90140d534af145579fa7626e37e32330d459775facef910c99ecdced`, `options.txt` `a238ff958a909b02e74fba478b565d8013cbac1ca08c2c1d097786f3ba0963bd`. Run as `finish6.exe MAINS THREADS OUT 20 options.txt chain.txt`. The lists of mains were made with the first build of `open_pairs.cpp` (commit 385ee3d); their hashes equal those in `data/open_pairs/mains.tsv.gz`.

| Zip | Pair | Mains | SHA-256 of the list | Leads | Open | SHA-256 of the zip |
|---|---|---|---|---|---|---|
| `fin43.zip` | 43:233 | 30,096 | `0966ef964676b13bdb8b49f8399b7e25b8e412f455c527d14df8eb0767114216` | 0 | 0 | `a8c278202269e4c618bf1749864ad19d7f7e884e63d0d7d2b2858bf26b5a4b4f` |
| `fin44.zip` | 44:238 | 110,306 | `e72bfd58da7218f0c6c0b4105b1fdbb0dbd31b214f9fa4b1e63ca2dbc24d4b9a` | 0 | 0 | `31c2a811456d40ac5f7779a3e03f070acdd5cb57501b48433e5e0fa6382e5ea2` |
| `fin42.zip` | 42:228 | 12,864 | `06798f5a27271c700eebc79c66e279b921cc256015b40692597049ac8ba000d5` | 0 | 0 | `105f1332f590c863f7a57e1ff3f456cb69fc42a19b70cff9902393837e168129` |

`fin42.zip` is complete: 3216 files of 4 mains each (`finish6.exe m42s.txt THREADS fin42 4 options.txt chain.txt`, run line `6d346e32dc376124`). Its list is `pc_input/m42s.txt`. 61 of the files were made in the cloud (`pc_input/fin42_cloud.zip`), the other 3155 on the PC, 30 to 31 December 2026.

## 59 to 67 rows

The zips here lack five of the 8000 pieces of part 1735: 6024, 6271, 6296, 6298, 7827, which the PC had not finished on 30 December 2026, 12:00. They were done in the cloud afterwards, so the search is complete: all 8000 pieces are in `data/open_pairs/parts.tsv.gz` on `main` (run `part1735`). No main has room.

| Zip | Run | Part files | Program | SHA-256 |
|---|---|---|---|---|
| `x15new.zip` | 15 pairs with 59 to 67 rows, 2048 parts | 2047, all but 1735 | `open_pairs3.exe` | `cd3c84c6670a37a465f9afa117f0c90a70602b22e9b0a18da830094fb656f936` |
| `split-x15-1735.zip` | part 1735 of that run (`SPLIT=1735/2048`), 8000 pieces | 7995 | `open_pairs14.exe` | `81e2ada549e562e391d0c0ffc797df6dd3dc601e2c4b4e2807d44e342855b476` |

Targets: `59:318,60:323,61:328,61:329,62:333,62:334,63:338,63:339,64:343,64:344,65:348,65:349,66:353,66:354,67:358`.

## Fast finish tests

`finish_groups.exe` (`3daa072a2284f4af216b06479d1653eb9dba96a2258011bea6a721a2c6ac0c63`), built from commit `1e8410ee890b3618c37550243cacd9bafdbaf4b8`: `finish_groups.cpp` `a68a32447f5224b5d4373d7ca6792c4801194e5e8e2fa20a6c738ba85bd3fbb3`, `groups.hpp` `74d11399c80ede366bb4dfb4e145cc0d8cfb67ff37b497fe7b10144c7a5e2838`, `priced.hpp` `41b906801ae929166c87b2dadd5c77e9da1aab23c9e36fd44a014181e2b530e7`, `ring.hpp` `d2cc2ecd90140d534af145579fa7626e37e32330d459775facef910c99ecdced`, `open_pairs.cpp` `4cf4844dc208aacf09f55410abad43d5d67019f1d2fa0bd07768a009357ded41`, `options.txt` `a238ff958a909b02e74fba478b565d8013cbac1ca08c2c1d097786f3ba0963bd`, `chain.txt` `53afb3d4ff4e91d348744f6b1a308d40eb8ef46e504ded2aed958cb93f965d27`. Run as `finish_groups.exe MAINS THREADS OUT CHUNK options.txt chain.txt`. Each zip holds the result files and the list of mains (`mN.txt`). All runs here are complete.

| Zip | Pair | Mains | Files | CHUNK | Run line | SHA-256 of the list | Leads | Open | SHA-256 of the zip |
|---|---|---|---|---|---|---|---|---|---|
| `fin37.zip` | 37:201 | 8,048 | 4024 | 2 | `f0a74e416e634f35` | `1c8e26137f21f2dcb6f57fee0c84c4bab5e4653cf48b939cbc71af21469e1eec` | 0 | 0 | `26aeafdfeb9f0cbe1e92b1bd3aace21fc1f3dc82c7d6d3d3afac8b9a79c31442` |
| `fin39.zip` | 39:212 | 7,311 | 457 | 16 | `8e871417e3284b8b` | `8da0a9c2c960d2284dcec5ed7ca45b2cec2e56b632c6ce23fcad670894ade7be` | 0 | 0 | `8e772af140f1f1356a036179f441ea97f6d14ccb2d079d1544ae0c08141319a2` |
| `fin38.zip` | 38:206 | 30,831 | 1927 | 16 | `3c6a0219212f0207` | `6f7a5675ac73890f92a317a3fa10ed19302b6ae9a2e7e8f49aff2c49ca40c4c4` | 0 | 0 | `0c65dc14f17107f4bd9521afe84ff124e5e919f9ebc4b5960c38e22b1e3dbee7` |
