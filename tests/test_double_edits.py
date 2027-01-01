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


def toolchain_available():
    if os.name != 'nt':
        return bool(shutil.which('c++'))
    vs = Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / 'Microsoft Visual Studio/2022'
    return any((p/'bin/Hostx64/x64/cl.exe').exists()
               for p in vs.glob('*/VC/Tools/MSVC/*'))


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

    def test_cache_follows_inputs_and_executables(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            suffix = '.exe' if os.name == 'nt' else ''
            names = ['graph.txt', 'perm.dat', 'second_seeds.txt', 'double_receipts.json',
                     'double_replay.py', 'second.cpp', 'escape.cpp', 'second_chains.cpp',
                     'double_chains.cpp', 'double_edits.cpp']
            names.extend(name+suffix for name in ('double_edits','double_chains','second_chains'))
            for name in names:
                (root/name).write_bytes(b'original')
            with patch.object(replay, 'HERE', root):
                old = replay.cache_dir()
                for name in names:
                    (root/name).write_bytes(b'changed')
                    self.assertNotEqual(replay.cache_dir(), old)
                    (root/name).write_bytes(b'original')
                    self.assertEqual(replay.cache_dir(), old)

    @unittest.skipUnless(toolchain_available(),
                         'requires a C++17 toolchain')
    def test_first_blocks_and_positive_control(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('build.py', 'double_replay.py', 'double_receipts.json',
                         'double_edits.cpp', 'double_chains.cpp', 'second_chains.cpp',
                         'second.cpp', 'escape.cpp', 'second_seeds.txt', 'graph.txt', 'perm.dat'):
                shutil.copyfile(LAB/name, Path(tmp)/name)
            for command in (('build.py', '--double'), ('build.py', '--extra'), ('double_replay.py',)):
                if replay.stopped():
                    self.skipTest('Replay paused')
                result = subprocess.run([sys.executable, '-I', '-B', *command], cwd=tmp,
                                        timeout=180, check=True, text=True, stdout=subprocess.PIPE)
            if 'Incomplete, resume' in result.stdout or replay.stopped():
                self.skipTest('Replay interrupted')
            self.assertIn('Positive control and first block of each configuration passed', result.stdout)

            fixtures = [
                ('66646664666446666[4321]666646646666[4321]666646646666[4321]66663[213]66[312]36663'
                 '[213]65[213]46666[4321]666646646666[4321]666646646666[4321]6666', '22 56793 0 0 5 6 6 0 7 9'),
                ('666463664666466636646646666[4321]666646646666[4321]66663[213]66[312]3666446666'
                 '[4321]666646646666[4321]666646646666[4312]66666[4231]566646646666', '24 8947 0 0 5 2 1 30 0 0'),
                ('666636664666446666[4321]666646646666[4321]666646646666[4321]66663[213]66[312]36663'
                 '[213]65[213]46666[4321]666646646666[4321]666646646666[4321]66666[4321]66646646666',
                 '25 11281 0 0 5 2 1 17 0 0'),
            ]
            with patch.object(replay, 'HERE', Path(tmp)):
                data = ''.join(z+' 30000000\n' for z, expected in fixtures)
                self.assertEqual(replay.invoke('double_chains', data=data),
                                 [expected for z, expected in fixtures])
                limited = replay.invoke('double_chains', data=fixtures[0][0]+' 1\n')
                self.assertEqual(limited[0].split()[2:4], ['1', '0'])


if __name__ == '__main__':
    unittest.main()
