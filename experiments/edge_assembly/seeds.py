"""The two seed files of issue 178.  usage: seeds.py KNOWN_OUT WEAKER_OUT

KNOWN_OUT: the 85 stored strings of 5,905 (data/known/5905) and Egan's 83 strings of 5,906, one per line.
WEAKER_OUT: 25 copies each of four strings of other constructions (data/known: 5907-jupiter, 5908-egan,
5912-derived-from-872, 5913-palindromic), with the symbols renamed at random and every second copy reversed."""
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KNOWN = ROOT / "data" / "known"


def known_seeds() -> list[str]:
    rec = ["".join(p.read_text().split()) for p in sorted((KNOWN / "5905").glob("*.txt"))]
    return rec + [x.strip() for x in open(KNOWN / "egan_7_5906_all83.txt") if x.strip()]


def weaker_seeds(copies: int = 25, seed: int = 178) -> list[str]:
    random.seed(seed)
    out = []
    for name in ("5907-jupiter.txt", "5908-egan.txt", "5912-derived-from-872.txt", "5913-palindromic.txt"):
        s = "".join((KNOWN / name).read_text().split())
        syms = sorted(set(s))
        for k in range(copies):
            p = syms[:]
            random.shuffle(p)
            t = "".join(dict(zip(syms, p))[c] for c in s)
            out.append(t if k % 2 == 0 else t[::-1])
    return out


if __name__ == "__main__":
    Path(sys.argv[1]).write_text("\n".join(known_seeds()) + "\n")
    Path(sys.argv[2]).write_text("\n".join(weaker_seeds()) + "\n")
