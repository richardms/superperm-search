# Palindrome counts for the seven-symbol search through 40 rows

[Issue #109](https://github.com/richardms/superperm-search/issues/109) drops the symmetry requirement and allows only rows of 6, 4 or 3, joined by 321 or [4321]. The first list in [#102](https://github.com/richardms/superperm-search/issues/102) also tries a **central row of 2**. Remove those paths before comparing. Parse the rows first, since the join [4321] itself contains the digit 2.

These are counts of distinct palindrome texts of value at least 15 and divisible by 5. A pass means every off-path 1-cycle belongs to a whole 2-cycle meeting the path at most once. Open cases are passes without a decision for an unrestricted whole-2-cycle finish in the [pinned archive](https://github.com/richardms/superperm-search/blob/0854a35116c5ceb6e9c1f973af2cb8f02f5dc459/data/long_palindromes/verdicts_pure.jsonl.gz).

| Maximum rows | Family | Listed | Pass | Open |
|---:|---|---:|---:|---:|
| 36 | #102 first list | 47 | 41 | 13 |
| 36 | Also in #109 | 40 | 34 | 12 |
| 36 | With a central 2 | 7 | 7 | 1 |
| 40 | #102 first list | 215 | 155 | 14 |
| 40 | Also in #109 | 184 | 136 | 13 |
| 40 | With a central 2 | 31 | 19 | 1 |

For example, `6666466646646662666466466646666` has 31 rows and remains open in #102. Its central 2 puts it outside #109. The other 13 open paths through 40 rows are in both families.

A separate forward traversal starting at 1234567 matched the filtered sets text for text, both before and after the first test. Among the 209,448 passing texts through 40 rows in #109, 136 equal their mirror. The two joins are self-mirror, so reversal pairs the others. That gives (209,448 + 136) / 2 = **104,792** representatives. This counts candidates and makes no new exclusion.

## Reproduce the reference counts

Run the following from the repository root at [0854a35](https://github.com/richardms/superperm-search/tree/0854a35116c5ceb6e9c1f973af2cb8f02f5dc459) on the research branch with NumPy available. The [Python lister](https://github.com/richardms/superperm-search/blob/0854a35116c5ceb6e9c1f973af2cb8f02f5dc459/experiments/mirror_finish/list_paths.py) takes a half-length bound. Filter the full length as a central row can add one more row.

```python
import gzip
import json
from experiments.mirror_finish import list_paths
from superperm.routes import parse

paths = set()
list_paths.grow(20, 15, ["321", "4321"], [6, 4, 3], lambda t, v: paths.add(t))
with gzip.open("data/long_palindromes/verdicts_pure.jsonl.gz", "rt") as f:
    passed = {r["route"]: r["result"] for r in map(json.loads, f) if r["rows"] <= 40}

for limit in (36, 40):
    listed = {t for t in paths if len(parse(t)) <= limit}
    strict = {t for t in listed if all(d in (6, 4, 3) for d, _ in parse(t))}
    for group in (listed, strict, listed - strict):
        hits = group & passed.keys()
        print(limit, len(group), len(hits), sum(passed[t] == "open" for t in hits))
```

## Closed chains account for 20 more paths

The [value-15 list in #109](https://github.com/richardms/superperm-search/blob/69c5c099a1fd2854250d1c8cc0f8fca9eecb16e1/docs/every_path.md#32-value-15-or-more-up-to-40-rows) leaves 11,547 representatives undecided in that run. The palindrome and repeated-unit results account for 54. Comparing the remaining 11,493 with [chains alone with loops in #112](https://github.com/richardms/superperm-search/issues/112#issuecomment-8074822744) accounts for another **20**. This leaves **11,473** without a verdict across these archives, counting each path and its reverse once. Of these, 11,149 were untried in #109 and 324 timed out there. All 13 unresolved palindromes common to the two lists above remain in the count.

| Rows | Matching paths | Already ruled out | Still open |
|---:|---:|---:|---:|
| 32 | 8 | 5 | 3 |
| 36 | 16 | 15 | 1 |

All 24 matches were untried in #109. Nine negative verdicts come from direct search and eleven from the archived SAT results. The two SAT decisions added since the [earlier comparison](https://github.com/richardms/superperm-search/commit/8c55b094d36ab8b929d4f5d30622ee8489b865d1) each resolve one 32-row path. The four open paths come from three chains because one chain has two distinct cuts. These are **existing decisions** for unrestricted whole-2-cycle finishes at length 5,905. The raw tables and the 5,904 count are unchanged.

A stored chain closes by 321. Cutting it at a [4321] join instead puts the old closing 321 inside the path and removes one excess join letter. Its value rises from 10 to 15. Start at the entry after the new cut. The same rotation classes and exit permutations occur in cyclic order, including the final exit, so the same whole loops are forbidden. The finish problem depends only on the classes already present and the allowed loops. Renaming the start or reversing the string preserves existence of a finish. No symmetry of the finish is required.

Run this check with NumPy from the root of the [research snapshot](https://github.com/richardms/superperm-search/tree/5047234a3f14273c9a0f3f703a57c94b94cd9b7d). It reads only the chain-alone results from #112, independently of the replay of main paths beside chains.

```python
import gzip
import json
from collections import Counter
from superperm.routes import join_table, lay, mirror, parse, unparse


def read(name):
    with gzip.open("data/" + name + ".jsonl.gz", "rt") as f:
        yield from map(json.loads, f)


def key(text):
    return min(text, mirror(text))


pending = {r["route"]: r for r in read("every_path/verdicts_value15_to_40_rows")
           if r["value"] == 15 and r["result"] == "open"}
assert len(pending) == 11547 and all(t == key(t) for t in pending)
for name in ("long_palindromes/verdicts_pure", "powers/verdicts_squares",
             "powers/verdicts_three_and_more_copies"):
    for r in read(name):
        if r["value"] == 15 and r["rows"] <= 40 and r["result"] == "dead":
            pending.pop(key(r["route"]), None)
assert len(pending) == 11493


def exits(k):
    return set(k.exits2) | set(k.joins) | {k.end}


matches = {}
for r in read("chain_parts/closed_chains_verdicts"):
    if r["run"] != "alone_with_loops":
        continue
    text = r["chain"]
    rows = parse(text)
    rows[-1] = (rows[-1][0], "321")
    for i, (length, join) in enumerate(rows):
        if r["value"] + 5 * (len(join) - 3) != 15:
            continue
        cut = unparse(rows[i+1:] + rows[:i] + [(length, "")])
        t = key(cut)
        if t not in pending:
            continue
        a = lay(text)
        b = lay(cut, 7, a.entries[(i+1) % len(rows)])
        assert a.closes and a.score == 10 and join == "4321" and b.score == 15
        assert join_table(7, join)[b.end] == b.start
        assert set(a.cycles) == set(b.cycles) and exits(a) == exits(b)
        assert a.forbidden == b.forbidden and pending[t]["tool"] == "none"
        assert t not in matches or matches[t] == r
        matches[t] = r

assert Counter((r["rows"], r["result"]) for r in matches.values()) == {
    (32, "dead"): 5, (36, "dead"): 15, (32, "open"): 3, (36, "open"): 1}
dead = {t for t, r in matches.items() if r["result"] == "dead"}
assert Counter(matches[t]["tool"] for t in dead) == {"settle": 9, "sat": 11}
assert len({r["chain"] for r in matches.values() if r["result"] == "open"}) == 3
left = pending.keys() - dead
assert Counter(pending[t]["tool"] for t in left) == {"none": 11149, "sat": 324}
assert sum(t == mirror(t) for t in left) == 13
print(len(left))
```

## Step-up searches account for 16 more paths

[Issue #75](https://github.com/richardms/superperm-search/issues/75) tried changing one end of a known path. Its [unrestricted SAT pass](https://github.com/richardms/superperm-search/blob/5047234a3f14273c9a0f3f703a57c94b94cd9b7d/docs/sat_finish_second_pass.md#5-the-step-up-main-paths-of-issue-75) resolves **12** of the 11,473 above, six each at 36 and 37 rows. That leaves 11,461. The [earlier direct search](https://github.com/richardms/superperm-search/blob/5047234a3f14273c9a0f3f703a57c94b94cd9b7d/data/carry_finish/step_up_5906.jsonl) resolves **four more**, one each at 32, 35, 36 and 37 rows. These four already had negative verdicts before the SAT pass. All 16 were untried in #109.

That leaves **11,457** distinct value-15 paths without a verdict in the compared archives (11,133 untried and 324 timed out in #109). All 13 common open palindromes and all four open chain cuts remain. Count only explicit negative decisions for unrestricted whole loops. Failure to carry over a particular finish, a barred-symbol result, a timeout or an unrun case gives no such decision.

Continue the check above in the same session.

```python
def negatives(path, field):
    with open("data/" + path + ".jsonl") as f:
        return {key(d["route"]) for d in map(json.loads, f) if d[field] == "dead"}


sat = left & negatives("sat_finish/step_up", "result")
plain = left & negatives("carry_finish/step_up_5906", "plain_search")
assert Counter(len(parse(t)) for t in sat) == {36: 6, 37: 6}
assert Counter(len(parse(t)) for t in plain) == {32: 1, 35: 1, 36: 1, 37: 1}
assert sat.isdisjoint(plain)
remaining = left - sat - plain
assert Counter(pending[t]["tool"] for t in remaining) == {"none": 11133, "sat": 324}
assert sum(t == mirror(t) for t in remaining) == 13
assert len(remaining & matches.keys()) == 4
print(len(remaining))
```

## Short paths for the finishing experiments

The [repair search in #129](https://github.com/richardms/superperm-search/issues/129) and [message passing in #130](https://github.com/richardms/superperm-search/issues/130) target 27–34 rows. The pinned comparison leaves **543** such paths before later solver passes. Of these, 422 have 27–33 rows and 121 have 34. This is a baseline for comparing runs. It does not say how many still need work after unpublished passes.

For a value-15 path with `m` rows and `j` joins of type [4321], the score formula gives `15 + 5(m + j)` visited rotation classes. Each whole 2-cycle attaches at one class and adds five. Covering all 720 therefore requires exactly **141 − m − j** whole loops. For example, `664664666466646646666[4321]6666466646666` visits 190 classes and needs 106 loops. The loop count is necessary for a finish and gives no guarantee that one exists.

| Required loops | 106 | 107 | 108 | 109 | 110 | 111 | 112 | 113 | 114 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Paths | 23 | 101 | 273 | 74 | 48 | 10 | 11 | 0 | 3 |

Continue with the same `remaining` set. For a later pass, compare its route keys up to reversal and remove only completed, unrestricted decisions. A stalled repair or an exhausted beam leaves the path open.

```python
short = [t for t in remaining if 27 <= len(parse(t)) <= 34]
assert len(short) == 543 and sum(len(parse(t)) == 34 for t in short) == 121
budgets = Counter()
for t in short:
    k = lay(t)
    loops = 141 - len(parse(t)) - t.count("[4321]")
    assert k.score == 15 and len(set(k.cycles)) + 5 * loops == 720
    budgets[loops] += 1
assert budgets == {106: 23, 107: 101, 108: 273, 109: 74, 110: 48, 111: 10, 112: 11, 114: 3}
```

## One barred-symbol timeout already has a verdict

The [27–33 row pass in #109](https://github.com/richardms/superperm-search/blob/5047234a3f14273c9a0f3f703a57c94b94cd9b7d/docs/every_path.md#33-the-shortest-ones-with-one-symbol-barred) left three cases open. For the palindrome `666646664664666466466646666` with **symbol 3 barred**, [#70](https://github.com/richardms/superperm-search/issues/70#issuecomment-8033835762) records a completed negative SAT result after 3,107.5 seconds. Both runs allow asymmetric finishes. Matching the exact route and one-based symbol gives **436 of 438** paths ruled out for a finish in which some symbol never hops, up from 435 in that pass alone.

Combining this with [the reported 34–40 row pass](https://github.com/richardms/superperm-search/issues/109#issuecomment-8080190824) gives **11,544 of 11,547** for this restriction. The later pass contributes 11,108 of 11,109 and is outside the pinned snapshot. Three barred cases remain in this comparison, at 27, 29 and 35 rows. The unrestricted baseline of 11,457 and the 5,904 count are unchanged.

Continue with the same snapshot. Match the stored orientation directly because reversing a path can rename the barred symbol.

```python
bars = list(read("every_path/verdicts_value15_27_to_33_rows_one_symbol_barred"))
assert len({d["route"] for d in bars}) == 438
assert Counter(d["result"] for d in bars) == {"dead": 3035, "open": 3}
timeouts = {(d["route"], tuple(d["never_hop"])) for d in bars if d["result"] == "open"}
with open("data/sat_finish/mirror_value15_one_bar.jsonl") as f:
    ruled_out = {(d["route"], tuple(d["never_hop"])) for d in map(json.loads, f)
                 if d["result"] == "dead"}
assert timeouts & ruled_out == {("666646664664666466466646666", (3,))}
assert timeouts - ruled_out == {("666466646664664666466646666", (4,)),
                                ("66664666466466644666466646666", (3,))}
```

### After the longer SAT passes

[Section 7 at 70bc90d](https://github.com/richardms/superperm-search/blob/70bc90d170823a256bd2e74c5b1c0a6152a301aa/docs/every_path.md#7-later-passes-on-the-value-15-list-25-and-26-december) now records 9,681 unrestricted negatives and **1,866 still open** out of the original 11,547. Its two barred runs leave four of the open paths undecided under that restriction. Including the completed #70 case above changes the 27-row barred count from one to two out of three. Across all rows **1,863 of 1,866** then have no finish with a symbol absent from the loops, leaving three undecided under this restriction. The stronger result that every symbol needs at least two loops still covers 1,799 paths.

Run the preceding barred comparison and this check on 70bc90d. Both runs use the same orientation and one-based symbol. The extra verdict applies only to zero loops of symbol 3. It leaves the unrestricted count unchanged.

```python
state = {d["route"]: d for d in read("every_path/state_value15_27_to_40_rows")}
assert Counter(d["result"] for d in state.values()) == {"dead": 9681, "open": 1866}
left_open = {t for t, d in state.items() if d["result"] == "open"}
assert sum(state[t]["at_most_one_loop"] == "dead" for t in left_open) == 1799
long_bars = list(read("every_path/verdicts_value15_34_to_40_rows_one_symbol_barred"))
assert len(long_bars) == 77679
missing = {(d["route"], tuple(d["never_hop"])) for d in bars + long_bars
           if d["result"] == "open" and d["route"] in left_open}
assert len(missing) == 4
assert {t for t, z in missing} == {t for t in left_open if state[t]["barred"] == "open"}
assert missing & ruled_out == {("666646664664666466466646666", (3,))}
assert len(left_open - {t for t, z in missing - ruled_out}) == 1863
```
