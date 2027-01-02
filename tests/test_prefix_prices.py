"""Integer-only replay of the Stage 8 prefix price pilot (#377)."""
import gzip
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "experiments" / "open_pairs"
DATA = ROOT / "data" / "open_pairs"
MAINS = DATA / "prefix36_mains.txt.gz"
ARCHIVE = DATA / "prefix36.jsonl.gz"


def run(script, *args):
    return subprocess.run([sys.executable, str(HERE / script), *args],
                          capture_output=True, text=True, cwd=ROOT)


class PrefixPrices(unittest.TestCase):
    def test_witness_output_requires_lp(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.json"
            result = run("prefix_price_pilot.py", "--witnesses", path)
            self.assertEqual(result.returncode, 2)
            self.assertIn("--witnesses requires --lp", result.stderr)
            self.assertFalse(path.exists())

    def test_plants_and_boundary(self):
        result = run("prefix_price_pilot.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("six relaxed positive plants", result.stdout)
        self.assertIn("strict synthetic boundary passed", result.stdout)

    def test_strict_cut_reuse_and_known_constructions(self):
        result = run("prefix_benchmark.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        for depth, slack in [(42, -3), (43, -3), (44, -4)]:
            self.assertRegex(result.stdout, rf"depth {depth}, .*split slack {slack}\b")
        self.assertIn("both 5905 constructions passed", result.stdout)

    def test_committed_covers(self):
        result = run("prefix_covers.py", MAINS, ARCHIVE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("2620/2620 class sets, 3206/3206 mains", result.stdout)

    def test_incomplete_or_repeated_record(self):
        with gzip.open(ARCHIVE, "rt") as src:
            first = next(src)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "incomplete.gz"
            for copies, diagnostic in [(1, "incomplete coverage"), (2, "key not in seen")]:
                with gzip.open(path, "wt") as output:
                    output.write(first * copies)
                result = run("prefix_covers.py", MAINS, path)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(diagnostic, result.stderr)

    def test_cover_modes_and_corrupt_coefficients(self):
        original = sys.path[:]
        try:
            sys.path.insert(0, str(HERE))
            import prefix_covers as covers
        finally:
            sys.path[:] = original
        groups = covers.read_mains(MAINS)
        records = {}
        with gzip.open(ARCHIVE, "rt") as src:
            for line in src:
                key, mode, items = json.loads(line)
                records.setdefault(mode, (groups[key][0], items))
                if len(records) == 2:
                    break
        self.assertEqual(set(records), {0, 1})
        for mode, (a, items) in records.items():
            covers.verify(a, (mode, items))
            for bad in (items + [items[0]], [], [[0, -1]]):
                with self.assertRaises(AssertionError):
                    covers.verify(a, (mode, bad))
            supports, runs, loops = covers.pools(a, mode)
            first_run = len(supports)
            first_loop = first_run + len(runs)
            for col, limit in [(0, 1), (first_run, 59), (first_loop, 2)]:
                # Increasing a weight cannot invalidate the coverage lower bound.
                bad = dict(items)
                bad[col] = limit * covers.DEN + 1
                with self.assertRaises(AssertionError):
                    covers.verify(a, (mode, bad.items()))
            if mode == 1:
                # Delete positive parent mass. This only increases coverage.
                parent = next(j for j, _ in items if j >= first_loop + len(loops))
                with self.assertRaises(AssertionError):
                    covers.verify(a, (mode, [(j, w) for j, w in items if j != parent]))
