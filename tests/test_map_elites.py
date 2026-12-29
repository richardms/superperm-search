"""Recount the fixed comparisons and check the recorded survivors without Modal."""

from pathlib import Path
import json
import subprocess
import sys
import unittest


class MapElitesEvidence(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
