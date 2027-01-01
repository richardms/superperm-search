# Plans of Pantone's construction at 7, 8 and 9 symbols, and their joining

The note with the results is [`docs/nine_symbols.md`](../../docs/nine_symbols.md). The strings are in `data/corpus/n9`.

| file | what it does |
|---|---|
| `plan.hpp` | loops, rows, closed walks; a plan as a line of text |
| `exchange.hpp` | exchanges that turn one plan into another, with or without a symmetry group; the quick guess of Q + J |
| `joiner.hpp` | joins the pieces of a plan with rounds and one open string, builds the string and counts its permutations |
| `cool.cpp` | cools plans with the quick guess alone, from nothing or from a stored plan |
| `join.cpp` | joins plans for real and writes the strings |
| `sample.cpp` | cools plans with the joining inside |
| `flood.cpp` | opens the cheapest plan again and again and prices everything one exchange away |
| `check.cpp` | compares two independent ways of counting, and builds strings |
| `plans9.txt` | eight plans of nine symbols: the two symmetric starts, the two of the record, and four near ones |

Every program lists its options at the top of its file. They need only a C++17 compiler:

```
g++ -O3 -march=native -std=c++17 -o cool9 cool.cpp                 # nine symbols
g++ -O3 -march=native -std=c++17 -DSYMBOLS=8 -o cool8 cool.cpp     # eight, or 7
```

## The records from nothing

```
# seven symbols, 5,907 letters
./cool7 p7.txt --cycles 6 --steps 1000000 --hot 3 && ./join7 p7.txt
# eight symbols, 46,173 letters: the group of the record's plan
./cool8 p8.txt --group 102543,014523 --cycles 3 --steps 60000 && ./join8 p8.txt
# nine symbols, 408,689 letters: a plan with eighteen symmetries (Q 396), then only one of them is kept
./cool9 p9.txt --group 0423651,3125406,3420156r --cycles 3 --steps 40000 --below 493
./cool9 q9.txt --plans p9.txt --group 3420156r --cycles 10 --steps 40000 --hot 1.2 --cold .45 && ./join9 q9.txt
```

The last line takes about 25 seconds in all. `join` prints Q + J, Q, J, the number of pieces and the line of the plan. The length of the string is
5,884, 46,085 or 408,246 plus Q + J. `--save 443 --strings s` writes every string with Q + J up to 443 to a file.

A group is given by words of digits: letter i is called word[i]. An `r` behind a word means that the string is also read backwards.

## A plan as text

Two characters for every loop, in the order in which Python's `itertools.permutations` lists the letters after the first: the door by which the
row comes in and the door by which it leaves, or `--` for a ring. Door d of a loop leads to the loop in which the letters number d − 1 and d − 2
have changed places. A row costs (in + 1 − out) mod K letters, where K is the number of letters (n − 2).

## Tests

`tests/test_nine_symbols.py` builds the programs, runs them on small tasks and checks plans and strings with its own code.
