"""Every way to put the two whole 3-cycles and the loop with a hole in place, for each main path of the second family.

usage: cases.py MAIN_PATHS.json OUT.jsonl.gz

One line per main path and place of the three pieces, read off the complete list of finishes: the pieces as
[closed chain, start permutation of a walk that works], and every set of loops that finishes the string."""
import collections
import gzip
import itertools
import json
import multiprocessing as mp
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "route_net_second"))
from finish import build, finish, lay, parts, pool  # noqa: E402


def places(text):
    r, kM = finish(text, 2, 1, 120, every=True), lay(text, 7)
    assert r["result"] == "works", (text, r["result"])            # the list of finishes is complete
    sets = collections.defaultdict(list)
    for a in r["answers"]:
        sets[tuple(sorted((kind, tuple(c)) for kind, c in a["closed"]))].append(a["loops"])
    rows = []
    for closed, loops in sorted(sets.items()):
        walks = [[k for _, k in next(w for c, w in pool(kind) if c == cycles)] for kind, cycles in closed]
        used = [set(parts.exits_of(k)) for k in (kM,)]
        good = [pick for pick in itertools.product(*walks)
                if len(set().union(*used, *[parts.exits_of(k) for k in pick])) == len(used[0]) + sum(len(set(parts.exits_of(k))) for k in pick)
                and all(build(kM, pick, s) for s in loops)]
        assert good, "no walk fits every set of loops"
        rows.append(dict(route=text, pieces=[[kind, int(k.start)] for (kind, _), k in zip(closed, good[0])], walks=len(good), loops=loops))
    return rows


if __name__ == "__main__":
    texts = [x["route"] for x in json.load(open(sys.argv[1]))]
    with mp.Pool(4) as p, gzip.open(sys.argv[2], "wt") as f:
        for rows in p.imap(places, texts, chunksize=2):
            for r in rows:
                f.write(json.dumps(r) + "\n")
