"""Pack the result files of finish_groups into one table.

usage: pack_groups.py OUT_TABLE CHUNK DIR [CHUNK DIR ...]        after check_parts.py finish has passed for each
"""
import gzip
import sys
from pathlib import Path

HEAD = ["pair", "chunk", "file", "mains", "sets", "solves", "searches", "rows", "leads", "open", "by_loops"]


def rows(chunk, folder):
    files = list(Path(folder).glob("f*.txt"))
    for n in range(len(files)):
        lines = (Path(folder) / f"f{n}.txt").read_text().split("\n")
        word, loops = lines[1].split(), lines[2].split()
        assert lines[3] == "END" and word[1::2] == ["mains", "sets", "solves", "tried", "rows", "leads", "open"]
        assert loops[:4] == [word[0], "searches", "by", "loops"] and sum(map(int, loops[4:])) == int(word[8])
        yield [word[0], chunk, str(n), *word[2::2], ",".join(loops[4:])]


if __name__ == "__main__":
    table, pairs = sys.argv[1], sys.argv[2:]
    out = ["\t".join(HEAD)] + ["\t".join(x) for c, d in zip(pairs[::2], pairs[1::2]) for x in rows(c, d)]
    with open(table, "wb") as f, gzip.GzipFile("", "wb", 9, f, 0) as z:
        z.write(("\n".join(out) + "\n").encode())
