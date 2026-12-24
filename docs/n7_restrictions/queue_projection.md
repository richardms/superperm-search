# Conditional profile counts for the 24 December queue

This checks the six jobs in [issue 14, progress 17](https://github.com/richardms/superperm-search/issues/14#issuecomment-8025848257).
No queued job is credited as finished here. Only a completed search with no lead and the stated nesting
coverage could remove its options. The catalogue and all search statuses are unchanged.

The starting point combines the [long table](https://github.com/richardms/superperm-search/blob/7c3a5839d9a63e153b5e5dde5a084d025a8bd1b4/docs/n7_restrictions/long_companions.csv)
from #43 and the [short table](https://github.com/richardms/superperm-search/blob/09a241d9ba52cb14ed56794e70f39dc87a2cd806/docs/n7_restrictions/short_companions.csv)
from #57. Accepting their reported searches leaves **344 options in 119 profiles** of the original 755 in 173.
Of the ordinary-main profiles, 54 have no option left. Each row below assumes the preceding rows as well.

| Companion rows and holes | Main rows | Options in job | Additional ordinary profiles emptied | Options left | Profiles left |
|---|---|---:|---:|---:|---:|
| (21,14) | 65–76 | 12 | 10 | 332 | 109 |
| (10,10) | 85–87 | 3 | 0 | 329 | 109 |
| (15,12), remaining readings | 76–81 | 6 | 5 | 323 | 104 |
| (6,7) including (7,8) by nesting | 88–89 | 4 | 1 | 319 | 103 |
| (10,6) and (12,8) | 79–80 | 4 | 2 | 315 | 101 |
| (4,0) including (5,1) by nesting, with a four | 89–92 | 7 | 2 | 308 | 99 |

This projects **36 options and 20 profiles**, giving 74 empty profiles on this baseline. The three
additional profiles compared with progress 17 can be checked directly in
[mixed_options.csv](https://github.com/richardms/superperm-search/blob/9c8314bfec857d3ad48ea4f4bd69889f5b01cfa0/docs/n7_restrictions/mixed_options.csv).

- At (74,4) and (75,3), the long table covers (22,15) through row 75 and (23,16) through row 74.
  That leaves only (21,14) for each ordinary main. Stage 7 also has these two (r,G) pairs, but its
  mains have a four. They are separate profiles from the stage 8 mains.
- At (89,13) the four options are (6,7), (7,8), (4,0) and (5,1). The fourth job would remove the
  first pair and the last job the other pair. Neither job alone empties this profile.

If the four separate stage 7 options of #34 are also accepted, the starting point is **340 options
in 116 profiles** and the corresponding projection is **304 in 96**. No queued job covers a stage 7 option.

## Reproduce the arithmetic

In a scratch copy of #43 at 7c3a583, overlay the short-companion files from #57 at 09a241d.
Run the following from the repository root with assertions enabled. The two checkers supply the baseline.
The loop subtracts only the listed ordinary-main jobs in order. It does not validate future traversals.

```python
from collections import Counter
from docs.n7_restrictions import long_companions as lc

left = {p: n - done for p, (n, done) in lc.short.check_profiles(False).items()}
ordinary = [o for o in lc.table("mixed_options.csv") if o["x"] == "0"]
sizes = set(lc.read_sizes()) | lc.FIRST
def companion(o):
    return int(o["companion_rows"]), int(o["companion_holes"])
def profile(o):
    return int(o["r"]), int(o["G"])
for o in ordinary:
    if o["companion_excess"] == "0" and companion(o) in sizes:
        left[profile(o)] -= 1
assert sum(left.values()) == 335 and list(left.values()).count(0) == 54
jobs = [
    ([(21, 14)], 65, 76), ([(10, 10)], 85, 87), ([(15, 12)], 76, 81),
    ([(6, 7), (7, 8)], 88, 89), ([(10, 6), (12, 8)], 79, 80),
    ([(4, 0), (5, 1)], 89, 92),
]
for types, low, high in jobs:
    job = Counter(profile(o) for o in ordinary
                  if companion(o) in types and low <= int(o["r"]) <= high)
    assert all(left[p] >= count for p, count in job.items())
    print(sum(job.values()), sorted(p for p in job if left[p] == job[p]))
    for p, count in job.items():
        left[p] -= count
assert sum(left.values()) == 299 and list(left.values()).count(0) == 74
```

The nine stage 7 options in seven profiles are outside this loop. Add them back before applying any
separate stage 7 results.
