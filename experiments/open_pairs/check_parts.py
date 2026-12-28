"""Are the part files of a run whole, all there and from one run?  Totals over all of them.

usage: check_parts.py parts DIR PARTS [FIRST LAST]      p files of open_pairs.cpp, numbers FIRST <= N < LAST
       check_parts.py finish DIR MAINS CHUNK             f files of finish.cpp, counted against the list of mains
"""
import re
import sys
from collections import Counter
from pathlib import Path


def read(path, run):
    """Body lines of one file; its run line must be `run` (None: any)."""
    text = path.read_text()
    lines = text.split("\n")
    if not text.endswith("END\n") or lines.count("END") != 1:
        raise ValueError(f"{path} is not whole")
    if not re.fullmatch(r"run [0-9a-f]{16}", lines[0]):
        raise ValueError(f"{path} has no run line")
    if run is not None and lines[0] != run:
        raise ValueError(f"{path} is from another run")
    return lines[0], lines[1:-2]


def parts(folder, count, first=0, last=None):
    folder, last = Path(folder), count if last is None else last
    run, head = read(folder / "roots.txt", None)
    if not any(re.fullmatch(rf"roots \d+ parts {count}", x) for x in head):
        raise ValueError("roots.txt has another number of parts")
    keys = [x.split()[1] for x in head if x.startswith("target ")]
    total, mains = Counter(), []
    for n in ["roots"] + [f"p{k}" for k in range(first, last)]:
        body = read(folder / f"{n}.txt", run)[1]
        rows = [x.split() for x in body if x.startswith("target ")]
        if [x[1] for x in rows] != keys:
            raise ValueError(f"{n} has other targets")
        total["prefixes"] += int(body[0].split()[1])
        words = Counter(x.split()[0] for x in body if re.match(r"\d+:\d+ ", x))
        for x in rows:
            total[x[1] + " ends"] += int(x[3])
            total[x[1] + " mains"] += int(x[5])
            if words and words[x[1]] != int(x[5]):
                raise ValueError(f"{n}: listed mains and count differ")
        mains += [x for x in body if re.match(r"\d+:\d+ ", x)]
    return total, mains


def finish(folder, listing, chunk):
    want = [x.split()[0] for x in Path(listing).read_text().splitlines() if x]
    total, run = Counter(), None
    for n in range((len(want) + chunk - 1) // chunk):
        run, body = read(Path(folder) / f"f{n}.txt", run)
        seen, found = Counter(), Counter()
        for x in body:
            word = x.split()
            if word[0] in ("LEAD", "OPEN"):
                found[word[0]] += 1
            elif len(word) > 2 and word[1] == "mains":
                seen[word[0]] += int(word[2])
                for a, b in zip(word[1::2], word[2::2]):
                    total[f"{word[0]} {a}"] += int(b)
                found["leads"] += int(word[12])
                found["open"] += int(word[14])
        if seen != Counter(want[n * chunk:(n + 1) * chunk]):
            raise ValueError(f"f{n} covers other mains")
        if (found["LEAD"], found["OPEN"]) != (found["leads"], found["open"]):
            raise ValueError(f"f{n}: LEAD or OPEN lines and counts differ")
    return total


if __name__ == "__main__":
    if sys.argv[1] == "parts":
        result = parts(sys.argv[2], *map(int, sys.argv[3:]))[0]
    else:
        result = finish(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    for name, value in sorted(result.items()):
        print(name, value)
    print("all files are there and whole")
