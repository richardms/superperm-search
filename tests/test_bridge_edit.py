"""Offline regression checks for anchored edits and suffix pruning."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

LAB = Path(__file__).resolve().parents[1]/'experiments/map_elites'
sys.path.insert(0,str(LAB))
import bridge_verify as verify
import bridge_edit as trial
import bridge_window as window

SOURCE = '64666446666[4321]666646646666[4321]666646646666[4321]66663[213]65[213]46663[312]6[312]46666[4321]666646646666[4321]666646646666[4321]6666446664666'
REROUTED = '64666446666[4321]66664664[312]6[312]366646663[312]6[312]466466626663[213]65[213]46663[312]6[312]46666[4321]666646646666[4321]666646646666[4321]6666446664666'


def toolchain():
    if os.name != 'nt':
        return bool(shutil.which('c++'))
    vs=Path(os.environ.get('ProgramFiles', r'C:\Program Files'))/'Microsoft Visual Studio/2022'
    return any((p/'bin/Hostx64/x64/cl.exe').exists() for p in vs.glob('*/VC/Tools/MSVC/*'))


class BridgeEdit(unittest.TestCase):
    def test_checkpoint_and_pending_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            signal = root/'request'
            signal.touch()
            with patch.dict(os.environ, {'PCSHARE_REQUEST':str(signal)}), \
                 patch.object(trial, 'HERE', root), patch.object(trial, 'folder', return_value=root), \
                 patch.object(subprocess,'check_output') as launch:
                trial.run([SOURCE],'trace')
                signal.unlink()
                pending = root/'trace-0-1.pending'
                pending.write_text('partial')
                with self.assertRaisesRegex(RuntimeError,'pending'):
                    trial.run([SOURCE],'trace')
                self.assertEqual(pending.read_text(),'partial')
                launch.assert_not_called()

    def test_result_stops_before_next_slice(self):
        for prefix, name in [('W','record.json'), ('U','unresolved.json')]:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                out = prefix+' sample\n'
                with patch.object(trial,'HERE',root), patch.object(trial,'folder',return_value=root), \
                     patch.object(subprocess,'check_output',return_value=out) as launch:
                    if trial.stopped():
                        self.skipTest('Paused')
                    with self.assertRaisesRegex(RuntimeError,name):
                        trial.run([SOURCE]*6,'trace')
                    launch.assert_called_once()
                self.assertEqual(json.loads((root/name).read_bytes())['output'],out)
                self.assertFalse(list(root.glob('trace-*.json')))

    def test_nested_pending_blocks_scan(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify, 'scan_lists') as scan:
            root = Path(tmp)
            p = root/'chains'/'part.pending'
            p.parent.mkdir()
            p.write_text('partial')
            with self.assertRaisesRegex(RuntimeError, 'pending'):
                verify.checked_scan(root, {})
            scan.assert_not_called()
            self.assertEqual(p.read_text(), 'partial')

    def test_inputs_bind_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(window, 'HERE', root), patch.object(window, 'EXE', root/'exe'):
                files = [root/n for n in (*window.RUNTIME, 'exe')]
                for f in files:
                    f.write_text('a')
                key = window.cache_key(SOURCE)
                self.assertNotEqual(key, window.cache_key(REROUTED))
                for f in files:
                    f.write_text('b')
                    self.assertNotEqual(key, window.cache_key(SOURCE))
                    f.write_text('a')

    def test_window_validation(self):
        line = 'F 895 12 468 166 32 171 176 58 0 4847033 1 0 0 1 0 0'
        window.validate(line,12,468)
        for wrong in (line[:-1]+'1', line[:-5]+'0 0 0', line[:-5]+'1 1 0',
                      'H 1 word\n'+line, line.replace('468','670')):
            with self.assertRaises(AssertionError):
                window.validate(wrong,12,468)

    @unittest.skipUnless(toolchain(),'requires a C++17 toolchain')
    def test_trace_and_nontrivial_alternative(self):
        with tempfile.TemporaryDirectory() as tmp:
            for f in (*trial.FILES,'bridge_window.cpp','build.py'):
                shutil.copyfile(LAB/f,Path(tmp)/f)
            for target in ('--bridge','--window'):
                if trial.stopped():
                    self.skipTest('Paused')
                subprocess.run([sys.executable,'-I','-B','build.py',target],check=True,
                               cwd=tmp,timeout=180)
            def native(name,*args):
                if trial.stopped():
                    self.skipTest("Paused")
                return subprocess.check_output([str(Path(tmp)/name),*args],text=True,
                                               input=SOURCE+'\n',cwd=tmp,timeout=60).splitlines()
            trace = native(trial.EXE.name,'trace')
            self.assertEqual(trace[0].split()[5:12:3],['4','2','4'])
            limited = native(window.EXE.name,'12','468')
            self.assertEqual(limited[-1].split()[-6:],['1','0','0','1','0','0'])
            free = native(window.EXE.name,'12','0')
            self.assertEqual(free[-1].split()[-6:],['2','1','55','1','0','0'])
            self.assertEqual([s.split()[-1] for s in free if s.startswith('V ')],[REROUTED])


if __name__ == '__main__':
    unittest.main()
