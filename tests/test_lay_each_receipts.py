"""Check receipt boundaries without loading the search solvers or touching live logs."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "lay_each_receipts", ROOT / "experiments/between_ends/lay_each.py"
)
lay_each = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lay_each)
OTHER_SPEC = importlib.util.spec_from_file_location(
    "lay_other_receipts", ROOT / "experiments/between_ends/lay_other.py"
)
lay_other = importlib.util.module_from_spec(OTHER_SPEC)
with patch.dict(sys.modules, {"lay_each": lay_each}):
    OTHER_SPEC.loader.exec_module(lay_other)
SPELLINGS_SPEC = importlib.util.spec_from_file_location(
    "lay_spellings_receipts", ROOT / "experiments/between_ends/lay_spellings.py"
)
lay_spellings = importlib.util.module_from_spec(SPELLINGS_SPEC)
with patch.dict(sys.modules, {"lay_each": lay_each, "lay_other": lay_other}):
    SPELLINGS_SPEC.loader.exec_module(lay_spellings)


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


class TestOtherReceipts(unittest.TestCase):
    @staticmethod
    def summary(i=0, *, extra=False, by_loops=1, others=1):
        return line(start=i, summary={"works": 1, "dead": 1}, extensions=2,
                    others=others, by_loops=by_loops, extra=extra, seconds=0)

    def test_full_and_extra_mode_receipts(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out.jsonl"
            for extra, why, by_loops in [(False, "key", 1), (True, "loops", 2)]:
                row = line(start=0, route="6", settle="works", why=why)
                out.write_text(row + self.summary(extra=extra, by_loops=by_loops))
                self.assertEqual(lay_each.completed_starts(out, extra=extra), {0})
                with self.assertRaisesRegex(ValueError, "not appending"):
                    lay_each.completed_starts(out, extra=not extra)
                with self.assertRaisesRegex(ValueError, "not appending"):
                    lay_each.completed_starts(out)

    def test_interruption_or_mode_mismatch_leaves_alternative_receipt_unchanged(self):
        row = line(start=0, route="6", settle="works", why="key")
        loop = line(start=0, route="6", settle="works", why="loops")
        cases = [
            (row, False), (row + '{"start":0,', False),
            (row + row + self.summary(), False),
            (row + self.summary().rstrip("\n"), False),
            (row + self.summary() + self.summary(), False),
            (row + self.summary(i=1), False),
            (row + self.summary(), True),
            (loop + self.summary(by_loops=0), False),
            (row + self.summary(by_loops=2), False),
            (row + self.summary(others=0), False),
            (row + self.summary(extra=True, by_loops=2), True),
            (loop + self.summary(extra=True, by_loops=1), True),
            (line(start=0, summary={"dead": 1}, extensions=1), False),
        ]
        for content, extra in cases:
            with self.subTest(content=content, extra=extra), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                src = root / "starts.jsonl"
                src.write_text(line(route="6", string="1234567") * 2)
                out = root / "out.jsonl"
                out.write_text(content)
                before = out.read_bytes()
                args = [str(src), "0", "2", "10", "5", "8", "all3", "10000", "3", str(out)]
                if extra:
                    args.append("--extra")
                with self.assertRaisesRegex(ValueError, "not appending"):
                    lay_other.main(args)
                self.assertEqual(out.read_bytes(), before)

    def test_valid_resume_appends_only_missing_start_in_same_mode(self):
        for extra, why, by_loops in [(False, "key", 1), (True, "loops", 2)]:
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                src = root / "starts.jsonl"
                src.write_text(line(route="6", string="1234567") * 2)
                out = root / "out.jsonl"
                first = line(start=0, route="6", settle="works", why=why)
                first += self.summary(extra=extra, by_loops=by_loops)
                out.write_text(first)
                def fake_start(*args):
                    i, mode = args[-2:]
                    self.assertEqual((i, mode), (1, extra))
                    return ([dict(start=i, route="6", settle="works", why=why)],
                            json.loads(self.summary(i, extra=extra, by_loops=by_loops)))
                args = [str(src), "0", "2", "10", "5", "8", "all3", "10000", "3", str(out)]
                if extra:
                    args.append("--extra")
                with patch.dict(sys.modules, {"chains": types.SimpleNamespace(join_codes=lambda x: x)}):
                    with patch.object(lay_other, "lay_other_start", side_effect=fake_start) as run:
                        lay_other.main(args)
                        run.assert_called_once()
                self.assertTrue(out.read_text().startswith(first))
                self.assertEqual(lay_each.completed_starts(out, extra=extra), {0, 1})


class TestSpellingsReceipts(unittest.TestCase):
    @staticmethod
    def summary(i=0, **changes):
        fields = dict(start=i, summary={"works": 1, "dead": 1}, extensions=2,
                      others=1, by_loops=0, extra=False, seconds=0,
                      classes=1, read_seconds=0)
        fields.update(changes)
        return line(**fields)

    def inputs(self, root):
        src, classes, out = (root / n for n in ("starts.jsonl", "classes.jsonl", "out.jsonl"))
        content = line(route="6", string="1234567") + line(route="5", string="1234567")
        src.write_text(content)
        classes.write_text(content)
        return out, [str(src), str(classes), "0", "2", "10", "5", "8",
                     "all3", "10000", "3", str(out)]

    def test_spellings_rejects_interruption_and_wrong_runner(self):
        row = line(start=0, route="6", settle="works", why="key")
        cases = (
            row, row + '{"start":0,', row + self.summary().rstrip("\n"),
            row + row + self.summary(),
            row + TestOtherReceipts.summary(by_loops=0),
            row + self.summary(classes=0), row + self.summary(read_seconds=-1),
            row + self.summary() + self.summary(),
        )
        for content in cases:
            with self.subTest(content=content), tempfile.TemporaryDirectory() as d:
                out, args = self.inputs(Path(d))
                out.write_text(content)
                before = out.read_bytes()
                with patch.object(lay_spellings, "lay_spellings_start") as run:
                    with self.assertRaisesRegex(ValueError, "not appending"):
                        lay_spellings.main(args)
                    run.assert_not_called()
                self.assertEqual(out.read_bytes(), before)

    def test_spellings_valid_resume_and_distinct_runner(self):
        with tempfile.TemporaryDirectory() as d:
            out, args = self.inputs(Path(d))
            first = line(start=0, route="6", settle="works", why="key") + self.summary()
            out.write_text(first)
            self.assertEqual(lay_each.completed_starts(out, extra=False, spellings=True), {0})
            with self.assertRaisesRegex(ValueError, "not appending"):
                lay_each.completed_starts(out, extra=False)
            def fake_start(*parts):
                self.assertEqual(parts[0], "5")
                self.assertEqual(parts[1], ["1234567"])
                self.assertEqual(parts[-1], 1)
                return ([dict(start=1, route="5", settle="works", why="key")],
                        json.loads(self.summary(1)))
            # The runner must use its own explicit imports, not lay_other module globals.
            with patch.dict(sys.modules, {
                "extend": types.SimpleNamespace(ident=lambda t: t),
                "chains": types.SimpleNamespace(join_codes=lambda x: x),
            }):
                with patch.object(lay_spellings, "lay_spellings_start", side_effect=fake_start) as run:
                    lay_spellings.main(args)
                    run.assert_called_once()
            self.assertTrue(out.read_text().startswith(first))
            self.assertEqual(lay_each.completed_starts(out, extra=False, spellings=True), {0, 1})

    def test_spellings_explicit_imports(self):
        modules = {"extend": types.SimpleNamespace(ident=lambda t: "same"),
                   "gather": types.SimpleNamespace(main_path_of=lambda t: ("different", [])),
                   "superperm.routes": types.SimpleNamespace(mirror=lambda t: t[::-1])}
        with patch.dict(sys.modules, modules):
            self.assertEqual(lay_spellings.spellings("6", ["1234567"]), ["different"])


if __name__ == "__main__":
    unittest.main()
