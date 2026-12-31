"""Pack the result files of finish_groups into one table and the ordered lists of mains into one file.

usage: pack_groups.py OUT_TABLE OUT_LISTS CHUNK DIR MAINS [DIR MAINS ...]        after check_parts.py finish has passed for each
"""
import gzip
import sys
from pathlib import Path

HEAD = ["pair", "file", "mains", "sets", "solves", "searches", "rows", "leads", "open", "by_loops"]


def rows(folder, count):
    for n in range(count):
        lines = (Path(folder) / f"f{n}.txt").read_text().split("\n")
        word, loops = lines[1].split(), lines[2].split()
        assert lines[3] == "END" and word[1::2] == ["mains", "sets", "solves", "tried", "rows", "leads", "open"]
        assert loops[:4] == [word[0], "searches", "by", "loops"] and sum(map(int, loops[4:])) == int(word[8])
        yield [word[0], str(n), *word[2::2], ",".join(loops[4:])]


def write(path, text):
    with open(path, "wb") as f, gzip.GzipFile("", "wb", 9, f, 0) as z:
        z.write(text.encode())


if __name__ == "__main__":
    table, lists, chunk, pairs = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
    out, mains = ["\t".join(HEAD)], ""
    for folder, listing in zip(pairs[::2], pairs[1::2]):
        text = Path(listing).read_text()
        out += ["\t".join(x) for x in rows(folder, -(-text.count("\n") // chunk))]
        mains += text
    write(table, "\n".join(out) + "\n")
    write(lists, mains)
