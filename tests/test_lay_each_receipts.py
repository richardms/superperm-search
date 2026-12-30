"""Check receipt boundaries without loading the search solvers or touching live logs."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "lay_each_receipts", ROOT / "experiments/between_ends/lay_each.py"
)
lay_each = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lay_each)


def line(**row):
    return json.dumps(row) + "\n"


WORK = line(start=0, route="6", settle="works")
SUMMARY = line(start=0, summary={"works": 1, "dead": 2}, extensions=3)
DEAD_SUMMARY = line(start=1, summary={"dead": 4}, extensions=4)
OPEN = line(start=2, route="6", settle="open", sat="open")
OPEN_SUMMARY = line(start=2, summary={"sat_open": 1}, extensions=1)


class TestLayEachReceipts(unittest.TestCase):
    def test_complete_and_empty_starts(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out.jsonl"
            self.assertEqual(lay_each.completed_starts(out), set())
            out.write_text("")
            self.assertEqual(lay_each.completed_starts(out), set())
            out.write_text(WORK + SUMMARY + DEAD_SUMMARY + OPEN + OPEN_SUMMARY)
            self.assertEqual(lay_each.completed_starts(out), {0, 1, 2})

    def test_interrupted_or_inconsistent_file_is_not_appended(self):
        cases = (
            WORK + SUMMARY + OPEN,  # no final summary
            WORK + SUMMARY + '{"start":2,"route":',  # torn line
            WORK + SUMMARY.rstrip("\n"),  # summary has no terminating newline
            WORK + WORK + SUMMARY,  # duplicated result counts
            WORK + line(start=1, summary={"dead": 1}, extensions=1),
            WORK + SUMMARY + SUMMARY,  # duplicate summary
            line(start=0, summary={"dead": 2}, extensions=3),
        )
        for content in cases:
            with self.subTest(content=content), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                src = root / "starts.jsonl"
                src.write_text('{"route":"6"}\n' * 3)
                out = root / "out.jsonl"
                out.write_text(content)
                before = out.read_bytes()
                args = [str(src), "0", "3", "10", "5", "8", "all3", "10000", "60", str(out)]
                with self.assertRaisesRegex(ValueError, "not appending"):
                    lay_each.main(args)
                self.assertEqual(out.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
