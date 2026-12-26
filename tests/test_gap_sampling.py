"""Check the sampling fractions in docs/gap_lengths.md without running the searches."""
import gzip
import json
import random
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "gap_lengths"


def test_gap_sample_quotas():
    counts = json.loads((DATA / "counts.json").read_text())
    for tag, seed, parts, quota, endpoints in (
        ("5905", 1405, 10_000, 10, {41: (84, 133), 58: (200, 348009)}),
        ("5906", 140, 100_000, 5, {30: (5, 21), 50: (100, 2172905)}),
    ):
        c = counts[tag]
        assert sorted(p["part"] for p in c["parts"]) == sorted(random.Random(seed).sample(range(parts), 20))
        sizes = {(p["part"], int(m)): n for p in c["parts"] for m, n in p["passing"].items() if n}
        with gzip.open(DATA / c["file"], "rt") as f:
            drawn = Counter((d["part"], d["rows"]) for d in map(json.loads, f))
        assert drawn == {key: min(quota, n) for key, n in sizes.items()}
        for rows, expected in endpoints.items():
            keys = [key for key in sizes if key[1] == rows]
            assert (sum(drawn[k] for k in keys), sum(sizes[k] for k in keys)) == expected
        if tag == "5905":
            assert sum(sizes.values()) == 1474337
            assert sizes[8807, 58] == 69098
