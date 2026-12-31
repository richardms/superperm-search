import sys, subprocess, json
from pathlib import Path

R = Path(__file__).resolve().parent
sys.path.insert(0, str(R))
import verify as v
from proofs import explain


def cert(m, b):
    # Replay each original obstruction, preserving singleton and island labels.
    def check(old):
        roots = [-1 if c in m else c for c in range(720)]

        def legal(q):
            return q not in b and len({roots[c] for c in v.arcs[q]}) == 6

        for step in old["steps"]:
            part = step["component"]
            if any(c in m for c in part):
                return False
            group = roots[part[0]]
            if [c for c, x in enumerate(roots) if x == group] != part:
                return False
            choices = [q for q, a in enumerate(v.arcs) if part[0] in a and legal(q)]
            if choices != [step["forced"]]:
                return False
            merged = {roots[c] for c in v.arcs[choices[0]]}
            roots = [min(merged) if t in merged else t for t in roots]
        island = old["isolated"]
        val = roots[island[0]]
        return (
            val != -1
            and [i for i, x in enumerate(roots) if x == val] == island
            and not any(legal(q) for q, a in enumerate(v.arcs) if set(a).intersection(island))
        )

    p = json.loads((R / "proofs.json").read_bytes())["proofs"]
    return int(check(p[0])) + 2 * int(check(p[3]))


def evaluate(o, s, score):
    m, b, _ = v.check(0, 144, o, s, score, score, positive=False)
    gap = [0] * 720
    for q, arc in enumerate(v.arcs):
        if q not in b and len(m.intersection(arc)) <= 1:
            for c in arc:
                gap[c] += 1
    hist = [sum(c not in m and gap[c] == n for c in range(720)) for n in range(3)]
    return m, b, hist


def main():
    cases = [(0, r, 10) for r in json.loads((R / "library.json").read_bytes())]
    for line in (R / "seeds.txt").read_text().splitlines():
        o, s = line.split()
        cases.append((int(o), s, 20))
    out = subprocess.check_output(
        [R / ("escape" + v.SUFFIX), "check"],
        input="".join(f"{o} {s}\n" for o, s, _ in cases),
        text=True,
        cwd=R,
    )
    result = []
    for (o, s, g), line in zip(cases, out.splitlines(), strict=True):
        *vals, rs = line.split()
        score, n, gaps, single, double, mask, old, bad, steps, ro = map(int, vals)
        m, b, h = evaluate(o, s, g)
        assert (score, n, [gaps, single, double]) == (g, len(m), h), (o, s, line, h)
        _, _, rh = evaluate(ro, rs, g)
        assert rh == h
        assert old == cert(m, b)
        if not gaps:
            p = explain(m, b)
            assert bool(bad) == (p["status"] == "disconnected"), (line, p)
            if g == 10:
                assert not bad
            else:
                assert bad and old
        result.append(list(map(int, vals)))
    assert sum(t[2] == 0 and t[6] != 0 for t in result) == 9
    print("Old certificates including inputs with immediate gaps", sum(t[6] != 0 for t in result))
    print(
        len(result),
        "paths verified, including 14 feasible, nine contradictions and all reversals",
        flush=True,
    )


if __name__ == "__main__":
    main()
