"""Fast checks for the double-edit manifest and the replay controls."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

LAB = Path(__file__).resolve().parents[1] / 'experiments/map_elites'
spec = importlib.util.spec_from_file_location('double_replay', LAB / 'double_replay.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)


class DoubleEdits(unittest.TestCase):
    def test_gap_or_duplicate_is_detected(self):
        book = json.loads((LAB/'double_receipts.json').read_bytes())
        replay.inventory(book)
        for key in ('panel', 'edits', 'extra'):
            last = book[key].pop()
            with self.assertRaises(AssertionError):
                replay.inventory(book)
            book[key].extend([last, last])
            with self.assertRaises(AssertionError):
                replay.inventory(book)
            book[key].pop()

    def test_capped_or_longer_join_is_incomplete(self):
        for flag in ('1 0', '0 1'):
            lines = [f'24 700 {flag} 5 1 0 7 0 0']
            spec = [24, 0, 1, 30000000, replay.digest(lines)]
            with self.assertRaises(AssertionError):
                replay.validate('extra', spec, lines)

    def test_pause_before_native_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            request = Path(tmp)/'request'
            with patch.object(replay, 'HERE', Path(tmp)), patch.dict(
                    os.environ, {'PCSHARE_REQUEST': str(request)}):
                self.assertFalse(replay.stopped())
                request.touch()
                self.assertTrue(replay.stopped())
            with patch.object(replay, 'HERE', Path(tmp)):
                (Path(tmp)/'PAUSE').touch()
                self.assertTrue(replay.stopped())

    @unittest.skipUnless(shutil.which('c++') or os.name == 'nt' and shutil.which('cl'),
                         'requires a C++17 toolchain')
    def test_first_blocks_and_positive_control(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('build.py', 'double_replay.py', 'double_receipts.json',
                         'double_edits.cpp', 'double_chains.cpp', 'second_chains.cpp',
                         'second.cpp', 'escape.cpp', 'second_seeds.txt', 'graph.txt', 'perm.dat'):
                shutil.copyfile(LAB/name, Path(tmp)/name)
            for command in (('build.py', '--double'), ('build.py', '--extra'), ('double_replay.py',)):
                subprocess.run([sys.executable, '-I', '-B', *command], cwd=tmp,
                               timeout=180, check=True)


if __name__ == '__main__':
    unittest.main()
