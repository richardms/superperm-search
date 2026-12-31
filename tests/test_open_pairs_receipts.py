"""Small receipt checks: no production jobs, lists or checkpoints required."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

CHECK = Path(__file__).resolve().parents[1] / "experiments" / "open_pairs" / "check_parts.py"
spec = importlib.util.spec_from_file_location("open_pairs_check_parts", CHECK)
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)


class TestReceipts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    def write(self, name, receipt, body, *, run=True):
        header = "run 0123456789abcdef\n" if run else ""
        if receipt is not None:
            header += receipt + "\n"
        (self.folder / name).write_text(header + body + "END\n")

    def root(self, receipt="receipt roots mains 1", *, run=True):
        self.write("roots.txt", receipt,
                   "prefixes 1\ntarget 9:52 ends 0 mains 0\nroots 2 parts 2\n",
                   run=run)

    def part(self, index, receipt, *, word=True, run=True):
        body = "prefixes 1\ntarget 9:52 ends 1 mains 1\n"
        if word:
            body += "9:52 666666664\n"
        self.write(f"p{index}.txt", receipt, body, run=run)

    def test_part_identity_and_listing(self):
        self.root()
        self.part(0, "receipt part 0 mains 1")
        self.part(1, "receipt part 1 mains 1")
        self.assertEqual(cp.parts(self.folder, 2)[0]["9:52 mains"], 2)
        self.part(1, "receipt part 0 mains 1")  # copied part
        with self.assertRaisesRegex(ValueError, "receipt identity"):
            cp.parts(self.folder, 2)
        self.part(1, "receipt part 1 mains 1", word=False)
        with self.assertRaisesRegex(ValueError, "listed mains"):
            cp.parts(self.folder, 2)
        self.part(1, "receipt part 1 mains 0")
        with self.assertRaisesRegex(ValueError, "listing mode"):
            cp.parts(self.folder, 2)

    def test_counts_only_and_legacy(self):
        self.root("receipt roots mains 0")
        for i in range(2):
            self.part(i, f"receipt part {i} mains 0", word=False)
        self.assertEqual(cp.parts(self.folder, 2)[0]["9:52 mains"], 2)
        for run in (True, False):
            self.root(None, run=run)
            for i in range(2):
                self.part(i, None, word=False, run=run)
            with self.assertRaises(ValueError):
                cp.parts(self.folder, 2)
            with self.assertRaisesRegex(ValueError, "listing"):
                cp.parts(self.folder, 2, legacy=True)
            self.assertEqual(cp.parts(self.folder, 2, legacy=True, listing=False)[0]["9:52 mains"], 2)
            with self.assertRaisesRegex(ValueError, "listed mains"):
                cp.parts(self.folder, 2, legacy=True, listing=True)

    def test_finish_identity(self):
        listing = self.folder / "mains.txt"
        listing.write_text("9:52 a\n9:52 b\n")
        body = "9:52 mains 1 sets 0 weighed 0 tried 0 rows 0 leads 0 open 0\n"
        self.write("f0.txt", "receipt chunk 0", body)
        self.write("f1.txt", "receipt chunk 1", body)
        self.assertEqual(cp.finish(self.folder, listing, 1)["9:52 mains"], 2)
        self.write("f1.txt", "receipt chunk 0", body)
        with self.assertRaisesRegex(ValueError, "receipt identity"):
            cp.finish(self.folder, listing, 1)
