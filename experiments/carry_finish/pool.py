"""The known finishes of the short main paths, gathered from the stored strings of this repository."""
from __future__ import annotations

import collections
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "cross_finish"))
sys.path.insert(0, str(ROOT))
from cross import read  # noqa: E402
from superperm.routes import lay  # noqa: E402

SOURCES = ("data/known/egan_7_5906_all83.txt", "data/corpus/first_corpus/strings_5906.txt",
           "data/mirror_finish/strings_mirror.jsonl", "data/cross_finish/strings_new.jsonl.gz")


def known_finishes(max_rows: int = 40, sources=SOURCES) -> dict:
    """{main path: set of finishes (frozensets of loops)} for the stored main paths of at most `max_rows` rows."""
    out = collections.defaultdict(set)
    for s in sources:
        if not (ROOT / s).exists():
            continue
        for text, fs in read(str(ROOT / s)).items():
            if len(lay(text, 7, 0).rows) <= max_rows:
                out[text] |= {frozenset(int(q) for q in f) for f in fs}
    return dict(out)


if __name__ == "__main__":
    k = known_finishes()
    for text in sorted(k, key=lambda x: (-lay(x, 7, 0).score, len(lay(x, 7, 0).rows), x)):
        L = lay(text, 7, 0)
        print(5908 - L.score // 5, len(L.rows), len(k[text]), text)
