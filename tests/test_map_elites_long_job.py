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


    def test_full_budget_rejects_earlier_short_or_wrong_receipts(self):
        for name, receipt in (
            ("T20_200001.txt", "S att 5000000 seed 200001 sec 1\n"),
            ("T15_200000.txt", "S att 20000000 seed 200000 sec 1\n"),
            ("T20_200002.txt", "S att 20000000 seed 200002 sec 1\n"),
            ("T20_200001.txt", "S att 20000000 seed 200002 sec 1\n"),
            ("T20_200001.txt", "H 20 80 TEST_ROUTE 0\n"),
        ):
            with self.subTest(name=name, receipt=receipt), tempfile.TemporaryDirectory() as directory:
                out = Path(directory)
                path = out / name
                path.write_text(receipt)
                deadline = (datetime.datetime.now() + datetime.timedelta(minutes=1)).isoformat()
                with patch.object(job.subprocess, "run") as run:
                    with self.assertRaisesRegex(ValueError, "incompatible full-budget receipt"):
                        job.main(Path("unused"), out, 1, deadline, 200001, 1)
                    run.assert_not_called()
                self.assertEqual(path.read_text(), receipt)
                self.assertFalse((out / "summary.json").exists())

    def test_zero_or_negative_starts_not_fallback_to_normal(self):
        for count in (0, -1):
            with self.subTest(count=count), tempfile.TemporaryDirectory() as directory:
                with patch.object(job.subprocess, "run") as run:
                    with self.assertRaisesRegex(ValueError, "STARTS must be positive"):
                        job.main(Path("unused"), Path(directory), 1, "2026-12-30T00:00", 200001, count)
                    run.assert_not_called()

    def test_full_budget_resume_and_new_part(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            existing = out / "T20_200000.txt"
            existing.write_text("S att 20000000 seed 200000 sec 1\n")
            deadline = (datetime.datetime.now() + datetime.timedelta(minutes=1)).isoformat()

            def run(args, cwd, stdout, env):
                self.assertEqual(args[1:], ["20000000", "200001"])
                self.assertEqual((env["TG"], env["QUIT"]), ("20", "-1"))
                stdout.write("S att 20000000 seed 200001 sec 1\n")
                return SimpleNamespace(returncode=0)

            with patch.object(job.subprocess, "run", side_effect=run) as call:
                self.assertEqual(job.main(Path("unused"), out, 1, deadline, 200000, 2), 0)
                call.assert_called_once()
            self.assertEqual(existing.read_text(), "S att 20000000 seed 200000 sec 1\n")
            summary = json.loads((out / "summary.json").read_text())
            self.assertEqual(summary["20"]["starts"], 2)
            self.assertEqual(summary["20"]["edits"], 40000000)
            self.assertFalse(summary["15"])

    def test_full_budget_incomplete_new_part_not_counted(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            deadline = (datetime.datetime.now() + datetime.timedelta(minutes=1)).isoformat()

            def run(args, cwd, stdout, env):
                stdout.write("S att 5000000 seed 200001 sec 1\n")
                return SimpleNamespace(returncode=0)

            with patch.object(job.subprocess, "run", run):
                self.assertEqual(job.main(Path("unused"), out, 1, deadline, 200001, 1), 1)
            self.assertFalse((out / "T20_200001.txt").exists())
            self.assertTrue((out / "T20_200001.part").exists())
            self.assertFalse(json.loads((out / "summary.json").read_text())["20"])


if __name__ == "__main__":
    unittest.main()
