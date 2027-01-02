"""Exact integer replay of the #387 slice obstruction; no solver required."""
from collections import Counter
from itertools import permutations
from pathlib import Path
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
ALPHABET = "0123456"
CYCLES = ["0" + "".join(p) for p in permutations("123456")]
LOOPS = ["0" + "".join(p) for p in permutations("1234")]
HASHES = {
    "W-0021": "ad06ce242342f3129d97c67056dcac6b03fc9a8c4233651782ae74c589b32f02",
    "W-0500": "f153d45b1caf034ab2cf6c7960017b24687281e0ec121b567a34865ddaab45d0",
    "W-0506": "a5abdd64cdbe1bacae490c2a66531698161a6771adbd23f4ded019def836903d",
    "generated-plan": "6577b2b8f80eef8bbb6d856aab546321c145b3ef36a30b452880afc2c0e440eb",
}


def rotations(s):
    return [s[i:] + s[:i] for i in range(len(s))]


def canon(s):
    i = s.index("0")
    return s[i:] + s[:i]


def grams(s):
    return Counter(s[i:i+5] for i in range(len(s)-4))


def fixture(name):
    raw = (HERE / "controls" / (name + ".txt")).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == HASHES[name]
    w = raw.decode().strip()
    hits = [w[i:i+7] for i in range(len(w)-6)
            if set(w[i:i+7]) == set(ALPHABET)]
    assert len(set(hits)) == 5040
    if name.startswith("W-"):
        assert len(w) == 5905 and len(hits) == 5040
    return w


def slice_text(t, still, length):
    r = rotations(t)
    return t + "".join((t[i-1] if i else "") + still + r[i]
                       for i in range(length))


REQUIRED = {c: grams(c+c[:4]) for c in CYCLES}
BASE = sum(REQUIRED.values(), Counter())
assert sum(BASE.values()) == 5040
assert len(BASE) == 2520 and set(BASE.values()) == {2}


def slice_candidates(w):
    target = grams(w)
    assert not BASE-target
    rem = target-BASE
    for still in ALPHABET:
        for t in permutations(ALPHABET.replace(still, "")):
            t = "".join(t)
            for d in range(1, 7):
                s = slice_text(t, still, d)
                g = grams(s)
                ids = [canon(s[8*i:8*i+7]) for i in range(d)]
                assert len(set(ids)) == d
                mandatory = sum((REQUIRED[i] for i in ids), Counter())
                assert not mandatory-g
                extra = g-mandatory
                assert sum(extra.values()) == d+1
                if not extra-rem:
                    yield s, ids, extra


def check_certificate(w, c):
    y, v, u = (c[k] for k in ("y", "v", "u"))
    assert set(y) <= set(CYCLES)
    assert all(type(x) is int for group in (y,v,u) for x in group.values())
    assert all(x >= 0 for x in u.values())
    rem = grams(w)-BASE
    gap = sum(y.values()) - sum(u.get(e,0)*n for e,n in rem.items())
    assert gap == c["gap"] > 0
    covered, count = set(), 0
    for s, ids, extra in slice_candidates(w):
        covered.update(ids)
        count += 1
        lhs = sum(y.get(i,0) for i in ids) + v.get(s[:4],0)-v.get(s[-4:],0)
        rhs = sum(u.get(e,0)*n for e,n in extra.items())
        assert lhs <= rhs, (s, lhs, rhs)
    assert len(covered) == 720 and count == c["candidates"]
    return count, gap


def map_certificate(c, trans, reverse):
    def perm(s):
        return (s[::-1] if reverse else s).translate(trans)
    return dict(c, y={canon(perm(k)):z for k,z in c["y"].items()},
                v={perm(k):(-z if reverse else z) for k,z in c["v"].items()},
                u={perm(k):z for k,z in c["u"].items()})


def plan_slices(i, a, b, swap):
    x = rotations(LOOPS[i])[max(a,0)]
    v = 0 if a < 0 else 5-(a+1-b)%5
    s,z = "65" if swap else "56"
    if v:
        for j in range(5):
            yield slice_text(x[:j]+z+x[j:], s, v+(j<v))
    for t in rotations(x)[v:]:
        yield slice_text(t+s, z, 6)


def positive(output):
    w = fixture("generated-plan")
    p = json.loads((HERE/"generated-plan.json").read_text())
    sl = [s for i,row in enumerate(p["plan"]) for s in plan_slices(i,*row)]
    assert len(sl) == 120+p["Q"]
    cover = Counter(canon(s[i:i+7]) for s in sl for i in range(0,len(s)-5,8))
    assert cover == Counter(CYCLES)
    starts = Counter(s[:4] for s in sl)
    ends = Counter(s[-4:] for s in sl)
    assert starts == ends
    used = sum((grams(s) for s in sl), Counter())
    open_word = p["open_word"]
    assert used+grams(open_word) == grams(w)
    assert w[:4] == open_word[:4] and w[-4:] == open_word[-4:]
    assert len(open_word)-4 == p["J"] and p["Q"]+p["J"] == len(w)-5884
    repeats = [s for s in grams(open_word) if len(set(s)) < 5]
    assert repeats
    parent = {}
    def root(x):
        parent.setdefault(x,x)
        while parent[x] != x:
            x = parent[x]
        return x
    for s in sl:
        parent[root(s[:4])] = root(s[-4:])
    roots = sorted({root(s[:4]) for s in sl})
    pieces = {r:1<<i for i,r in enumerate(roots)}
    contacts = Counter()
    for s in sl:
        bit = pieces[root(s[:4])]
        for key in (s[:4],s[-4:]):
            contacts[key] |= bit
        d = (len(s)-5)//8
        for i in range(12,d*8,8):
            contacts[s[i-4:i+1]] |= bit
        # All literal length-six substrings: an over-approximation of cycle contacts.
        for i in range(len(s)-5):
            contacts[s[i:i+6]] |= bit
    assert len(roots) == 6
    mask = 0
    for n in range(4,7):
        for i in range(len(open_word)-n+1):
            mask |= contacts[open_word[i:i+n]]
    assert mask == 63
    output.write_text("".join(f"{k} {v}\n" for k,v in sorted(contacts.items())))
    print("positive",len(w),"Q",p["Q"],"J",p["J"],"pieces",len(roots),
          "repeated fivegrams",repeats)


if __name__ == "__main__":
    assert not sys.flags.optimize
    identity = str.maketrans(ALPHABET, ALPHABET)
    relabel = str.maketrans(ALPHABET, "2601453")
    for c in json.loads((HERE/"certificates.json").read_text()):
        w = fixture(c["id"])
        for reverse in (False,True):
            for trans in (identity,relabel):
                word = (w[::-1] if reverse else w).translate(trans)
                count,gap = check_certificate(word,map_certificate(c,trans,reverse))
                print(c["id"],"reverse",reverse,"relabel",trans==relabel,
                      "candidates",count,"gap",gap)
    positive(Path(sys.argv[1]))
