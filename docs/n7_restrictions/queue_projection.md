# Conditional profile counts for the 24 December queue

This checks the revised six jobs in [issue 14, progress 18](https://github.com/richardms/superperm-search/issues/14#issuecomment-8026757697).
No queued job is credited as finished here. Only a completed search with no lead and the stated nesting
coverage could remove its options. The catalogue and all search statuses are unchanged.

The starting point combines the [long table](https://github.com/richardms/superperm-search/blob/7c3a5839d9a63e153b5e5dde5a084d025a8bd1b4/docs/n7_restrictions/long_companions.csv)
from #43 and the [short table](https://github.com/richardms/superperm-search/blob/09a241d9ba52cb14ed56794e70f39dc87a2cd806/docs/n7_restrictions/short_companions.csv)
from #57. Accepting their reported searches leaves **344 options in 119 profiles** of the original 755 in 173.
Of the ordinary-main profiles, 54 have no option left. Each row below assumes the preceding rows as well.

| Companion rows and holes | Main rows | Options in job | Additional ordinary profiles emptied | Options left | Profiles left |
|---|---|---:|---:|---:|---:|
| (21,14) | 65–76 | 12 | 10 | 332 | 109 |
| Four-row class set, small stage | 88–89 | 6 | 2 | 326 | 107 |
| (10,10) | 85–87 | 3 | 0 | 323 | 107 |
| (15,12), remaining readings | 76–81 | 6 | 5 | 317 | 102 |
| (10,6) and (12,8) | 79–80 | 4 | 2 | 313 | 100 |
| Four-row class set, large stage | 90–92 | 8 | 3 | 305 | 97 |

This projects **39 options and 22 profiles**, giving 76 empty profiles on this baseline.
[Progress 17](https://github.com/richardms/superperm-search/issues/14#issuecomment-8025848257)
would have covered 36 options and 20 profiles. The new queue adds both ordinary companions at
(90,12) and the (6,7) companion at (91,11), finishing those two profiles if all searches succeed
in ruling out their options.

The four-row class set of `6666[3421]` is contained up to relabelling in both (5,1) readings
with a four, all four (6,7) readings and all 16 (7,8) readings. Both stages must use bounds valid
for ordinary companions too. The catalogue entries can be checked in
[mixed_options.csv](https://github.com/richardms/superperm-search/blob/9c8314bfec857d3ad48ea4f4bd69889f5b01cfa0/docs/n7_restrictions/mixed_options.csv).

- At (74,4) and (75,3), the long table covers (22,15) through row 75 and (23,16) through row 74.
  That leaves only (21,14) for each ordinary main. Stage 7 also has these two (r,G) pairs, but its
  mains have a four. They are separate profiles from the stage 8 mains.
- At (88,14) the four-row set is only a source for nesting. The two options are (6,7) and (7,8).
  At (89,13) all four types occur, so the small stage alone would now finish this profile.
- The large stage has four options at (90,12), three at (91,11) and one at (92,10).

If the four separate stage 7 options of #34 are also accepted, the starting point is **340 options
in 116 profiles** and the corresponding projection is **301 in 94**. No queued job covers a stage 7 option.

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
def readings(t, h, y):
    return [frozenset(lc.short.classes_of(lc.short.walk(w, closed=True)[0]))
            for w in lc.short.listed_readings(t, h, y)]

source, = readings(4, 0, 1)
for args, n in [((5, 1, 1), 2), ((6, 7, 0), 4), ((7, 8, 0), 16)]:
    targets = readings(*args)
    assert len(targets) == n
    assert all(lc.short.relabellings_into(source, target) for target in targets)

nested = [(4, 0), (5, 1), (6, 7), (7, 8)]
jobs = [
    ([(21, 14)], 65, 76), (nested, 88, 89), ([(10, 10)], 85, 87),
    ([(15, 12)], 76, 81), ([(10, 6), (12, 8)], 79, 80), (nested, 90, 92),
]
for types, low, high in jobs:
    job = Counter(profile(o) for o in ordinary
                  if companion(o) in types and low <= int(o["r"]) <= high)
    assert all(left[p] >= count for p, count in job.items())
    print(sum(job.values()), sorted(p for p in job if left[p] == job[p]))
    for p, count in job.items():
        left[p] -= count
assert sum(left.values()) == 296 and list(left.values()).count(0) == 76
```

The nine stage 7 options in seven profiles are outside this loop. Add them back before applying any
separate stage 7 results.
