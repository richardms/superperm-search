# How many really different strings do we have near the record? (issue 77)

24 December 2026. Tools: `experiments/structure_census/`. Data: `data/structure_census/`. Tests:
`tests/test_structure_census.py`.

This snapshot ends at issue 75. Later mirror-search results are compared against it in
[the second-pass report](mirror_finish_second_pass.md).

## Summary

Counting strings overstates the variety we have. Many stored strings are the same construction read in another
order, or differ in a handful of loops. This census compares every stored string of 5,905, 5,906 and 5,907 by
its **structure**: the set of 2-cycles it walks whole or nearly whole, compared under all renamings of the
symbols and both directions of reading.

| length | stored strings | structures (the same walked 2-cycles) | at most 4 apart | share 90% | share 75% | share half |
|---|---|---|---|---|---|---|
| 5,905 | 98 | 8 | 8 | 1 | 1 | 1 |
| 5,906 | 522 | 263 | 49 | 38 | 35 | 6 |
| 5,907 | 1,645 | 1,552 | 324 | 39 | 39 | 9 |

(Columns 4 to 7: classes of strings linked by a chain of strings that close.)

- **5,905: the 98 published strings are 8 structures, and the 8 are one construction with small switches.**
  Each end is long or short. The four finishes give two distinct walked sets for like ends and four
  for mixed ends. Any two of the 98 strings share at least 108 of their 122 to 126 walked 2-cycles.
  So we know one construction of 5,905, in 98 variants.
- **5,906: two unrelated families.** 256 strings are the record's structure with small damage (0 to 22 walked
  2-cycles from a string of 5,905). 254 are Egan's family on short main paths, at least 75 from every string of
  5,905; this family is really varied (Egan's 83 strings are 81 structures, 33 groups at the 75% level).
  12 strings lie apart.
- **5,907:** 1,409 of the 1,645 strings are the corpus: one main path of 20 rows with 1,409 different
  finishes, one group at the 90% level. Another four strings join that group at 75%. The other 38 groups contain 46 record-type
  strings in one group and 186 strings in 37 smaller groups.
- **Nothing lies in between.** Every stored string of 5,906 or 5,907 is either at most 22 walked 2-cycles from
  a string of 5,905 (the record with small damage) or at least 62 away (a short main path with many loops).
- **What our own issues added in substance** is in section 5: the mirror-pair search (#70) and the symmetric
  chains (#48) gave new structures; crossing and flips (#73) gave near relatives; complete lists (#73)
  and re-readings (#75) gave no new structure at 5,906. The annealer harvest (#49) added three
  structures at that length.
- `nearest.py` tells for any string how far its structure is from every stored one.
- **For comparison, six symbols (section 7).** The 45,116 known strings of 872 letters are 6,191 different
  structures in one loosely connected cloud; a typical pair differs in 13 of 29 walked 2-cycles (45%). Strings
  on short main paths with many loops are varied like that on seven symbols too (Egan's 5,906 family 58%, the
  5,907 strings that are not from the corpus 60%). The 98 strings of 5,905 are the outlier: 7%.

## 1. The measure

For every 2-cycle, count how many of its six two-letter steps the string takes (`structure.steps2`; read off the
string, no main path needed). A loop takes 6, a row of 6 of the main path 5, a row of 5 takes 4, shorter rows
fewer. The 2-cycles with at least 4 are the **walked** ones (`structure.walked`): 122 to 126 for the strings
of 5,905, 134 to 138 for Egan's (two of his strings have 134).

- Renaming the symbols and reading backwards move the walked set by one of 10,080 maps on the 2-cycles.
  `shared` takes the best of them: the most walked 2-cycles two strings can have in common. "Apart" is the size
  of the larger set less that number.
- Reading a loop as a final row of 5 preserves membership in the walked set. This does not extend to
  every re-reading in issue 75. Replacing the final rows `366` with three loops adds one walked 2-cycle
  because the row of 3 contributes only two steps. Five of the 28 controls are one apart from the
  earlier store. The other 23 have an exact match.
- The measure ignores the short rows (rows of 4 and fewer), the joins and the order of reading. Two strings
  with the same walked 2-cycles are the same loops and long rows; they can still be different strings, even of
  different length.
- Classes are made by chaining (two strings belong together if a chain of close strings links them), so the
  coarse levels can lump a loose cloud together: at "share half" even the 46 record-type strings of 5,907 are
  chained to the corpus. The levels are conventions; 75% is the most telling one.

## 2. The strings of 5,905

All 98 have another string with exactly the same walked 2-cycles. The classes:

| structure | strings | main paths | ends of the main path | walked |
|---|---|---|---|---|
| 1, 2 | 25 each | 15 | long, long | 122 |
| 3, 4, 5, 6 | 10 each | 10 | long, short | 124 |
| 7, 8 | 4 each | 3 | short, short | 126 |

Long ends are the five types that begin `4666` (`466644`, `46663[213]6[312]4`, `46664[312]5[213]4`,
`46663[213]65[213]4`, `46664[312]55[312]4`, and their mirror images at the other end); short ends are
`6[312]4` and `65[213]4`. Main paths with ends of the same kind walk the same 2-cycles: they differ only in the
rows of 4 or less and the joins at the ends, and in which of the 2-cycles there is read as a row and which as a
loop. So the 28 main paths are three, up to that and the mirror image.

The differences between the structures are 5, 8, 10, 13, 16 and 18 walked 2-cycles, always the same for every
pair of strings of two classes (table in `data/structure_census/summary.md`). Every difference is a sum of
5, 5, 8 and 8:

- 5 for each end that is long in one string and short in the other;
- for mixed ends the four finishes of a main path (issue 73) have distances like the corners of a
  square, with neighbours 8 apart and opposite corners 16 apart. (As sets of loops on the one main path they form a chain: 8, 10
  and 8 loops are exchanged from one finish to the next, 26 between the outer two.)

With both ends alike the mirror image maps the four finishes onto each other in pairs, which leaves 2
structures; with one long and one short end all 4 are different. That gives 2 + 4 + 2 = 8.

This is the finding of issue 73 again from another side (every main path has exactly four finishes) and it adds
that the main paths themselves are nearly one.

## 3. The strings of 5,906

| family | strings | structures | from the nearest 5,905 | what it is |
|---|---|---|---|---|
| record-type | 256 | 11 | 0 to 22 | issue 50's 70 strings, issue 73's 70 complete-list strings, 116 strings of the annealer harvest |
| Egan's | 254 | 247 | 75 to 96 | 78 of Egan's 83, issue 73's 168 crossing and flip strings, the re-readings |
| | 6 | 2 | 75 | Egan's 2 strings on his 26 rows and the 4 strings on two main paths of 28 rows of issue 70 |
| | 4 | 1 | 87 | one of Egan's strings on `666646664466646666` and three harvest strings made from it |
| | 1, 1 | 1 each | 87, 88 | two more of Egan's strings |

- Of the 116 record-type strings from issue 49, 43 match a walked set at 5,905 exactly. The other 73
  are one apart from the nearest such set. The remaining three harvest strings are in Egan’s group
  of four in the table above.
- The two main paths of 28 rows found in issue 70 (`6646646646663[213]66[132]3666466466466`,
  `6646646646664[312]55[312]4666466466466`) walk the same 2-cycles as Egan's strings on his 26 rows: they are
  re-readings. The third, `66664664663[312]66[312]36646646666`, is 66 from everything stored before it.
- On short main paths the finishes of one main path can be far apart: Egan's 52 strings on
  `666466646646664666` fall into 19 groups at the 75% level (all 83: 33 groups). On the record's main paths
  the four finishes are 0 or 8 apart for like ends and 8 or 16 apart for mixed ends.
- At the 75% level the 522 strings are 35 groups: the record-type family (256), one group of 146 strings on
  `666466646646664666`, one of 20 on `666646646636636646646666`, and 32 groups of 1 to 10 strings.

## 4. The strings of 5,907

1,645 strings, 1,552 structures, 39 groups at the 75% level:

| group | strings | from the nearest 5,905 | what it is |
|---|---|---|---|
| corpus | 1,413 | 65 to 91 | the 1,409 corpus strings, all on the main path `66666[4321]66666[4321]66666[4321]66666` (20 rows, 140 walked 2-cycles, 1,409 different structures, 276 groups at "at most 4 apart", one group at 90%), Jupiter's string and 3 harvest strings |
| record-type | 46 | 0 to 2 | annealer harvest from the record (15 exact matches, 29 one apart, 2 two apart) |
| | 25 | 87 | annealer harvest, one structure |
| 36 small groups | 161 | 62 to 95 | the mirror-pair strings of issue 70 with their crossings (issue 73) and re-readings (issue 75), and the three symmetric chains of issue 48 |

In this snapshot the distance to the **nearest** 5,905 never falls in 3–61 for length 5,907 or
23–74 for length 5,906. These gaps are observations about the sample.

## 5. What each source added

Structures are counted within a length. "New" means: no string of an earlier source at that length (in this order) walks the
same 2-cycles. "Apart" is measured to the nearest string of an earlier source of any length. A new set at a given length can therefore have distance zero.

| source | length | strings | structures | new | apart: least, median, most |
|---|---|---|---|---|---|
| published | 5,905 | 98 | 8 | 8 | |
| Egan | 5,906 | 83 | 81 | 81 | 75, 85, 96 |
| published 5,907 (Jupiter) | 5,907 | 1 | 1 | 1 | 65, 65, 65 |
| corpus | 5,906 | 3 | 3 | 3 | 4, 4, 4 |
| corpus | 5,907 | 1,409 | 1,409 | 1,409 | 8, 43, 58 |
| issue 48 symmetric chains | 5,907 | 3 | 3 | 3 | 59, 72, 79 |
| issue 49 annealer harvest | 5,906 | 119 | 4 | 3 | 0, 1, 1 |
| issue 49 annealer harvest | 5,907 | 74 | 8 | 7 | 0, 0, 2 |
| issue 50 record-type | 5,906 | 70 | 8 | 8 | 1, 11, 22 |
| issue 70 mirror pairs | 5,906 | 5 | 3 | 1 | 0, 0, 66 |
| issue 70 mirror pairs | 5,907 | 59 | 54 | 54 | 62, 71, 76 |
| issue 73 crossing and flips | 5,906 | 168 | 167 | 167 | 4, 8, 24 |
| issue 73 crossing and flips | 5,907 | 75 | 73 | 73 | 2, 8, 24 |
| issue 73 complete lists | 5,906 | 70 | 6 | 0 | 0, 0, 0 |
| issue 75 re-readings | 5,906 | 4 | 3 | 0 | 0, 0, 0 |
| issue 75 re-readings | 5,907 | 24 | 20 | 5 | 0, 0, 1 |

Read: the 313 strings of issue 73 are near relatives (the 70 complete-list strings walk the same 2-cycles as
issue 50's strings; the others are 2 to 24 from a known string). Really new structures near the limit came
from whole searches: Egan's, the corpus generator, the symmetric chains and the mirror-pair search.

## 6. Use

```
python3 experiments/structure_census/nearest.py FILE_OF_STRINGS
```

prints for each string the number of walked 2-cycles and how far it is from the nearest stored structure.
"0 apart" means the loops and long rows of a stored string. For a training set, strings at 0 to 4 apart are
near duplicates of each other.

## 7. The same census on six symbols

`experiments/structure_census/six_symbols.py` runs the same census on the 45,116 known strings of 872 letters
on six symbols (project files, `data/known/n6_minimal_872_all45116.txt.xz`; the file holds every string in both
directions of reading, 22,560 different strings up to renaming and direction, 4 of them their own mirror
image). Walked means at least 3 of the 5 two-letter steps of a 2-cycle; strings are compared under the 720
renamings and both directions. It takes 5 minutes.

What the strings are made of: 42,288 of the 45,116 have 25 loops and a main path of 4 rows of 5; 1,544 have 20
loops and 8 rows of 5; 144 have 15 loops and 12 rows of 5; the rest have a shorter row among them. In the
terms of seven symbols all of them are one step above the plain loop construction (873 letters), the step that
5,907 is on seven symbols.

| | six symbols, 872 | seven symbols, 5,907 not from the corpus and not record-type | Egan's 83 of 5,906 | the 98 of 5,905 |
|---|---|---|---|---|
| strings | 45,116 | 190 | 83 | 98 |
| different structures | 6,191 | 137 | 81 | 8 |
| walked 2-cycles per string | 26 to 29 | 136 to 142 | 134 to 138 | 122 to 126 |
| nearest other structure (median) | 3 apart | 4 | 8 | 5 |
| a typical pair of structures | 13 apart, 45% of the larger | 84, 60% | 80, 58% | 9, 7% |
| the two furthest | 19 apart, 66% | 98 | 95 | 18, 15% |
| groups at the 75% level | 1 | 38 | 33 | 1 |

On six symbols a structure holds at most 8 different strings (5,190 structures hold 4, counted up to renaming
and direction). Every structure has another one 1 to 7 walked 2-cycles away, and chains of such small steps
join all 6,191 (one group at the 75% level; 5,278 groups if neighbours may differ in at most 2).

Reading. Wherever a string is a short main path with many loops, the known strings are many and widely
different: six symbols, Egan's family of 5,906, the strings of 5,907. The strings of 5,905 are the one place
where all known strings are a single construction: a long main path that leaves each of its finishes almost no
freedom (four finishes per main path, issue 73). So the lack of variety at the record is a property of this
one construction, not of good strings in general. It says nothing on whether other strings of 5,905 exist; but
a string of 5,905 on a short main path, if there is one, should come with many relatives. The census on six
symbols cannot say more than that, because its best strings are only one step above the loop construction,
and the record on seven symbols is three steps above.

## Files

| file | content |
|---|---|
| `experiments/structure_census/structure.py` | `steps2`, `walked`, `shared`, `classes` |
| `experiments/structure_census/census.py` | gathers the strings, compares all pairs (20 minutes), writes the data |
| `experiments/structure_census/nearest.py` | the nearest stored structure of any string |
| `data/structure_census/strings.jsonl.gz` | one line per string: fingerprint (first 16 hex digits of sha256 of the canonical string), length, source, main path if known, walked, loops, rows of 6 and 5, nearest other string, nearest earlier source, nearest 5,905, class at each level |
| `data/structure_census/walked.npz` | the walked sets (bits), fingerprints, lengths and sources, for `nearest.py` |
| `data/structure_census/summary.md` | the tables |
| `experiments/structure_census/six_symbols.py` | the census on six symbols (section 7) |
| `data/structure_census/six_symbols.json` | its numbers |
| `data/structure_census/six_symbols.npz` | per string its structure number (in the order of the file of strings); per structure the walked 2-cycles (bits), the number of strings and the distance to the nearest other structure |
