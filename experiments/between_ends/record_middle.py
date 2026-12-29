"""Read a main path as the record's middle with two ends (issues 261 and 267).

All 28 main paths of the published strings of 5,905 hold one middle of 334 1-cycles, between five joins [4321]
(`docs/record_range.md`); they differ only in their two ends.  `read` finds the middle in a main path, in the
published direction (a route of `extend.py` may be the mirror image, since a new left end is laid through the mirror),
and gives the two ends; for a main path that has changed the middle at one of its ends, the most of the middle it
holds from the other end.

usage: record_middle.py ROUTE...
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.routes import mirror  # noqa: E402

MIDDLE = '6666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666[4321]66664'
TOKEN = re.compile(r'\d|\[\d+\]')
MID = TOKEN.findall(MIDDLE)


def tokens(text: str) -> list:
    return TOKEN.findall(text)


def cycles(ts) -> int:
    """1-cycles of rows written as tokens (a digit a row, a bracket a join)."""
    return sum(int(x) for x in ts if not x.startswith('['))


def rows(ts) -> int:
    return sum(1 for x in ts if not x.startswith('['))


def find(ts, sub) -> list:
    return [k for k in range(len(ts) - len(sub) + 1) if ts[k:k + len(sub)] == sub]


def split(ts, sub=MID):
    """(tokens before, tokens after) the one place where `sub` stands, or None."""
    ks = find(ts, sub)
    if len(ks) != 1:
        return None
    return ts[:ks[0]], ts[ks[0] + len(sub):]


def read(route: str) -> dict:
    """dict(whole, kept, side, left, right, left_M, right_M), in the published direction.  whole: the main path holds
    the whole middle (kept = 64 tokens); otherwise `kept` tokens of it from one end ('start' or 'end': the end of the
    middle that is kept), and left and right are what stands before and after them."""
    best = None
    for text in (route, mirror(route)):
        ts = tokens(text)
        for k in range(len(MID), 0, -1):
            if best and best['kept'] >= k:
                break
            for side, sub in (('start', MID[:k]), ('end', MID[len(MID) - k:])):
                sp = split(ts, sub)
                if sp:
                    best = dict(whole=k == len(MID), kept=k, side=side, left=''.join(sp[0]), right=''.join(sp[1]),
                                left_M=cycles(sp[0]), right_M=cycles(sp[1]))
                    break
    return best


if __name__ == '__main__':
    assert cycles(MID) == 334 and len(MID) == 64
    for r in sys.argv[1:]:
        print(read(r))
