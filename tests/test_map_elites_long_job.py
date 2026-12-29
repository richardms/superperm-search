"""Synthetic runner output tests; the dummy routes are not mathematical witnesses."""
import datetime
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "map_elites_long_job", ROOT / "experiments/map_elites_long/job.py"
)
job = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(job)


class TestMapElitesLongJob(unittest.TestCase):
    def check_part(self, seed, values, wanted):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            request = root / "stop"
            target = "15" if seed % 5 == 0 else "20"
            lines = [f"W {v} 80 TEST_ROUTE 1 100 4 100" for v in values]

            def run(args, cwd, stdout, env):
                assert env["TG"] == target
                stdout.write("\n".join(lines) + "\n")
                stdout.write(f"S att 100 seed {seed} sec 0.1\n")
                request.touch()  # finish this one part without launching another
                return SimpleNamespace(returncode=0)

            out = root / "out"
            deadline = (datetime.datetime.now() + datetime.timedelta(minutes=1)).isoformat()
            with patch.dict(job.os.environ, {"PCSHARE_REQUEST": str(request)}), patch.object(
                job.subprocess, "run", run
            ):
                self.assertEqual(job.main(Path("unused"), out, 1, deadline, seed), 0)
            self.assertEqual((out / f"T{target}_{seed}.txt").read_text().splitlines()[:-1], lines)
            found = out / "FOUND.txt"
            if wanted:
                self.assertTrue(found.exists())
                self.assertEqual([int(x.split()[1]) for x in found.read_text().splitlines()], list(wanted))
            else:
                self.assertFalse(found.exists())
            summary = json.loads((out / "summary.json").read_text())[target]
            self.assertEqual(summary["finish"], len(values))
            for v in (15, 20):
                self.assertEqual(summary.get(f"finish_value_{v}", 0), values.count(v))

    def test_calibration_can_find_5904(self):
        self.check_part(200000, (15, 20), (20,))

    def test_calibration_success_is_not_a_5904_alert(self):
        self.check_part(200000, (15,), ())

    def test_5904_search_alert(self):
        self.check_part(200001, (20,), (20,))


if __name__ == "__main__":
    unittest.main()
