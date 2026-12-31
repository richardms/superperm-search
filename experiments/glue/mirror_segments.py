"""Mirror-closed segment control for issue #281 (Codex, 29 Dec 2026).

The chain test is literal permutation walking with 720 circular-order bits,
independent of the route lister. By itself it is not a finishing test.
Run --replay for the bounded six-row end search on the four extra middles.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import lzma
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = "1234567"
SEP = "[4321]"
CYCLES = {P[0] + "".join(p): i for i, p in enumerate(itertools.permutations(P[1:]))}


def circular(p):
    i = p.index("1")
    return p[i:] + p[:i]


def shift(p, code):
    return p[len(code):] + "".join(p[int(i) - 1] for i in code)


def trace(piece):
    """Literal cycle entries and entry of the next piece after a 4321 join."""
    rows = [(int(d), j or "321") for d, j in re.findall(r"([1-6])(?:\[([1-7]{3,6})\])?", piece)]
    p, visits = P, []
    for r, (d, j) in enumerate(rows):
        for q in range(d):
            visits.append(p)
            x = p[-1:] + p[:-1]
            if q < d - 1:
                p = shift(x, "21")
        p = shift(x, j if r < len(rows) - 1 else "4321")
    assert len({circular(c) for c in visits}) == len(visits)
    return visits, p


def chain_counts(pieces):
    """All directed non-colliding chains, stopping at the first empty depth."""
    traces = {s: trace(s) for s in pieces}

    @lru_cache(None)
    def place(piece, p):
        visits, end = traces[piece]
        rename = str.maketrans(P, p)
        mask = 0
        for v in visits:
            mask |= 1 << CYCLES[circular(v.translate(rename))]
        return mask, end.translate(rename)

    counts, fours = [], []
    layer = [((), 0, P)]
    while layer:
        following = []
        for seq, used, p in layer:
            for s in pieces:
                mask, entry = place(s, p)
                if not mask & used:
                    following.append((seq + (s,), used | mask, entry))
        counts.append(len(following))
        if len(counts) == 4:
            fours = [t[0] for t in following]
        layer = following
    return counts, fours


def anchored(seq):
    return "6666" + SEP + SEP.join(seq) + SEP + "66664"


def canonical(s):
    def norm(t):
        return t.translate(str.maketrans("".join(dict.fromkeys(t)), P))
    return min(norm(s), norm(s[::-1]))


def summary():
    return json.loads((ROOT / "data/glue_mirror_control/summary.json").read_text())


def verify(data):
    from superperm.routes import build_string, lay, mirror
    pieces = set(data["pieces"])
    directed, fours = chain_counts(sorted(pieces))
    closed, mfours = chain_counts(sorted(pieces | {mirror(s) for s in pieces}))
    assert directed == data["directed_counts"]
    assert closed == data["mirror_closed_counts"]
    extra = set(mfours) - set(fours)
    cores = {anchored(t) for t in extra if lay(anchored(t), 7) is not None}
    assert cores == {r["core"] for r in data["cores"]}
    for r in data["cores"]:
        assert lay(r["core"], 7).score == r["value"]
    perms = {"".join(t) for t in itertools.permutations(P)}
    strings = set()
    for w in data["witnesses"]:
        k = lay(w["route"], 7)
        assert k.score == 10 and len(k.cycles) == w["M"]
        s = build_string(w["route"], w["loops"])
        assert len(s) == 5906
        assert perms <= {s[i:i + 7] for i in range(len(s) - 6)}
        s = canonical(s)
        assert hashlib.sha256(s.encode()).hexdigest() == w["sha256"]
        strings.add(s)
    assert len(strings) == len(data["witnesses"]) == 3


def replay(data):
    """Compare all bounded end-search counts and replay the 5906 verdicts."""
    sys.path.insert(0, str(ROOT / "experiments/between_ends"))
    sys.path.insert(0, str(ROOT / "experiments/cross_finish"))
    import bare_middle as bm
    import extend
    import every
    from superperm.forest import settle
    from superperm.routes import lay, mirror
    pieces = {s for f in data["source_files"]
              for line in lzma.open(ROOT / f, "rt")
              for s in json.loads(line)["route"].split(SEP)[1:-1]}
    assert set(data["pieces"]) <= pieces
    paths = {}
    for core in data["cores"]:
        for row in core["targets"]:
            target = row["value"]
            budget = target - core["value"]
            count = {"extensions": 0}
            chosen = {}
            if budget <= 12:
                for t in bm.candidates([(mirror(core["core"]), budget)], 6, 0, extend.join_codes("all3"), count):
                    assert lay(t, 7).score == target
                    chosen.setdefault(extend.ident(t), t)
            assert count["extensions"] == row["laid"] and len(chosen) == row["distinct"]
            if target == 10:
                paths.update(chosen)
    verdicts, works = Counter(), set()
    for text in paths.values():
        res, _, _ = settle(text, 7, 0, 100_000)
        verdicts[res] += 1
        if res == "works":
            works.add(extend.ident(text))
    assert dict(verdicts) == data["5906_verdicts"]
    assert works == {extend.ident(w["route"]) for w in data["witnesses"]}
    for w in data["witnesses"]:
        result = every.every(w["route"], cap=1_000_000, most=100_000)
        assert result["result"] == "complete"
        assert {tuple(sorted(map(int, f))) for f in result["finishes"]} == {tuple(sorted(w["loops"]))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    data = summary()
    verify(data)
    if args.replay:
        replay(data)
    print("mirror segment control verified")
