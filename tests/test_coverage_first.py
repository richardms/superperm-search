"""Coverage ranks are heuristic. Pin both arms and verify true interruptions."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

LAB = Path(__file__).resolve().parents[1]/'experiments/map_elites'
spec = importlib.util.spec_from_file_location('coverage_first', LAB/'coverage_first.py')
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


def toolchain():
    if os.name != 'nt':
        return bool(shutil.which('c++'))
    vs = Path(os.environ.get('ProgramFiles', r'C:\Program Files'))/'Microsoft Visual Studio/2022'
    return any((p/'bin/Hostx64/x64/cl.exe').exists() for p in vs.glob('*/VC/Tools/MSVC/*'))


class CoverageFirst(unittest.TestCase):
    def test_two_source_lists(self):
        old, new = [(LAB/name).read_text().splitlines()
                    for name in ('second_seeds.txt', 'coverage_seeds.txt')]
        self.assertEqual((len(old), len(new), len(set(old+new))), (250,35,285))

    def test_no_credit_for_incomplete_comparison(self):
        raw = 'D 0 0 0 20 16 20 10 0 0 34 123\n'
        plan = [0,1,20,16]
        info = dict(plan=plan, stamp='ok', text=raw, sha256=hashlib.sha256(raw.encode()).hexdigest())
        with self.assertRaises(AssertionError):
            pilot.validate(info, plan, 'ok')

    def test_pause_before_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            req = Path(tmp)/'request'
            req.touch()
            with patch.dict(os.environ, {'PCSHARE_REQUEST':str(req)}):
                self.assertTrue(pilot.paused())

    @unittest.skipUnless(toolchain(), 'requires a C++17 toolchain')
    def test_longest_supplement_bound(self):
        if pilot.paused():
            self.skipTest('Interrupted')
        with tempfile.TemporaryDirectory() as tmp:
            for name in (*pilot.FILES, 'second_chains.cpp', 'coverage_long.cpp', 'build.py'):
                shutil.copyfile(LAB/name, Path(tmp)/name)
            subprocess.run([sys.executable, '-I', '-B', 'build.py', '--chains'],
                           cwd=tmp, timeout=160, check=True)
            if pilot.paused():
                self.skipTest('Interrupted')
            path = '66646664666446666[4321]666646646666[4321]666646646666[4321]666644666466646666'
            exe = Path(tmp)/('second_chains.exe' if os.name=='nt' else 'second_chains')
            text = subprocess.check_output([str(exe)], cwd=tmp, input=path+' 0 30000000\n',
                                           text=True, timeout=60)
            self.assertEqual(text.strip(), '2358227 0 0 0 4 11 0')
            if pilot.paused():
                self.skipTest('Interrupted')
            subprocess.run([sys.executable,'-I','-B','build.py','--long-joins'],
                           cwd=tmp, timeout=160, check=True)
            flagged = ('66663[312]65[213]46666[4321]666646646666[4321]666646646666[4321]66663'
                       '[213]66[312]36663[213]6[312]46666[4321]666646646666[4321]666646646666')
            ordinary = subprocess.check_output([str(exe)],cwd=tmp,input=flagged+' 0 30000000\n',
                                               text=True, timeout=60)
            self.assertEqual(ordinary.strip(), '1954832 0 0 0 155 14 1')
            longer = Path(tmp)/('coverage_long.exe' if os.name=='nt' else 'coverage_long')
            check = subprocess.check_output([str(longer)],cwd=tmp,input=flagged+'\n',
                                            text=True, timeout=60)
            self.assertEqual(check.strip(), '1954938 1 120 0 0')
            positive = subprocess.check_output([str(longer), '--control'], cwd=tmp,
                                               text=True, timeout=60)
            self.assertEqual(positive.strip(), '1 5 600 1 0')

    @unittest.skipUnless(toolchain(), 'requires a C++17 toolchain')
    def test_edited_and_original_starts(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in (*pilot.FILES, 'coverage_first.py', 'build.py'):
                shutil.copyfile(LAB/name, Path(tmp)/name)
            for first, trim, expected in (
                (0,20,'ff742b1ead6125e2d002ac66fc900c91fbdd0db707e35debcc04d51cb9ca3ce7'),
                (35,31,'487ee7e4ad4653efd1088bf1b37418d2cbc7d4901272af41cdd40209eefb3a2f'),
            ):
                if pilot.paused():
                    self.skipTest('Interrupted')
                cmd = [sys.executable, '-I', '-B', 'coverage_first.py', str(first),'5',str(trim),'16']
                if not first:
                    cmd.append('--build')
                result = subprocess.check_output(cmd,cwd=tmp,text=True,timeout=160)
                if 'Incomplete' in result:
                    self.skipTest('Interrupted')
                self.assertIn('Complete ', result)
                receipts = list(Path(tmp).glob(f'coverage_replay/*/{first}-5-{trim}-16.json'))
                self.assertEqual(len(receipts), 1)
                self.assertEqual(json.loads(receipts[0].read_bytes())['sha256'], expected)


if __name__ == '__main__':
    unittest.main()
