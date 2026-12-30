"""Rebuild the independent issue-309 positive receipts; no traversal/exclusion claim."""
from collections import Counter
from itertools import permutations
from pathlib import Path
import hashlib
import json
import lzma
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from superperm.routes import build_string, lay  # noqa: E402

DATA = ROOT / "data/pantone_upper_replay"
PERMS = {"".join(p) for p in permutations("1234567")}
TC = {p: p[0] + min(p[1+i:] + p[1:1+i] for i in range(6)) for p in PERMS}


def canonical(s):
    def normal(t):
        return t.translate(str.maketrans("".join(dict.fromkeys(t)), "1234567"))
    return min(normal(s), normal(s[::-1]))


def census(s):
    """Independent literal permutation coverage and M, counting six 2-steps."""
    visits = [(i, w) for i in range(len(s)-6) if (w := s[i:i+7]) in PERMS]
    assert {w for _, w in visits} == PERMS
    counts = Counter(TC[a] for (i, a), (j, _) in zip(visits, visits[1:]) if j-i == 2)
    return 720 - 5*sum(v == 6 for v in counts.values())


def rows(name):
    with lzma.open(DATA / name, "rt") as f:
        yield from map(json.loads, f)


def check_one(r, check_literal=True):
    k = lay(r["route"], 7)
    assert k is not None and k.score == 10 and len(k.cycles) == r["M"]
    s = build_string(r["route"], r["loops"], 7)
    assert s is not None and len(s) == 5906
    s = canonical(s)
    assert hashlib.sha256(s.encode()).hexdigest()[:16] == r["sha"]
    if check_literal:
        assert min(census(s), census(s[::-1])) == r["M"]
    return s


def main():
    summary = json.loads((DATA / "summary.json").read_text())
    for name, sha in summary["archive_sha256"].items():
        assert hashlib.sha256((DATA / name).read_bytes()).hexdigest() == sha
    baseline_bytes = lzma.decompress((DATA / "prior_audit_hashes.txt.xz").read_bytes())
    assert hashlib.sha256(baseline_bytes).hexdigest() == summary["baseline_sha256"]
    baseline = set(baseline_bytes.decode().splitlines())
    assert len(baseline) == summary["baseline_size"]
    seeds = {}
    for r in rows("seeds.jsonl.xz"):
        assert r["sha"] not in seeds
        seeds[r["sha"]] = check_one(r)
    assert len(seeds) == summary["seeds"]
    seen, by_run, memberships = {}, Counter(), set()
    hist = Counter()
    for r in rows("receipts.jsonl.xz"):
        h, run = r["sha"], r["run"]
        assert (run, h) not in memberships
        memberships.add((run, h))
        by_run[run] += 1
        s = check_one(r, h not in seen)
        if h in seen:
            assert seen[h] == s
        else:
            seen[h] = s
            if h not in baseline:
                hist[str(r["M"])] += 1
    assert by_run == summary["runs"]
    assert len(seen) == summary["distinct"]
    assert set(summary["prior_audit_overlap"]) == (seen.keys() & baseline)
    assert sum(hist.values()) == summary["absent_from_prior_audit"]
    assert hist == summary["by_M"]
    print("verified", len(seeds), "seeds;", len(seen), "distinct strings;",
          sum(by_run.values()), "positive receipt occurrences;", dict(sorted(hist.items())))
    print("Compared with archived prior audit hash set, not a fresh complete corpus comparison.")


if __name__ == "__main__":
    main()
