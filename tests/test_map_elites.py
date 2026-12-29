"""Recount the fixed comparisons and check the recorded survivors without Modal."""

from pathlib import Path
import json
import subprocess
import sys
import unittest


class MapElitesEvidence(unittest.TestCase):
    def test_full_archive(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        data = json.loads(
            subprocess.check_output(
                [sys.executable, "-I", "-B", str(root / "followup.py")], cwd=root, timeout=120
            )
        )
        self.assertEqual(
            data["totals"],
            dict(
                inputs=40,
                attempts=194_922_222_870,
                trials=192_494,
                passed=241_632,
                labelled=6318,
                spellings=613,
                outside_spellings=538,
                orders=393,
                outside_orders=318,
                mixed_orders=0,
                dead_spellings=613,
                capped_replays=0,
                singleton_orders=58,
                top_ten_occurrences=131_975,
            ),
        )
        self.assertEqual(
            data["prefix_orders"], {"1": 188, "5": 259, "10": 297, "20": 346, "30": 375, "40": 393}
        )
        self.assertEqual(data["paired"]["0"], dict(crossover_only=8100, both=1418, neither=4))
        self.assertEqual(
            data["paired"]["1"],
            dict(crossover_only=22941, other_only=808, both=12804, neither=1519),
        )
        self.assertEqual(
            [(r["successful"], r["orders"]) for r in data["matched"].values()],
            [
                (1393, 75),
                (18, 16),
                (11, 13),
                (9518, 135),
                (11538, 226),
                (4481, 116),
                (2681, 88),
                (35745, 327),
            ],
        )

    def test_saved_runs(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        data = json.loads(
            subprocess.check_output(
                [sys.executable, "-I", "-B", str(root / "replay.py")], cwd=root, timeout=120
            )
        )
        self.assertEqual(sum(x["attempts"] for x in data["local"].values()), 1_200_000)
        self.assertEqual([row["survived"] for row in data["local"].values()], [0, 0, 0, 1, 1, 0])
        self.assertEqual([row["runs"] for row in data["pilot"].values()], [13] * 4 + [51] * 4)
        self.assertEqual(
            [row["survived"] for row in data["pilot"].values()], [0, 0, 0, 40, 15, 6, 0, 68]
        )
        self.assertEqual(
            [(r["orders"], r["outside_orders"]) for r in data["pilot"].values()],
            [(0, 0)] * 3 + [(15, 9), (9, 6), (5, 3), (0, 0), (33, 23)],
        )

    def test_two_spellings_of_one_path(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        code = """
import sys
sys.path.insert(0, sys.argv[1])
from replay import canonical, diversity, mirror, order_key
a = "66646664664666466644666466466646664[312]5[213]466646666"
b = "66646664664666466644666466466646664[312]6[132]366646666"
assert canonical(a) != canonical(b)
assert order_key(a) == order_key(b) == order_key(mirror(b))
assert diversity([a, b, mirror(a), a]) == dict(
    spellings=2, outside_spellings=2, orders=1, outside_orders=1, mixed_orders=0
)
"""
        subprocess.run([sys.executable, "-I", "-B", "-c", code, str(root)], check=True, timeout=30)


if __name__ == "__main__":
    unittest.main()
