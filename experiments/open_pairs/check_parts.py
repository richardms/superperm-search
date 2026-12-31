"""Check receipt structure, run/part identity and totals (not proof of search traversal).

usage: check_parts.py parts DIR PARTS [FIRST LAST]      p files of open_pairs.cpp, numbers FIRST <= N < LAST
       check_parts.py finish DIR MAINS CHUNK             f files of finish.cpp, counted against the list of mains

Old files without indexed receipts: explicitly use --legacy, and for parts also
--listing or --counts-only. Their part identity cannot be checked.
"""
import argparse
import re
from collections import Counter
from pathlib import Path


def read(path, run, *, legacy=False):
    """Read (run, receipt, body); old formats require explicit legacy mode."""
    text = path.read_text()
    lines = text.split("\n")
    if not text.endswith("END\n") or lines.count("END") != 1:
        raise ValueError(f"{path} is not whole")
    if re.fullmatch(r"run [0-9a-f]{16}", lines[0]):
        header = lines.pop(0)
    elif legacy and not lines[0].startswith("run "):
        header = "legacy (no run line)"
    else:
        raise ValueError(f"{path} has no run line")
    if run is not None and header != run:
        raise ValueError(f"{path} is from another run")
    if legacy:
        if lines[0].startswith("receipt "):
            raise ValueError(f"{path} has an indexed receipt; omit --legacy")
        receipt = None
    else:
        if not lines[0].startswith("receipt "):
            raise ValueError(f"{path} has no indexed receipt; use --legacy for old files")
        receipt = lines.pop(0)
    return header, receipt, lines[:-2]


def parts(folder, count, first=0, last=None, *, legacy=False, listing=None):
    folder, last = Path(folder), count if last is None else last
    if not 0 <= first <= last <= count or count <= 0:
        raise ValueError("bad part range")
    run, receipt, head = read(folder / "roots.txt", None, legacy=legacy)
    if legacy:
        if listing is None:
            raise ValueError("legacy parts need --listing or --counts-only")
    else:
        match = re.fullmatch(r"receipt roots mains ([01])", receipt)
        if not match:
            raise ValueError("roots.txt has another receipt identity")
        declared = match[1] == "1"
        if listing is not None and listing != declared:
            raise ValueError("roots.txt has another listing mode")
        listing = declared
    if not any(re.fullmatch(rf"roots \d+ parts {count}", x) for x in head):
        raise ValueError("roots.txt has another number of parts")
    keys = [x.split()[1] for x in head if x.startswith("target ")]
    total, mains = Counter(), []
    for index in [None, *range(first, last)]:
        n = "roots" if index is None else f"p{index}"
        _, receipt, body = read(folder / f"{n}.txt", run, legacy=legacy)
        identity = "roots" if index is None else f"part {index}"
        if not legacy and receipt != f"receipt {identity} mains {int(listing)}":
            raise ValueError(f"{n} has another receipt identity or listing mode")
        rows = [x.split() for x in body if x.startswith("target ")]
        if [x[1] for x in rows] != keys:
            raise ValueError(f"{n} has other targets")
        total["prefixes"] += int(body[0].split()[1])
        word_lines = [x for x in body if re.match(r"\d+:\d+ ", x)]
        words = Counter(x.split()[0] for x in word_lines)
        expected = Counter({x[1]: int(x[5]) for x in rows}) if listing else Counter()
        if words != expected:
            raise ValueError(f"{n}: listed mains and count differ")
        for x in rows:
            total[x[1] + " ends"] += int(x[3])
            total[x[1] + " mains"] += int(x[5])
        mains += word_lines
    return total, mains


def finish(folder, listing, chunk, *, legacy=False):
    if chunk <= 0:
        raise ValueError("bad chunk size")
    want = [x.split()[0] for x in Path(listing).read_text().splitlines() if x]
    total, run = Counter(), None
    for n in range((len(want) + chunk - 1) // chunk):
        run, receipt, body = read(Path(folder) / f"f{n}.txt", run, legacy=legacy)
        if not legacy and receipt != f"receipt chunk {n}":
            raise ValueError(f"f{n} has another receipt identity")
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
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    parts_cmd = sub.add_parser("parts")
    parts_cmd.add_argument("folder")
    parts_cmd.add_argument("count", type=int)
    parts_cmd.add_argument("first", type=int, nargs="?", default=0)
    parts_cmd.add_argument("last", type=int, nargs="?")
    parts_cmd.add_argument("--legacy", action="store_true")
    mode = parts_cmd.add_mutually_exclusive_group()
    mode.add_argument("--listing", dest="listing", action="store_true", default=None)
    mode.add_argument("--counts-only", dest="listing", action="store_false")
    finish_cmd = sub.add_parser("finish")
    finish_cmd.add_argument("folder")
    finish_cmd.add_argument("listing")
    finish_cmd.add_argument("chunk", type=int)
    finish_cmd.add_argument("--legacy", action="store_true")
    args = parser.parse_args()
    if args.command == "parts":
        result = parts(args.folder, args.count, args.first, args.last,
                       legacy=args.legacy, listing=args.listing)[0]
    else:
        result = finish(args.folder, args.listing, args.chunk, legacy=args.legacy)
    for name, value in sorted(result.items()):
        print(name, value)
    if args.legacy:
        print("legacy structural checks passed; part identity not verified")
    else:
        print("receipt checks passed; traversal not verified")
