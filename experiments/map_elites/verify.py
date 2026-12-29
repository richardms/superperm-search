"""Independent letter-by-letter segment replay and minimum-cut check."""

from pathlib import Path
import itertools, re, subprocess, os
from collections import defaultdict

ROOT = Path(__file__).resolve().parent
SUFFIX = ".exe" if os.name == "nt" else ""
ID = "1234567"
perms = ["".join(x) for x in itertools.permutations(ID)]
classes, loops, lookup, group, members = {}, {}, {}, {}, defaultdict(list)


def rotate(w):
    i = w.index(min(w))
    return w[i:] + w[:i]


for p in perms:
    lookup[p] = classes.setdefault(rotate(p), len(classes))
    group[p] = loops.setdefault((p[0], rotate(p[1:])), len(loops))
    members[group[p]].append(p)
assert len(classes) == 720 and len(loops) == 840
assert (ROOT / "perm.dat").read_text().splitlines() == [
    f"{p} {lookup[p]} {group[p]}" for p in perms
]
arcs = []
for i, line in enumerate((ROOT / "graph.txt").read_text().splitlines()):
    arc = list(map(int, line.split()))
    assert len(set(arc)) == 6 and set(arc) == {lookup[p] for p in members[i]}
    arcs.append(arc)
assert len(arcs) == 840
donors = [list(map(int, s.split()[1:])) for s in (ROOT / "donor.in").read_text().splitlines()]
forests = []
for donor in donors:
    adj = [[] for i in range(1560)]
    for q in donor:
        for c in arcs[q]:
            adj[c].append(q + 720)
            adj[q + 720].append(c)
    seen = set()
    order = []

    def walk(v, up):
        assert v not in seen
        seen.add(v)
        kids = [u for u in adj[v] if u != up]
        for u in kids:
            walk(u, v)
        order.append((v, kids, up < 0))

    for v in reversed(range(720)):
        if v not in seen:
            walk(v, -1)
    forests.append(order)


def cuts(t, marked, forced):
    # Two-state minimum. Either zero or one mark can remain exposed.
    costs = {}
    total = 0
    for v, children, root in forests[t]:
        zero, one = (10000, 0) if v in marked else (0, 10000)
        remove = 1
        for u in children:
            a, b = costs[u]
            remove += min(a, b)
            zero, one = zero + a, min(one + a, zero + b)
        if v >= 720:
            if v - 720 in forced:
                zero, one = remove, 10000
            else:
                zero = min(zero, remove)
        costs[v] = zero, one
        if root:
            total += min(zero, one)
    return total


def step(p, j):
    return p[len(j) :] + "".join(p[int(x) - 1] for x in j)


def check(t, k, origin, route, expected, goal, claimed=None, positive=True):
    assert 0 <= origin < 5040 and re.fullmatch(r"(?:[1-6](?:\[[1-4]{3,4}\])?)*[1-6]", route)
    rows = re.findall(r"([1-6])(?:\[([1-4]+)\])?", route)
    p = perms[origin]
    marked = set()
    exits = {}
    score = 0
    for row, (d, j) in enumerate(rows):
        d = int(d)
        j = (j or "321") if row + 1 < len(rows) else ""
        assert not j or sorted(j) == list(ID[: len(j)])
        for i in range(d):
            x = p[-1] + p[:-1]
            c = lookup[x]
            assert c not in marked
            marked.add(c)
            join = "21" if i + 1 < d else j
            exits[x] = join
            p = step(x, join)
        score += d - 5 * max(1, len(j) - 2)
        if positive:
            assert score > 0
    assert score == expected
    forbidden = {group[p] for p in exits}
    cost = cuts(t, marked, forbidden)
    assert cost <= k and (claimed is None or cost == claimed)
    assert len(marked) + 6 * (goal - score) <= min(720, 720 - 5 * (len(donors[t]) - k))
    return marked, forbidden, exits


def finish(t, k, origin, route, score, cap=50000):
    assert score % 5 == 0
    marked, forbid, exits = check(t, k, origin, route, score, score, positive=False)
    args = [
        cap,
        "-",
        len(marked),
        len(forbid),
        len(donors[t]),
        *sorted(marked),
        *sorted(forbid),
        *donors[t],
    ]
    reply = subprocess.check_output(
        [ROOT / ("treefinish" + SUFFIX)], cwd=ROOT, input=" ".join(map(str, args)) + "\n", text=True
    ).strip()
    status, n, *tail = reply.split()
    assert status in ("0", "1", "-1") and int(n) <= cap
    result = dict(status={"0": "dead", "1": "word", "-1": "capped"}[status], nodes=int(n))
    if status == "-1":
        assert int(n) == cap and len(tail) == 1
        result["cursor"] = tail[0]
    if status == "1":
        ff = list(map(int, tail))
        assert not set(ff) & forbid
        assert len(ff) == len(set(ff)) == (720 - len(marked)) // 5
        for loop in ff:
            for x in members[loop]:
                assert x not in exits
                exits[x] = "21"
        p = perms[origin]
        word = p
        seen = set()
        while p not in seen:
            seen.add(p)
            j = exits.get(p, "1")
            if not j:
                break
            p = step(p, j)
            word += p[-len(j) :]
        assert not j and len(seen) == 5040 and len(word) == 5908 - score // 5
        assert set(word) == set(ID) and set(perms) <= {
            word[i : i + 7] for i in range(len(word) - 6)
        }
        result.update(word=word, loops=ff)
    return result


def controls():
    records = (ROOT / "positive.txt").read_text().splitlines()
    assert len(records) == 88
    for record in records:
        t, score, k, _, _, _, status, peak, root, path, _ = record.split()
        assert status == "hit" and score == peak == "10" and k == "0"
        check(int(t), 0, int(root), path, 10, 10, 0)
    # A known feasible completion must reconstruct all 5,040 windows.
    # The archived full path includes the zero-score boundary rows.
    result = finish(0, 0, 0, "56664666466466646665", 10)
    assert result["status"] == "word" and len(result["word"]) == 5906
    print("Verified 88 positive controls and one reconstructed 5906 word", flush=True)


if __name__ == "__main__":
    controls()
